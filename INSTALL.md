# HACS installation and migration — 0.4.1

This source is prepared for **https://github.com/bwalshin/prusa-extras**.
The repository and first GitHub release must be published before the URL works
in HACS. See RELEASING.md for that first publication step.

Once published:

1. Open HACS → menu (⋮) → Custom repositories.
2. Add **https://github.com/bwalshin/prusa-extras** as category **Integration**.
3. Search for **Prusa Extras**, then download the latest release.
4. Restart HA. Keep all existing Prusa Extras live/demo entries.

HACS takes over the same custom_components/prusa_extras folder. Existing entity
IDs, configured credentials and saved history remain. Future versions appear as
updates in the HA/HACS UI. Restart HA after updates to the Python integration.

The release asset **prusa_extras.zip** contains integration files at its root.
If installing manually from that asset, extract it directly into
**/config/custom_components/prusa_extras**; do not create another nested folder.

# Existing feature checks

1. Extract the ZIP.
2. Replace **/config/custom_components/prusa_extras**, including **brand/**.
3. Restart Home Assistant. Keep your existing live and demo entries.

Two new sensors appear: **Job details** and **File metadata**. With the sample
storage paths, each device now has 31 entities.

## New options menu

Click the gear beside the printer or demo entry:

- **Polling and currency settings:** adaptive polling is on by default, using
  10 seconds during active jobs and 60 seconds while idle. Both are configurable.
  Connection failures back off to at most 300 seconds. Disable adaptive polling
  to keep using a fixed interval; your old fixed value is retained.
- **Browse file metadata:** select storage, folder and file. Metadata is displayed
  and saved on the separate File metadata sensor. This is read-only browsing.
- **Simulated state:** available on the Demo entry; the existing demo test states
  are now behind this menu choice.

## Test without a real print

Open **Prusa Extras Demo → gear → Browse file metadata → Demo local (/local) →
File: Calibration Cube.gcode**. Expect PLA, 12.5 g, 4.2 m and a 30-minute estimate.
The active job remains the original 127.95 g sample. Inspect Job details and
Printer connection attributes to see the active polling profile and interval.

The browser does not download raw G-code or start/delete/upload files. Its live
storage behavior still needs a check on your printer; offline demo, mock HTTP,
HA UI flows and persistence have been tested.

The prior lifecycle automation blueprint remains in the ZIP. Existing entity
IDs, saved last-print data, explicit unit choices, icons and GB/h defaults remain.
HACS packaging is included in this prepared repository.
