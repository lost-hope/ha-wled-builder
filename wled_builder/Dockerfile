FROM python:3.12-slim

# Pinned to a known-good release; validated against this exact tag during
# development (see README) — bump deliberately, not casually.
ARG WLED_REF=v16.1.0
ENV WLED_SRC_DIR=/opt/wled-src
ENV FRONTEND_DIR=/opt/frontend
ENV ESPTOOL_FIXED_DIR=/opt/esptool-fixed

RUN apt-get update && apt-get install -y --no-install-recommends \
      git \
      ca-certificates \
      curl \
      gnupg \
    && rm -rf /var/lib/apt/lists/*

# WLED's build (`pre:pio-scripts/build_ui.py`) needs Node.js >= 20 to
# bundle/minify the web UI (`npm ci && npm run build`, see WLED's own
# package.json) — this runs on every real `pio run`, not just the
# prewarm step below (which only does `pio pkg install`, so this gap
# didn't show up until an actual build was attempted).
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "platformio>=6.1,<7" "fastapi>=0.115,<1" "uvicorn[standard]>=0.32,<1"

RUN git clone --depth 1 --branch ${WLED_REF} https://github.com/wled/WLED.git ${WLED_SRC_DIR}

# Prewarm npm's install too, so the first real build doesn't pay for it.
RUN cd ${WLED_SRC_DIR} && npm ci

# WLED's pinned ESP32 platform (tasmota/platform-espressif32@2024.06.00)
# requires tool-esptoolpy@v4.7.4. On aarch64 HA hosts (e.g. Raspberry Pi)
# `pio pkg install` for any ESP32-family board crashes with
# "FileNotFoundError: package-postinstall.py" while installing THIS
# package — reproducible even after pinning a newer esptool release, so
# it's PlatformIO's Tool Manager download+postinstall flow itself that
# breaks there, not specifically the old v4.7.4 build. Fix: download a
# known-good esptool build exactly once here, then reference it via a
# `symlink://` package spec everywhere (below, and in every real build —
# see app/catalog.py's ESPTOOL_AARCH64_FIX / needs_esptool_fix) instead
# of a URL. PlatformIO just pointer-links symlink packages with no
# download or postinstall script execution at all (same mechanism WLED's
# own `custom_usermods` uses for usermods) — this sidesteps the crashing
# code path entirely rather than hoping a different version avoids it.
# The downloaded esptool.zip is pure Python source (no bundled
# interpreter/deps) — PlatformIO's normal Tool Manager install would
# otherwise provision its dependencies via a postinstall step, which the
# symlink install (correctly) never runs. `esptool.py` imports the local
# `esptool/` package next to it, so only the *dependency* names
# (rich_click, cryptography, etc., not `esptool` itself) need to resolve
# from elsewhere on sys.path — installing the same version from PyPI
# satisfies exactly those without conflicting with the local copy.
RUN curl -sL -o /tmp/esptool.zip https://github.com/tasmota/esptool/releases/download/v5.4.0/esptool.zip && \
    mkdir -p ${ESPTOOL_FIXED_DIR} && \
    python -m zipfile -e /tmp/esptool.zip ${ESPTOOL_FIXED_DIR} && \
    rm /tmp/esptool.zip && \
    pip install --no-cache-dir "esptool==5.4.0" && \
    python -c "import rich_click, click, cryptography, bitstring, reedsolo, intelhex; print('esptool deps OK')" && \
    python ${ESPTOOL_FIXED_DIR}/esptool.py version

# Only to get the prewarm step below working at image-build time; the
# app writes its own (matching) override per real build at runtime.
RUN printf '%s\n' \
      "[env:esp32dev]" \
      "platform_packages = tool-esptoolpy@symlink://${ESPTOOL_FIXED_DIR}" \
      "" \
      "[env:lolin_s2_mini]" \
      "platform_packages = tool-esptoolpy@symlink://${ESPTOOL_FIXED_DIR}" \
      "" \
      "[env:esp32c3dev]" \
      "platform_packages = tool-esptoolpy@symlink://${ESPTOOL_FIXED_DIR}" \
      "" \
      "[env:esp32s3dev_8MB_qspi]" \
      "platform_packages = tool-esptoolpy@symlink://${ESPTOOL_FIXED_DIR}" \
      > ${WLED_SRC_DIR}/platformio_override.ini

# Warm PlatformIO's toolchain/library cache at image build time, so a
# user's first real build doesn't have to wait on downloads. One
# representative board per chip family is enough — PlatformIO caches
# toolchains per platform package, which is shared by every board of
# that family (e.g. esp32dev's xtensa-esp32 toolchain also covers
# esp32_eth/esp32_wrover; esp32s3dev_8MB_qspi's covers every other S3
# board/flash-size combo in the catalog).
RUN cd ${WLED_SRC_DIR} && \
    pio pkg install -e nodemcuv2 && \
    pio pkg install -e esp32dev && \
    pio pkg install -e lolin_s2_mini && \
    pio pkg install -e esp32c3dev && \
    pio pkg install -e esp32s3dev_8MB_qspi

# Remove the bootstrap override — the app writes its own per real build
# (it would otherwise get silently overwritten on the first build anyway,
# but leaving a stale one around between image build and first use is
# more confusing than deleting it).
RUN rm -f ${WLED_SRC_DIR}/platformio_override.ini

COPY app /opt/app
COPY frontend /opt/frontend
COPY run.sh /opt/run.sh
RUN chmod +x /opt/run.sh

EXPOSE 8099
CMD ["/opt/run.sh"]
