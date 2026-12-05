# Prusa Extras — 0.4.1

Supplementary local PrusaLink sensors for Home Assistant **2026.12.0**, built around
the MK3S / Raspberry Pi PrusaLink **0.8.1** responses supplied for this project.
The real-printer entry has been confirmed to load on the user's installation and
read idle diagnostics and storage. Live print metadata still needs verification
during a physical print. Automated tests use real Home Assistant 2026.12.0 with
mocked responses; the offline demo uses the same entities and conversion pipeline.

## Install or take over updates with HACS

Requires **Home Assistant 2026.12.0 or newer** and HACS.

1. Open **HACS → menu (⋮) → Custom repositories**.
2. Add **https://github.com/bwalshin/prusa-extras** as type **Integration**.
3. Search HACS for **Prusa Extras** and download the latest release.
4. Restart Home Assistant.
5. For a new installation, add **Prusa Extras** under Settings → Devices & services.

If you already installed manually, keep your configured entries. HACS manages
updates to the same `custom_components/prusa_extras` folder; do not delete the
integration entries or saved history. Existing entity IDs remain unchanged.
HACS releases include the icon/translation/demo assets. Future releases can be
downloaded from the HACS UI; restart HA after updating Python integration code.

[Open the repository in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=bwalshin&repository=prusa-extras&category=integration)

This is a custom repository, not a submission to the default HACS catalog.
See [RELEASING.md](RELEASING.md) for the release workflow.

## Update from an earlier version

Replace the `custom_components/prusa_extras` folder and restart HA. Keep both
existing live and demo entries. Version 0.4.1 includes explicit add-device menu
labels and sets display defaults to **GB** for storage and **h** for original
estimated duration, elapsed print time and remaining print time, with two decimal
places suggested for display. Native API values remain bytes/seconds internally.
Existing automatic defaults are updated on load; explicitly selected user units
are preserved. Entity IDs and existing entries are preserved.

If the menu still looks stale, close the dialog, refresh the HA page (or reopen
the companion app), then start a new Add device flow.

## Add the demo

1. Replace **/config/custom_components/prusa_extras** with the same folder from
   this ZIP. Keep your existing integration entry; no deletion or credential
   changes are needed.
2. Restart Home Assistant.
3. Select **Settings → Devices & services → Add integration → Prusa Extras**.
4. Choose **Demo printer (sample data)**, then submit the confirmation form.
5. Open **Prusa Extras Demo** to see the simulated job values.

The demo is a separate device, clearly named Demo. It requires no credentials,
creates no HTTP client, and never contacts your printer. The live entry and its
entity IDs are preserved. If the old login form is still displayed, close it and
start a fresh Add integration flow after restarting HA.

The sample shows **PLA**, **127.95 g**, **40.60819 m**, **97.67 cm³**, cost **3.20**
with currency unspecified, and original estimated duration **13h 52m 37s**.
Elapsed time starts at **1h 46m 2s**, and remaining time at **12h 9m**. Values may
be a few seconds beyond these by the time you open the device.

Open the demo entry's **Configure/options → Simulated state** screen to choose:

| Scenario | Behavior |
| --- | --- |
| PRINTING | Starts from sample progress of 12%; elapsed/remaining time advances at the selected active interval (10 seconds by default) |
| PAUSED | Freezes sample elapsed and remaining time |
| FINISHED | Progress 100%, remaining time zero; file metadata remains available |
| STOPPED | Reports a canceled/stopped print and records its last-print summary |
| IDLE | Print-specific fields show Unknown; diagnostics remain available |
| OFFLINE | Connection becomes Disconnected; current data becomes Unavailable; saved summary remains visible |
| ERROR | Printer problem turns on; printer message identifies the simulated error |

Changing scenario applies immediately to the running demo and resets sample timing; it does not reload the integration, so observed lifecycle transitions can trigger automations. This is a UI/data simulation,
not a measurement of actual extrusion or a model of printer heating/cooling.
Only one demo entry is allowed. Delete that entry when finished testing.

## Install

1. Download the repository source ZIP, or download the **prusa_extras.zip** release asset.
2. For a source ZIP, copy **custom_components/prusa_extras** into your HA config.
   For the release asset, extract its contents into **/config/custom_components/prusa_extras**.
   Do not add another nested folder. The result must be
   **`/config/custom_components/prusa_extras/manifest.json`** on HA OS.
   Create `custom_components` if needed. Use your usual file-access tool, such as
   Samba or Studio Code Server. The ZIP itself does not belong in `custom_components`.
3. Restart Home Assistant.
4. Open **Settings → Devices & services → Add integration** and search for
   **Prusa Extras**.
5. Choose **Connect a printer**, then enter your printer's **local** PrusaLink address, username, and password.
   Use the same login credentials as the existing PrusaLink integration. For the
   MK3S Raspberry Pi setup, use the username/password you chose during PrusaLink
   setup. Do not use your Prusa cloud-account password or substitute the API key.
6. Open the newly created **Extras** device to inspect the entities.

The existing PrusaLink integration remains installed. Extras creates its own
device entry so you can identify its entities and remove it independently.
No YAML configuration is required. Dependency installation requires internet
access the first time, as with other Python-based integrations.

## Connected versus unavailable

When a refresh succeeds but no print is active, print-specific sensors show
**Unknown**. Optional fields absent from a successful response, such as SD-card
free space, also show Unknown. A failed refresh makes current-data entities **Unavailable**;
this can indicate power off, network loss, rejected credentials or an API error.
The integration cannot distinguish power off from network loss.

When a print starts, values appear on the next poll. After reconnecting while
idle, fields return from Unavailable to Unknown. Numeric sensors cannot display
a text state such as "Not printing" in place of a number.

A local `brand/` folder now contains light and dark integration icons in standard
and high-resolution sizes. Restart HA after replacing the entire integration
folder, including `brand/`, then refresh the page or reopen the companion app.
If a placeholder is cached, a hard refresh may be needed.

## Job details and file metadata

Version 0.4.0 adds **Job details** and **File metadata** sensors. Existing entity
IDs and the previous connectivity/history/lifecycle features are preserved.

**Job details** shows the current print/printer state (for example, printing,
paused or idle). Its attributes collect filename, job ID, progress, file size,
paths, slicer metadata, and the effective polling profile/interval in one place.
It shows idle with no old filename when no job is active, and becomes Unavailable
when the normal API refresh fails.

**File metadata** is a separate saved inspection snapshot. Open the integration
entry's **Configure/options → Browse file metadata** screen, select a storage,
then a folder or file. Selecting a file shows its available metadata immediately
and updates this sensor, without changing the active print or integration
settings. The inspected file remains visible while idle/offline and after a
reload. It is not automatically refreshed: reopen/select the file to read again.

The browser reads only `/api/v1/storage` and `/api/v1/files/{storage}/{path}` with
JSON responses. It does not upload, delete, start prints or download raw G-code.
Folder/file requests occur only while you browse, not on every polling cycle.
Folder contents are displayed 50 items at a time, with next/previous pages,
parent-folder navigation, storage switching and refresh. Metadata responses are
limited to 2 MiB; missing fields remain unknown rather than being inferred.

Metadata is read from the printer's response, so available information differs
between storage types, files and PrusaLink versions. In particular, an SD-card
file may have less metadata than a locally uploaded file. The live browser still
needs verification against the user's storage responses; its shape was checked
against Prusa's API specification and Raspberry Pi server source.

### Try the browser without printing

1. Open **Prusa Extras Demo → Configure/options → Browse file metadata**.
2. Select **Demo local (/local)**.
3. Select **File: Calibration Cube.gcode** to inspect a sample with PLA, 12.5 g,
   4.2 m, and a 30-minute original estimate.
4. Choose **Back to files**, then **Folder: Samples**, then **Example Frame.gcode**
   to see the original sample's 127.95 g / 40.60819 m estimates.
5. Close the browser. The **File metadata** sensor retains the selected snapshot.

Browsing does not change the active demo print, its saved last-print summary,
connection status or last-successful-poll timestamp. A failed browse displays an
error with refresh/navigation available and does not erase polling settings.

## Connectivity, last print and lifecycle automations

Version 0.3.0 adds seven entities alongside the existing ones:

| Entity | Purpose |
| --- | --- |
| Printer connection | Connected/Disconnected for successful local PrusaLink API polling; remains available when a refresh fails |
| Last successful update | Timestamp of the latest successful refresh; stays visible offline |
| Last print summary | Previous ended print's filename, with material/usage/timing/outcome attributes |
| Last print outcome | finished, stopped, error or unknown |
| Last print duration | Latest reported elapsed time from the ended print, displayed in hours |
| Last print estimated filament weight | The ended file's estimated whole-job weight in grams |
| Print lifecycle | Event entity for started, paused, resumed, finished, stopped and error observations |

Connection refers to the **local API**, not the Prusa Connect cloud or a direct
power/USB sensor. A network error, rejected credentials or API failure may all
prevent successful polling. If the API on your Pi keeps responding while the
physical printer is off, connection can still show Connected; inspect Printer
problem/message for the printer's own health report.

Saved summary attributes include job ID, filename, filament type, estimated
weight/length/volume/cost, original estimated duration, latest elapsed time,
first/last observation timestamps, end observation timestamp, outcome and reason.
These are observations and slicer estimates, not measured filament consumption.
No currency is inferred for the stored cost. The summary stays unchanged during
the next active print and remains visible while idle/offline or after restarting
HA. It starts Unknown until a previous print can be summarized.

Only a reported FINISHED or STOPPED state proves that outcome. If a job vanishes
into idle or is replaced without a terminal observation, outcome is **unknown**.
A reported error is recorded as an error outcome if that job subsequently
vanishes; a recoverable error does not immediately end the print. The integration
retains one ended print, not a full print-history database.

Each entry has separate persistent history (including the demo). Active jobs are
checkpointed about every five minutes, transitions are saved promptly, and unload
flushes the latest data. Deleting the integration entry deletes that saved history.
After a sudden power loss, the active snapshot may be up to five minutes old.

### Lifecycle events

The event entity emits only observed transitions between successful polls.
Repeated states do not emit duplicates. The first observation at startup and the
first one after a communication gap establish a baseline without replaying events.
A terminal state first seen after reconnect can update the saved summary without
sending a delayed completion notification. Events that occur entirely between
polls or while HA is offline may be missed.

For advanced automations, event-bus type **prusa_extras_print_event** includes
`event_type`, `device_id`, `config_entry_id`, `printer_id`, `job_id`, `filename`,
`previous_state`, `state`, `observed_at` and `demo`. Filter by device_id when
more than one printer/demo is configured.

### Optional UI automation blueprint

1. Copy the included **blueprints/automation/prusa_extras/print_lifecycle.yaml**
   to **/config/blueprints/automation/prusa_extras/print_lifecycle.yaml**. This is
   a separate optional copy, outside the integration folder.
2. Open **Settings → Automations & scenes → Blueprints**. Reload automations if
   the file does not appear, then choose **Prusa Extras — Print lifecycle action**.
3. Select the live or demo device, an event such as Print finished, and the
   actions to run (for example, a notification).

No messages or actions are sent until you create and enable an automation. To
exercise it without a real print, switch the demo from PRINTING to PAUSED and
back to PRINTING, then FINISHED. You should observe paused, resumed and finished
once each. Choose IDLE then PRINTING to observe started. OFFLINE then PRINTING
checks reconnection without sending a fabricated started event.

## What it adds

With the supplied snapshot, 31 entities are created: 24 sensors, 6 binary
sensors, and 1 event entity. Storage entries are discovered dynamically, so that count varies.
Entity IDs are assigned by Home Assistant from the device and entity names.

| Sensor | Source | Example |
| --- | --- | --- |
| Filament type | `job.file.meta.filament_type` | PLA |
| Estimated filament weight | `filament used [g]` | 127.95 g |
| Estimated filament length | `filament used [mm]`, converted | 40.60819 m |
| Estimated filament volume | `filament used [cm3]` | 97.67 cm³ |
| Estimated filament cost | `filament cost` | 3.20 |
| Original estimated duration | `estimated_print_time` | 13.88 h |
| Elapsed print time | `job.time_printing` | 1.77 h |
| Remaining print time | `job.time_remaining` | 12.15 h |
| Layer height | `layer_height` | 0.15 mm |
| Infill | `fill_density` | 20% |
| Brim width | `brim_width` | 5 mm |
| Maximum print height | `max_layer_z` | 20 mm |
| Printer message | `printer.status_printer.message` | OK |
| Prusa Connect message | `printer.status_connect.message` | OK |
| PrusaLink version | `version.server` | 0.8.1 |
| Storage free space, one per path | `storage[].free_space` | 25.63 GB |

| Binary sensor | Meaning |
| --- | --- |
| Ironing | Whether the slicer enabled ironing |
| Inaccurate time estimates | On when Prusa reports inaccurate estimates |
| Printer problem | On when `status_printer.ok` is false |
| Storage read only, one per path | Whether that storage is read-only |

The supplied SD-card entry has no free-space value. Its free-space entity is
therefore Unknown while the printer is connected, while its read-only entity is on. This is expected.

### Attributes

The **Filament type** entity carries job ID/state, filename, file size, paths,
modification timestamp, download/thumbnail references, and the entire returned
`slicer_metadata` object. This preserves per-tool arrays, slicer nozzle and
temperature settings, intended printer model, and G-code capability flags.

The **PrusaLink version** entity carries the complete `version` and
`printer_configuration` objects, including firmware/SDK/API versions, location,
nozzle diameter, farm mode, minimum extrusion temperature, and capabilities.
These static values refresh when the integration is loaded or reloaded.

Message entities include `ok` and the full message as attributes. Storage entities
include the original storage entry as attributes. Raw metadata remains local to
your HA instance; it can contain filenames, serial numbers and configured names.
Downloaded integration diagnostics omit credentials and redact these identifiers.

## Polling and currency

Open the Prusa Extras integration's **Configure/options → Polling and currency settings** screen to change:

- **Adaptive polling:** enabled by default. Active jobs use 10 seconds; idle printers use 60 seconds.
- **Active interval:** configurable from 5 to 60 seconds; includes paused, busy, attention and error states.
- **Idle interval:** configurable from 15 to 300 seconds, at least as long as the active interval.
- **Failed updates:** retries back off from at least 60 seconds to 120, 240 and at most 300 seconds. A successful response restores the appropriate active/idle interval.
- **Fixed interval:** disable Adaptive polling to use the old fixed interval, 30 seconds by default, configurable from 10 to 300. An existing custom fixed value is retained for that mode.
- **Slicer currency code:** blank by default. Enter a three-letter code such as
  USD only if it matches your slicer settings. No conversion takes place.

Each normal Extras refresh makes **one GET to `/api/v1/status` and one GET to
`/api/v1/job`**, shared by all its entities. `/api/v1/info` and `/api/version` are
read once per load. The existing integration continues to make its own requests.
Every sensor reflects the latest poll; duration entities do not count every
second between polls. No raw file downloads, printer commands or inventory writes
are performed. A small last-print tracking record is saved in HA local storage.

## Data behavior

- Filament weight/length/volume/cost describe the **whole sliced file**. They are
  not live extruded amounts or physical spool inventory.
- Material comes directly from job metadata, independent of the legacy material
  field used by the built-in integration.
- While the printer is connected, absent fields show **Unknown**; legitimate zero and false values are kept. **Unavailable** is reserved for failed communication/data refresh, including an off or unreachable printer. No last-job values are retained or invented while idle.
- No active job / HTTP 204 clears job-derived entities and attributes. IDLE/READY
  status also clears old metadata. If the printer returns a completed or stopped
  job, its metadata remains visible until Prusa clears that job.
- A paused job retains the durations Prusa returns. There is no local countdown
  guessing through a pause.
- Mismatched job IDs between sequential responses temporarily clear the job data;
  the next consistent poll restores it.
- A disconnect makes current-data entities unavailable. Connection, last-success timestamp and last-print summary remain readable. Normal polling restores them on
  reconnect. Invalid credentials trigger HA's reauthentication flow.
- Unknown or newly returned metadata keys stay available inside `slicer_metadata`.
  There is no inference of spool identity, color, manufacturer or remaining weight.

## Installation trial

Use the same job where possible; allow one polling interval after each change.

1. While printing, compare filament weight, length and duration against the
   Prusa responses. Remaining and elapsed time should track the printer.
2. Confirm the local storage value and SD-card behavior described above.
3. Inspect Filament type attributes for per-tool values and slicer settings.
4. When practical, check paused and completed job behavior. Do not interrupt a
   valuable print just to test these states.
5. With the printer idle, temporarily disconnect/reconnect it and confirm that
   entities become unavailable and then recover.
6. Reload Extras and restart HA once; confirm entities retain their IDs.

If an expected field is absent, share the relevant entity attributes or redacted
diagnostics. For load errors, copy the log entry mentioning `prusa_extras`.

## Removal

Delete the **Prusa Extras** integration entry under Devices & services. Then, if
desired, remove `/config/custom_components/prusa_extras` and restart HA. The
built-in PrusaLink integration is independent.

## Development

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
