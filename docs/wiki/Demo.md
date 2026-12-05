# Demo printer

Install Prusa Extras using the [installation guide](https://github.com/bwalshin/prusa-extras/wiki/Installation), then add a separate demo entry.

1. Select **Settings → Devices & services → Add integration → Prusa Extras**.
2. Choose **Demo printer (sample data)**, then submit the confirmation form.
3. Open **Prusa Extras Demo** to see the simulated job values.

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

## Browse sample files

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
