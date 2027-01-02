# WLED Firmware Builder (Home Assistant Add-on)

A WLED equivalent of the ESPHome Device Builder: pick usermods and
build-time settings, compile real WLED firmware in the background on
your Home Assistant host, then flash it over USB straight from your
browser — nothing to install on your PC beyond Chrome or Edge.

This is a **Home Assistant Add-on** (its own Docker container), not a
custom integration — compiling firmware needs PlatformIO and a C/C++
toolchain, which can't run inside HA's own Python process.

## What it does

Only the **official WLED repository** (`github.com/wled/WLED`) is
offered — no forks.

- **11 boards** across ESP8266, classic ESP32 (incl. Ethernet and
  PSRAM/Wrover variants), ESP32-S2, ESP32-C3, and ESP32-S3 (multiple
  flash/PSRAM configurations).
- **58 usermods**, grouped by category (sensors, actuators, power,
  display & clocks, input & control, network & integration, effects,
  hardware, audio) — every one of them checked against the pinned WLED
  version to confirm it's actually buildable via `custom_usermods`
  (a handful of real `usermods/` folders are legacy/disabled and were
  deliberately left out).
- Common **pins** (LED data, button, relay, IR, color order).
- **Feature flags** — checkboxes for WLED's common `WLED_DISABLE_*` /
  `WLED_ENABLE_*` compile-time toggles (OTA, Alexa, Hue sync, Loxone,
  WebSockets, MQTT, Adalight, infrared, 2D/matrix, ESP-NOW, DMX, usermod
  settings page).
- Optional **default Wi-Fi** (SSID/password) compiled in as a fallback —
  you can still change it later via WLED's own captive portal.
- An **extra build flags** free-text field for anything else
  PlatformIO's `build_flags` accepts, beyond the curated fields above.
- Compiles the firmware in the add-on container using PlatformIO against
  a pinned WLED release (`v16.1.0`), using WLED's own supported
  `platformio_override.ini` mechanism (`custom_usermods`, `extends`,
  `build_flags` — the same thing you'd hand-edit if doing this yourself).
- Once the build succeeds, flashes it over USB via the browser's Web
  Serial API — the same mechanism WLED's own [install.wled.me](https://install.wled.me)
  and the ESPHome Dashboard use ([ESP Web Tools](https://esphome.github.io/esp-web-tools/)).
  The device needs to be plugged into the same computer you're using to
  view the Home Assistant web UI (not into the HA host).

The option set (boards/usermods/flags) is oriented on the breadth
offered by [wled-compile.github.io](https://wled-compile.github.io/)
(an online WLED compiler that also supports several forks — this add-on
intentionally only exposes the official WLED repo). All of the actual
data here (board env names, which usermods are real/buildable, flash
offsets, feature-flag names) was independently re-derived from WLED's
own repository and its web installer at the exact pinned tag — not
copied from that site, which has no license permitting reuse.

## Platform note: aarch64 Home Assistant hosts (e.g. Raspberry Pi)

WLED's pinned ESP32 platform (`tasmota/platform-espressif32@2024.06.00`)
depends on `tool-esptoolpy@v4.7.4`. On an aarch64 HA host, `pio pkg
install` for any ESP32-family board crashed with `FileNotFoundError:
... package-postinstall.py` while installing that specific package.
Pinning a newer `tool-esptoolpy` release via PlatformIO's
`platform_packages` override (still downloaded by URL) did **not** fix
it — the exact same crash reproduced with `v5.4.0` too, so it's
PlatformIO's Tool Manager download+postinstall mechanism itself that's
broken in that environment, not the specific old esptool build. Fixed by
downloading a known-good esptool build once in the Dockerfile and
referencing it everywhere via a `platform_packages = tool-esptoolpy@
symlink://<path>` spec instead of a URL — PlatformIO just pointer-links
`symlink://` packages (the same mechanism WLED's own `custom_usermods`
uses), with no download or postinstall script execution at all,
sidestepping the crashing code path entirely. Applied both in the
Dockerfile's toolchain-prewarming step and in every real build's
generated `platformio_override.ini` (`app/catalog.py`'s
`ESPTOOL_FIXED_DIR` / `ESPTOOL_AARCH64_FIX` / `needs_esptool_fix`).
ESP8266 boards don't use this platform at all and are unaffected.
Validated the whole chain (download → extract → symlink-install →
`pio project config` resolution) against a real WLED v16.1.0 clone
during development, and confirmed in production: a real build on the
user's aarch64 host got past this step cleanly and compiled the entire
firmware. It then hit a follow-on issue — see next note.

**Follow-on issue, also fixed:** the downloaded `esptool.zip` is pure
Python source with no bundled interpreter — PlatformIO's normal
(non-symlink) install path provisions its pip dependencies via a
postinstall step, which the symlink install deliberately skips
entirely (that's the whole point of using it). So the first real build
compiled everything successfully and then failed at the bootloader-build
step with `ModuleNotFoundError: No module named 'rich_click'`. Fixed by
also running `pip install esptool==5.4.0` (same version, from PyPI) in
the Dockerfile right after extracting the zip — this doesn't conflict
with the locally-extracted copy (when PlatformIO runs
`${ESPTOOL_FIXED_DIR}/esptool.py`, Python resolves the top-level
`esptool` package from that same local directory first, shadowing the
pip-installed one; only its *dependencies* — `rich_click`, `click`,
`cryptography`, `bitstring`, etc. — need to resolve from site-packages,
and the pip install provides exactly those). Validated locally: a clean
venv with only `esptool==5.4.0`'s dependencies installed (not `esptool`
itself) successfully ran the locally-extracted `esptool.py --help`.

## Build note: Node.js is required

WLED's build runs `pre:pio-scripts/build_ui.py`, which bundles/minifies
the web UI via `npm ci && npm run build` (see WLED's own `package.json`,
which requires Node.js ≥ 20) — this is a **real build-time step**, not
optional, and it only runs during an actual `pio run`, not during
`pio pkg install`. That's why it wasn't caught by the Dockerfile's
toolchain-prewarming step (which only does `pio pkg install`) and only
surfaced once a real build was attempted. The Dockerfile installs
Node.js 20.x via NodeSource and runs `npm ci` once at image-build time
to prewarm it. Validated for real locally (`npm ci && npm run build`,
then a full `pio run` past that step on a real WLED v16.1.0 clone).

## What it does NOT do (yet)

- Only one build runs at a time (simple in-memory job, no queue) — fine
  for personal use, not for multiple people building at once.
- Only a curated set of boards/usermods/flags is in the picker. Anything
  else PlatformIO's `build_flags` supports can still be added via the
  free text field, just not through a dedicated form control. Per-usermod
  fine-tuning (e.g. a non-default pin for a specific sensor) also goes
  through that free-text field rather than a dedicated widget per usermod.
- Multiple LED output busses aren't supported in the pin picker — only a
  single data pin/bus. Multi-bus setups need the free-text field.
- OTA updates aren't wired up — only the initial USB flash.

## Installing

### Option A — Add this repository (recommended for sharing/distribution)

1. In Home Assistant: **Settings → Add-ons → Add-on Store → ⋮ (top
   right) → Repositories**, paste this repository's URL, and click
   **Add**.
2. The **WLED Firmware Builder** add-on now appears in the store. Open
   it and click **Install**.
   - On **amd64**/**aarch64** hosts, Supervisor pulls a prebuilt image
     from GHCR (built by [`.github/workflows/build.yml`](../.github/workflows/build.yml))
     — install just takes a normal image pull.
   - Any other architecture isn't supported (the add-on's `arch:` list
     only covers amd64/aarch64 — see the "Prebuilt images" note below).
3. Start it, and enable **Show in sidebar**.

### Option B — Local add-on (no git needed, single instance only)

Copy the whole `wled_builder/` folder onto your HA OS instance's
`/addons/local/` directory (e.g. via the **Samba share** or **Advanced
SSH & Web Terminal** add-ons), then **Settings → Add-ons → Add-on
Store → ⋮ → Check for updates** to make it show up under *Local
add-ons*, and install it the same way as above. Because `config.yaml`
has an `image:` key, Supervisor will still try to **pull** rather than
build locally even for a local add-on install — remove that key from
your local copy first if you want a from-source local build instead.

```
scp -r wled_builder root@<your-ha-host>:/addons/local/
```

### Prebuilt images (maintainer notes)

`wled_builder/config.yaml` points at `ghcr.io/lost-hope/{arch}-addon-
wled_builder`, built by [`.github/workflows/build.yml`](../.github/workflows/build.yml)
using the official [`home-assistant/builder`](https://github.com/home-assistant/builder)
composable actions, triggered when a **GitHub Release is published**
(not on every push). Release flow:

1. Bump `version` in `wled_builder/config.yaml`, commit, push to `main`.
2. On GitHub: **Releases → Draft a new release**, tag it to match that
   version (`0.2.0` or `v0.2.0` — the leading `v` is optional and
   stripped automatically), and publish it.
3. The workflow reads `version` from `config.yaml`, **fails loudly** if
   it doesn't match the release tag, then builds amd64 + aarch64 images
   on native GitHub runners (no QEMU — the current, non-deprecated
   version of these actions only supports amd64/aarch64) and publishes
   a combined multi-arch manifest tagged with that version (plus
   `latest`).

It deliberately **skips re-publishing** if that version tag already
exists in the registry — so publishing a release whose tag matches an
already-published version is a harmless no-op, not an overwrite.

**One-time manual step after the first successful run:** GHCR packages
are private by default. Go to the repo's GitHub page → **Packages**
(right sidebar) → open each of `amd64-addon-wled_builder`,
`aarch64-addon-wled_builder`, and `addon-wled_builder` (the manifest) →
**Package settings → Change visibility → Public**. Until that's done,
other users' Supervisors can't pull the image and installs will fail.

32-bit ARM (armv7/armhf) isn't offered at all — the official build
actions dropped QEMU-based cross-compilation, native 32-bit ARM GitHub
runners don't exist, and 32-bit ARM Home Assistant hosts are
increasingly rare. If that's ever needed, it would require a separate,
unofficial QEMU-based build step outside these actions.

## Using it

1. Open the panel, pick your board, check any usermods you want, fill in
   pins if your wiring differs from the board default, and add any extra
   build flags.
2. Click **Build firmware** and watch the log. A first build per board
   is slower (library downloads); later builds for the same board are
   faster since PlatformIO caches dependencies.
3. Once it succeeds, plug the board into this computer via USB and click
   **Install** under "Flash over USB" — the browser handles port
   selection, erase, and flashing from there.

## Development notes

- `app/catalog.py` — the curated boards/usermods/pin/feature-flag list
  and the per-chip-family flash offsets (bootloader/partitions/firmware
  addresses). Boards come from `platformio.ini`'s `default_envs`;
  usermods from the `usermods/` directory, each verified to have an
  active (non-`.disabled`) `library.json` at the pinned tag; feature
  flags and network fields from `platformio_override.sample.ini`; flash
  offsets from WLED-WebInstaller's `app.js` — all read directly from
  `github.com/wled/WLED` at the exact pinned tag, not from `main` (which
  drifts — e.g. `main`'s `usermods/audioreactive_v1` doesn't exist at
  `v16.1.0`, it's just `audioreactive` there).
- `app/builder.py` — writes `platformio_override.ini` into the vendored
  WLED source, runs `pio run` as a background job, and builds the ESP
  Web Tools manifest for the result.
- `app/main.py` — the FastAPI app (routes + serves the frontend).
  Everything is Ingress-only — no exposed port, no auth of its own,
  since Supervisor's Ingress proxy handles that.
- `frontend/` — plain HTML/CSS/JS, no build step. Loads `esp-web-tools`
  from a CDN for the actual USB flashing, same as WLED's own web
  installer. All API calls use relative paths, since the page is always
  served through Ingress's dynamically-assigned prefix.
- `Dockerfile` — installs Node.js 20.x (required for WLED's UI-bundling
  build step), clones WLED at a pinned tag (`WLED_REF` build arg,
  currently `v16.1.0`), and warms both PlatformIO's toolchain/library
  cache (per curated board) and npm's install at image-build time.

The `platformio_override.ini` generation approach was validated with
real local PlatformIO builds during development (usermod install +
custom build flags + the aarch64 esptool fix all independently
verified against a real WLED v16.1.0 clone). There's no Docker
available on the dev machine this was built on, so the Dockerfile/
container itself was never built end-to-end there — that happens on
the installing user's actual HA OS instance.
