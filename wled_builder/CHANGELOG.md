# Changelog

## 0.1.2

- Fixed real ESP32-family builds failing at the bootloader-build step
  with `ModuleNotFoundError: No module named 'rich_click'` — the
  symlink-referenced `esptool.zip` is pure Python source with no bundled
  dependencies (PlatformIO's normal install path provisions them via a
  postinstall step that symlink packages deliberately skip). Fixed by
  also `pip install`-ing the same `esptool` version from PyPI, which
  supplies the dependencies without conflicting with the locally
  extracted copy that actually gets used. Confirmed on a real aarch64
  Home Assistant host.

## 0.1.1

- Fixed real builds failing with "Node.js is not installed" — WLED's
  UI-bundling build step (`npm ci && npm run build`) needs Node.js ≥ 20,
  which wasn't in the image. Added it via NodeSource, prewarmed `npm ci`
  at image-build time.

## 0.1.0

- Initial release: board/usermod/pin/feature-flag picker, PlatformIO
  build against pinned WLED `v16.1.0`, USB flashing via ESP Web Tools.
- 11 boards, 58 usermods (verified installable at the pinned tag),
  common pin fields, 12 feature-flag toggles, optional default Wi-Fi,
  free-text extra build flags.
- Fixed ESP32-family builds crashing on aarch64 Home Assistant hosts
  (Raspberry Pi etc.) by referencing a pre-extracted `esptool` build via
  a `symlink://` PlatformIO package spec instead of a URL, avoiding a
  broken Tool Manager download/postinstall step.
- Added prebuilt amd64/aarch64 images (GHCR, via
  `.github/workflows/build.yml`, triggered on published GitHub
  Releases) so installing no longer requires building from source on
  the user's own host. Dropped armv7/armhf from `arch:` — the current
  official build tooling doesn't support 32-bit ARM.
