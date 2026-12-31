"""Generates a platformio_override.ini for the requested build, runs
`pio run` as a background job, and exposes an ESP Web Tools manifest for
the result.

Builds run one at a time (a single in-memory job slot) — this add-on is
meant for personal/home use, and serializing builds avoids PlatformIO
build-cache contention between concurrent `pio run` invocations.
"""
from __future__ import annotations

import asyncio
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import (
    BOARDS_BY_ENV,
    CHIP_OFFSETS,
    ESPTOOL_AARCH64_FIX,
    FEATURE_FLAGS,
    NETWORK_STRING_FIELDS,
    PIN_FIELDS,
    needs_esptool_fix,
)

WLED_SRC_DIR = Path(os.environ.get("WLED_SRC_DIR", "/opt/wled-src"))
BUILD_ENV_NAME = "device_builder"

_PIN_FLAG_BY_KEY = {field["key"]: field["flag"] for field in PIN_FIELDS}
_PIN_FLAG_BY_KEY["color_order"] = "DEFAULT_LED_COLOR_ORDER"
_FEATURE_FLAG_BY_KEY = {field["key"]: field["flag"] for field in FEATURE_FLAGS}
_NETWORK_FLAG_BY_KEY = {field["key"]: field["flag"] for field in NETWORK_STRING_FIELDS}
_VALID_FLAG_TOKEN = re.compile(r"^-D\s+[A-Za-z_][A-Za-z0-9_]*(=\S+)?$")


@dataclass
class BuildJob:
    job_id: str
    board_env: str
    chip_family: str
    status: str = "queued"  # queued | running | success | error
    log_lines: list[str] = field(default_factory=list)
    error: str | None = None
    started_at: float = field(default_factory=time.time)


_current_job: BuildJob | None = None
_lock = asyncio.Lock()


def _validate_pin_value(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"-?[A-Za-z0-9_]+", value):
        raise ValueError(f"Invalid pin value: {value!r}")
    return value


def _validate_network_string(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Empty network string value")
    if any(ch in value for ch in ('"', "\\", "\n", "\r")):
        raise ValueError(f"Invalid character in value: {value!r}")
    return value


def _validate_extra_flags(extra_flags: str) -> list[str]:
    """Only allow `-D NAME` / `-D NAME=value` tokens — this gets dropped
    verbatim into platformio_override.ini, so we don't allow arbitrary
    text that could break out of the build_flags context."""
    tokens = []
    for line in extra_flags.splitlines():
        line = line.strip()
        if not line:
            continue
        if not _VALID_FLAG_TOKEN.match(line):
            raise ValueError(
                f"Invalid build flag {line!r} — only '-D NAME' or '-D NAME=value' is allowed"
            )
        tokens.append(line)
    return tokens


def _build_flags_block(
    board_env: str,
    pins: dict[str, str],
    feature_flags: list[str],
    network: dict[str, str],
    extra_flags: str,
) -> list[str]:
    flags = [f"${{env:{board_env}.build_flags}}"]
    for key, value in (pins or {}).items():
        if not value:
            continue
        flag_name = _PIN_FLAG_BY_KEY.get(key)
        if flag_name is None:
            raise ValueError(f"Unknown pin field: {key}")
        flags.append(f"-D {flag_name}={_validate_pin_value(value)}")

    for key in feature_flags or []:
        flag_name = _FEATURE_FLAG_BY_KEY.get(key)
        if flag_name is None:
            raise ValueError(f"Unknown feature flag: {key}")
        flags.append(f"-D {flag_name}")

    for key, value in (network or {}).items():
        if not value:
            continue
        flag_name = _NETWORK_FLAG_BY_KEY.get(key)
        if flag_name is None:
            raise ValueError(f"Unknown network field: {key}")
        flags.append(f'-D {flag_name}=\'"{_validate_network_string(value)}"\'')

    flags.extend(_validate_extra_flags(extra_flags or ""))
    return flags


def _write_override_ini(
    board_env: str,
    usermods: list[str],
    pins: dict[str, str],
    feature_flags: list[str],
    network: dict[str, str],
    extra_flags: str,
) -> None:
    if board_env not in BOARDS_BY_ENV:
        raise ValueError(f"Unknown board: {board_env}")

    known_usermods = {m for m in usermods if m}
    usermods_line = " ".join(sorted(known_usermods))
    flags = _build_flags_block(board_env, pins, feature_flags, network, extra_flags)

    lines = [
        "[platformio]",
        f"default_envs = {BUILD_ENV_NAME}",
        "",
        f"[env:{BUILD_ENV_NAME}]",
        f"extends = env:{board_env}",
    ]
    if usermods_line:
        lines.append(f"custom_usermods = {usermods_line}")
    if needs_esptool_fix(BOARDS_BY_ENV[board_env].chip_family):
        lines.append(f"platform_packages = {ESPTOOL_AARCH64_FIX}")
    lines.append("build_flags = " + "\n  ".join(flags))

    override_path = WLED_SRC_DIR / "platformio_override.ini"
    override_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


async def _run_build(job: BuildJob) -> None:
    job.status = "running"
    build_dir = WLED_SRC_DIR / ".pio" / "build" / BUILD_ENV_NAME
    if build_dir.exists():
        for stale in build_dir.glob("*.bin"):
            stale.unlink(missing_ok=True)

    proc = await asyncio.create_subprocess_exec(
        "pio", "run", "-d", str(WLED_SRC_DIR), "-e", BUILD_ENV_NAME,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    assert proc.stdout is not None
    async for raw_line in proc.stdout:
        job.log_lines.append(raw_line.decode("utf-8", errors="replace").rstrip())

    returncode = await proc.wait()
    if returncode == 0:
        job.status = "success"
    else:
        job.status = "error"
        job.error = f"pio run exited with code {returncode}"


async def start_build(
    board_env: str,
    usermods: list[str],
    pins: dict[str, str],
    feature_flags: list[str],
    network: dict[str, str],
    extra_flags: str,
) -> str:
    global _current_job
    async with _lock:
        if _current_job is not None and _current_job.status in ("queued", "running"):
            raise RuntimeError("A build is already running")

        board = BOARDS_BY_ENV.get(board_env)
        if board is None:
            raise ValueError(f"Unknown board: {board_env}")

        _write_override_ini(board_env, usermods, pins, feature_flags, network, extra_flags)

        job = BuildJob(job_id=uuid.uuid4().hex, board_env=board_env, chip_family=board.chip_family)
        _current_job = job

    asyncio.create_task(_run_build(job))
    return job.job_id


def get_job(job_id: str) -> BuildJob | None:
    if _current_job is not None and _current_job.job_id == job_id:
        return _current_job
    return None


def _build_output_dir(job: BuildJob) -> Path:
    return WLED_SRC_DIR / ".pio" / "build" / BUILD_ENV_NAME


def list_output_files(job: BuildJob) -> dict[str, Path]:
    out_dir = _build_output_dir(job)
    files = {}
    for name in ("bootloader.bin", "partitions.bin", "firmware.bin"):
        candidate = out_dir / name
        if candidate.exists():
            files[name] = candidate
    return files


def build_manifest(job: BuildJob) -> dict:
    if job.status != "success":
        raise ValueError("Build has not completed successfully")

    offsets = CHIP_OFFSETS[job.chip_family]
    files = list_output_files(job)
    parts = []
    if offsets.bootloader is not None and "bootloader.bin" in files:
        parts.append({"path": "files/bootloader.bin", "offset": offsets.bootloader})
    if offsets.partitions is not None and "partitions.bin" in files:
        parts.append({"path": "files/partitions.bin", "offset": offsets.partitions})
    if "firmware.bin" not in files:
        raise ValueError("firmware.bin was not produced by the build")
    parts.append({"path": "files/firmware.bin", "offset": offsets.firmware})

    return {
        "name": "WLED (custom build)",
        "version": "1.0.0",
        "new_install_prompt_erase": True,
        "builds": [{"chipFamily": job.chip_family, "parts": parts}],
    }
