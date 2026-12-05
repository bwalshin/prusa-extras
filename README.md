# Prusa Extras

Supplementary local PrusaLink sensors and print information for **Home Assistant**.

Prusa Extras brings slicer metadata, filament estimates, printer diagnostics and
print lifecycle events into Home Assistant. It runs alongside the built-in
PrusaLink integration and reads directly from your printer's local API.

<p align="center">
  <img src="docs/images/sensors.png" alt="Prusa Extras sensors showing filament estimates, job details and print history" width="48%" />
  <img src="docs/images/events-and-diagnostics.png" alt="Prusa Extras print lifecycle events, connectivity and storage diagnostics" width="48%" />
</p>

## Features

- **Filament and slicer details:** material, estimated weight, length, volume and
  cost, layer height, infill, brim width and maximum print height.
- **Job details:** print state, filename, job ID, progress and available metadata
  together in one sensor's attributes.
- **Print timing:** original estimate, elapsed time and remaining time, displayed
  in hours by default.
- **Connectivity and diagnostics:** local API connection, last successful update,
  printer messages, software information and storage space in GB.
- **Last-print summary:** saved filename, outcome, timing and filament estimates,
  retained while idle or offline.
- **Lifecycle events:** observed start, pause, resume, finish, stop and error
  transitions for Home Assistant automations, with an optional blueprint.
- **File metadata browser:** inspect files on printer storage without starting a
  print; the selected metadata stays available in its own sensor.
- **Adaptive polling:** configurable active and idle intervals, with retry backoff
  when the printer is unreachable.
- **Offline demo:** explore entities, metadata and lifecycle behavior with sample
  data, without connecting to a printer.

## Compatibility

Requires **Home Assistant 2026.12.0 or newer**. Developed and tested around an
**MK3S with Raspberry Pi PrusaLink 0.8.1**. Available metadata varies by printer,
PrusaLink version, storage type and sliced file.

Live idle diagnostics and storage browsing have been verified. A complete
physical print-cycle test remains pending; automated tests and the demo cover
print-state transitions.

Filament values are whole-file slicer estimates. Spool identity, remaining
inventory and measured extrusion are not provided by these fields. The integration
uses read-only API requests and keeps saved history inside your HA installation.

## Documentation

The [project wiki](https://github.com/bwalshin/prusa-extras/wiki) contains setup
and usage guides:

- [Installation](https://github.com/bwalshin/prusa-extras/wiki/Installation)
- [Updates and migration](https://github.com/bwalshin/prusa-extras/wiki/Updates)
- [Demo printer](https://github.com/bwalshin/prusa-extras/wiki/Demo)
- [Sensors and data](https://github.com/bwalshin/prusa-extras/wiki/Sensors-and-data)
- [File metadata browser](https://github.com/bwalshin/prusa-extras/wiki/File-metadata-browser)
- [Polling and currency](https://github.com/bwalshin/prusa-extras/wiki/Polling-and-currency)
- [Print history and automations](https://github.com/bwalshin/prusa-extras/wiki/Print-history-and-automations)
- [Troubleshooting](https://github.com/bwalshin/prusa-extras/wiki/Troubleshooting)
- [Development and releases](https://github.com/bwalshin/prusa-extras/wiki/Development)

[Open in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=bwalshin&repository=prusa-extras&category=integration)
· [Latest release](https://github.com/bwalshin/prusa-extras/releases/latest)
· [Changelog](CHANGELOG.md)

## Support

Report bugs or suggest improvements through [GitHub issues](https://github.com/bwalshin/prusa-extras/issues).
See [test results](TEST_RESULTS.md) for current validation coverage.

Released under the [MIT license](LICENSE). This is an independent community
integration and is not affiliated with Prusa Research or Home Assistant.
