# Sensors and data

With the example MK3S storage paths, 31 entities are created: 24 sensors, 6 binary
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

## Job details

**Job details** shows the current print/printer state (for example, printing,
paused or idle). Its attributes collect filename, job ID, progress, file size,
paths, slicer metadata, and the effective polling profile/interval in one place.
It shows idle with no old filename when no job is active, and becomes Unavailable
when the normal API refresh fails.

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
