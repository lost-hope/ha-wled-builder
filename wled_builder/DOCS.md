# Documentation

## What this does

Pick a board, WLED usermods, pins, and build flags; this add-on
compiles real WLED firmware on your Home Assistant host; then you flash
it onto the device over USB directly from your browser's Web Serial
feature (Chrome or Edge). Only the official `github.com/wled/WLED`
repository is used — no forks.

## Using it

1. Open the add-on's panel from the sidebar.
2. **Board**: pick your chip/board (ESP8266, classic ESP32, ESP32-S2/
   C3/S3 variants).
3. **Usermods**: check off any you want — grouped by category
   (sensors, actuators, display, input, network, effects, hardware,
   audio).
4. **Pins & color order**: only fill in the ones that differ from the
   board's default wiring.
5. **Feature flags**: toggle built-in WLED features on/off at compile
   time (OTA, Alexa, Hue sync, MQTT, etc.).
6. **Default Wi-Fi** (optional): pre-fill a fallback SSID/password —
   you can still change Wi-Fi later through WLED's own captive portal,
   this is just a convenience default.
7. **Extra build flags**: anything else PlatformIO's `build_flags`
   supports, one `-D NAME` or `-D NAME=value` per line.
8. Click **Build firmware** and watch the log. The very first build for
   a given board is slower (toolchain/library downloads); later builds
   reuse the cache.
9. When it succeeds, plug the board into **this computer** (the one
   you're viewing Home Assistant from — not necessarily the HA host
   itself) via USB, and click **Install** under "Flash over USB". The
   browser handles port selection, erasing, and flashing.

## Limitations

- One build at a time — if someone else starts a build, yours has to
  wait.
- The curated boards/usermods/flags cover the common cases; anything
  PlatformIO's `build_flags` supports but isn't in a dedicated field
  can still be typed into the free-text "extra build flags" box.
- Multiple LED output busses aren't exposed as a dedicated control —
  only a single data pin. Use the free-text field for multi-bus setups.
- No OTA update flow — only the initial USB flash.

## Troubleshooting

- **Build fails immediately with a PlatformIO/package error on first
  install**: check the add-on log for the exact error. If you're on an
  aarch64 host (e.g. Raspberry Pi) and see anything related to
  `esptool`/`package-postinstall.py`, that's a known upstream
  PlatformIO/WLED-platform issue already worked around in this add-on
  — make sure you're on the latest version.
- **"A build is already running" (409)**: wait for the current build to
  finish (or fail) before starting another.
- **Install button greyed out / "unsupported"**: your browser doesn't
  support the Web Serial API. Use a recent Chrome or Edge, not Firefox
  or Safari.
