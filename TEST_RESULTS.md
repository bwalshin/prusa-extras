# Prusa Extras 0.4.1 — HACS preparation verification

Result: **101 tests passed**. Ruff source and formatting checks passed.

Environment: Python 3.14.10, Home Assistant 2026.12.0, pyprusalink 3.0.0,
probatio 0.13.0. There is one upstream HA HTTP-server deprecation warning about
inheriting aiohttp's web.Application. No test failed.

## Version 0.4.0 checks

- Job details exposes the correct state, filename and job ID. During idle it
  reports idle, clears the filename, and shows the effective idle interval.
- Adaptive polling selects active/idle intervals from actual response states.
  Defaults are 10 seconds active and 60 seconds idle. Consecutive failed refreshes
  select 60, 120, 240 and at most 300 seconds, and success restores active timing.
- Fixed mode retains a selected legacy scan interval even during failures.
- Settings bounds, active-versus-idle ordering and currency validation are tested.
- An actual HA options flow navigates the demo storage, opens a file, displays
  its metadata and publishes a File metadata sensor state with 12.5 g and 4.2 m.
- Selecting a demo file leaves active-job tracking, existing options and the last
  successful polling timestamp unchanged. Closing does not save empty options.
- Selected metadata is restored after an integration reload, independently of
  the active 127.95 g demo job.
- HA frontend schema serialization includes nonblank storage labels.
- The actual pyprusalink client plus mocked HTTP transport performs only GETs
  for storage, folders and file metadata with Accept: application/json. Filenames
  containing spaces, #, brackets and & are encoded correctly. No raw endpoint is
  requested, and no print-control/file-write requests are made.
- A successful metadata read does not falsely reset a failed polling connection.
- Folder failures retain navigation context, return a recoverable options-form
  error, and preserve settings and selected metadata.
- Invalid storage/path traversal selections are rejected. A 125-file listing
  paginates into 50, 50 and 25 choices without network requests for pagination.

## Previous behavior retained

- An actual HA config-entry flow registers **31 real entity states** for the
  supplied storage paths, with the existing IDs and GB/h defaults preserved.
- Printer connection stays available and changes to off on a failed refresh.
  Current-data fields become unavailable while cached history stays readable.
- Last successful update is maintained while online and retained while offline.
- Complete idle → printing → paused → printing → finished observations emit
  started, paused, resumed and finished once each; repeated states do not repeat
  the event. Stopped and error observations are separately tested.
- The actual event entity and HA event bus receive lifecycle events carrying
  the correct config entry, device ID and demo flag.
- The last-print summary contains material, estimated filament usage, observed
  timing and a justified outcome; recoverable errors do not prematurely end jobs.
- A job disappearing into idle without terminal evidence records an unknown
  outcome, rather than a fabricated finished event. An explicit terminal printer
  state can establish the outcome even without a full job payload.
- A missing job payload while printer status remains active is treated as a
  telemetry gap, not as the end of a job.
- Active tracking and summaries serialize defensively. Terminal responses missing
  file metadata preserve previously observed filament data and filename.
- Last-print data and the last-success timestamp are saved to HA local storage.
  An unload/reload while offline restores the same summary on the same entity IDs.
- Reconnect and initial startup establish a baseline; they do not replay events.
- A new run after a reported terminal state can reuse the prior job ID.
- Removing the entry deletes its saved history record.
- Live API setup can proceed offline for connectivity/history; rejected
  credentials still raise ConfigEntryAuthFailed and close the owned client.
- Demo scenario changes apply without reloading, allowing automation testing.
  OFFLINE and STOPPED scenarios are included. No network client is created for demo.
- The optional automation blueprint is validated with Home Assistant's own
  automation blueprint schema, including its three declared inputs.

## Previous behavior retained

- Filament estimates, timing and slicing conversions match the supplied MK3S data.
- Missing fields are Unknown while connected; valid zero and false values survive.
- Idle state clears active-job data; successful reconnect restores available data.
- Storage arrays/objects, absent free-space values, storage discovery and removal
  are handled. SD-card free space is Unknown when not supplied.
- UI setup, address checks, authentication errors, options and unit bounds work.
- Explicit user-selected units are preserved; automatic old B/s defaults migrate.
- Actual pyprusalink HTTP client tests cover Digest authentication and HTTP 204.
- The local brand resolver loads all four PNG assets and falls back from logo to
  icon. Standard/high-resolution dimensions are checked.
- Diagnostic downloads omit credentials and redact personal identifiers/filenames.

## Live status and remaining validation

The user confirmed that 0.2.2 appeared to work. Earlier screenshots confirmed a
live PrusaLink 0.8.1 connection, idle printer diagnostics and storage values.

Version 0.4.0 was installed and the file browser was confirmed on the user's
physical HA instance. A real print-cycle test remains pending. Automated checks use actual HA classes/platforms with
mocked printer transport and offline demo data. HA reload and disk restoration
are tested; a complete operating-system reboot has not been exercised here.

Polling can miss brief transitions; no polling integration can guarantee
notifications for states it never observes. A power-off printer cannot be
reliably distinguished from a network or API failure by these endpoints.

Active context is checkpointed about every five minutes, transitions are saved
promptly, and unload flushes the latest snapshot. A sudden host power loss may
lose changes since the last checkpoint. Only one ended-print summary is retained.

The user confirmed that the file browser works against the physical printer storage. Its API requests
and response shape were checked against the Prusa specification and RPi server
source; the automated transport uses mocked responses. Browser UI validation
covers HA options flows and frontend schema serialization, rather than a full
rendered browser screenshot. GitHub publication completed at https://github.com/bwalshin/prusa-extras.

## HACS packaging status

- HACS metadata declares HA 2026.12.0 minimum, the integration-only ZIP filename,
  versioned releases and a hidden default-branch download.
- The release asset is reproducible and includes runtime files, icons, demo JSON,
  translations and the license, without tests or a second integration directory.
- Release-tag/manifest mismatch is rejected. The expected v0.4.1 package builds.
- GitHub Actions workflow YAML parses and declares limited default permissions;
  the release job alone has permission to create a GitHub release.
- No runtime code or existing entity IDs changed from the user-tested 0.4.0.
- GitHub-hosted tests (101), Ruff and hassfest passed for the release commit.
- Version v0.4.1 is published with the 441,683-byte prusa_extras.zip asset.
- The first HACS validation found missing repository description/topics. The
  description is now set; topics and a successful rerun still need confirmation.
- The live physical print-cycle check remains pending.
