# WLED Firmware Builder — Home Assistant Add-on Repository

This repository hosts the **WLED Firmware Builder** Home Assistant
add-on: pick WLED usermods and build flags, compile real firmware on
your HA host, and flash it over USB straight from your browser. See
[`wled_builder/README.md`](wled_builder/README.md) for full details, or
[`wled_builder/DOCS.md`](wled_builder/DOCS.md) for the in-UI usage docs.

## Adding this repository to Home Assistant

1. **Settings → Add-ons → Add-on Store → ⋮ (top right) → Repositories**
2. Paste this repository's URL and click **Add**.
3. The **WLED Firmware Builder** add-on now appears in the store —
   install and start it from there.

## Repository structure

```
repository.yaml       # repo metadata (name/url/maintainer)
wled_builder/         # the add-on itself
  config.yaml
  Dockerfile
  app/                # FastAPI backend
  frontend/           # plain HTML/CSS/JS panel UI
  README.md           # full technical README
  DOCS.md             # shown in the add-on's "Documentation" tab
  CHANGELOG.md        # shown in the add-on's "Changelog" tab
```
