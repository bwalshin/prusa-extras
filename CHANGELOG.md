# Changes

## 0.4.1

- Add HACS custom-repository metadata and a minimum HA version of 2026.12.0.
- Add integration-only release ZIP packaging, including icons and demo data.
- Add validation/testing and tag-driven GitHub release workflows.
- Set maintainer, documentation and issue links for bwalshin/prusa-extras.
- No runtime behavior or entity IDs changed from 0.4.0.

## 0.4.0

- Add a Job details sensor with current state, filename, ID, progress and metadata.
- Add configurable adaptive polling: active/idle intervals and bounded failure backoff.
- Retain fixed polling mode and existing custom fixed interval values.
- Add read-only storage/folder/file metadata browsing to the options menu.
- Persist selected file metadata independently of active-job and last-print data.
- Add a File metadata sensor, demo files and folder pagination/navigation.
- Keep settings/demo controls in the new options menu without losing prior options.
- Leave HACS/repository setup for the next stage.

## 0.3.0

- Add local API connection and last-successful-update diagnostics.
- Retain a persistent last-ended-print summary, outcome, duration and estimated weight.
- Add a lifecycle event entity and prusa_extras_print_event bus events.
- Avoid duplicate or fabricated events at startup, reconnect and missed transitions.
- Load connectivity/history even when starting with the printer offline.
- Add STOPPED/OFFLINE demo scenarios and live scenario changes for automation tests.
- Include an optional HA automation blueprint for printer/event/action selection.
- Preserve existing entity IDs, icons, idle Unknown behavior, and GB/h defaults.

## 0.2.2

- Show Unknown for missing fields and idle print data when communication succeeds.
- Reserve Unavailable for failed refreshes or lost connections.
- Bundle a printer-and-plus integration icon with light/dark and 1x/2x assets.
- Verify idle → communication failure → reconnect state changes using real HA
  entity states, preserving existing IDs and GB/h display defaults.

## 0.2.1

- Fix blank add-device menu choices by supplying explicit labels.
- Default storage free-space display to GB.
- Default original estimated, elapsed and remaining print-time displays to h.
- Update existing automatic unit defaults on load while preserving explicit user
  selections and entity IDs.
- Verify displayed values and saved-default migration in actual HA platform tests.

## 0.2.0

- Add a setup menu with Connect a printer and Demo printer (sample data).
- Add an offline Demo device using the supplied MK3S response values with example
  identifiers and filenames. No address or credentials are needed.
- Add printing, paused, finished, idle and error scenarios in demo options.
- Advance demo elapsed time, remaining time and progress every polling interval.
- Preserve existing real-printer entries, credentials and entity identifiers.
- Confirm 55 automated checks with actual HA 2026.12.0 classes and platform setup.

## 0.1.0

- Initial supplementary PrusaLink integration with UI setup, job filament estimates,
  durations, slicing settings, storage and diagnostics.
