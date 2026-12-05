# Development and releases

Tests require Python 3.14.2+ and Home Assistant 2026.12.0. In a virtual environment,
install `homeassistant==2026.12.0 pyprusalink==3.0.0 pytest pytest-asyncio ruff`, then
run `python -m pytest -q` from this directory. Run `ruff check .` and
`ruff format --check .` for source checks.

The fixtures preserve the provided numeric metadata but replace the serial,
camera ID and filename with examples. Tests do not contact a real printer.

### Main source files

| File | Purpose |
| --- | --- |
| `config_flow.py` | Setup, options and reauthentication UI |
| `coordinator.py` | Shared polling, errors and job normalization |
| `data.py` | Field conversion, storage handling and redaction |
| `sensor.py` | Job, storage and diagnostic sensors |
| `binary_sensor.py` | Job flags, printer health and read-only storage |
| `entity.py` | Device information and stable IDs |
| `diagnostics.py` | Redacted troubleshooting snapshot |
| `lifecycle.py` | Observed transitions and persistent last-print tracking |
| `event.py` | Lifecycle event entity |
| `polling.py` | Adaptive/fixed polling intervals and retry backoff |
| `file_browser.py` | Read-only metadata API and options UI |

References: [Prusa API specification](https://github.com/prusa3d/Prusa-Link-Web/blob/master/spec/openapi.yaml),
[HA PrusaLink](https://www.home-assistant.io/integrations/prusalink/),
[HA 2026.12.0 source](https://github.com/home-assistant/core/tree/2026.12.0/homeassistant/components/prusalink).

File browser implementation reference: https://github.com/prusa3d/Prusa-Link/blob/master/prusa/link/web/files.py

## Releases

1. Update the manifest version and changelog, and merge the change to main.
2. Let all Validate jobs pass.
3. Push a matching version tag, for example `v0.4.2`, or run the Publish release workflow manually.
4. The workflow runs tests and hassfest, checks tag/manifest agreement and publishes `prusa_extras.zip`. Existing releases are never overwritten.

The ZIP contains runtime integration files at its root; HACS installs them into `custom_components/prusa_extras`. Source files, tests and wiki sources are excluded. No release is needed for documentation-only changes.

## Documentation

Wiki pages are maintained in `docs/wiki/` on main. The Publish wiki workflow copies those pages to the GitHub wiki without deleting unrelated pages. Edit the repository sources so changes are reviewed and retained there.

See [TEST_RESULTS.md](https://github.com/bwalshin/prusa-extras/blob/main/TEST_RESULTS.md) for validation coverage and limits.
