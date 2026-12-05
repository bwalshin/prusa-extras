# Print history and automations

The integration includes these connectivity, last-print and lifecycle entities:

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
