# Updates and migration

## Update through HACS

Open Prusa Extras in HACS, download the available update, then restart Home Assistant. Keep existing live and demo entries; HACS updates the same `custom_components/prusa_extras` folder. Credentials, entity IDs and saved last-print history are preserved.

## Switch from manual installation to HACS

Follow the [HACS installation guide](https://github.com/bwalshin/prusa-extras/wiki/Installation#hacs). Do not delete your existing integration entries.

## Manual updates

Replace the `custom_components/prusa_extras` folder and restart HA. Keep both
existing live and demo entries. Version 0.4.1 includes explicit add-device menu
labels and sets display defaults to **GB** for storage and **h** for original
estimated duration, elapsed print time and remaining print time, with two decimal
places suggested for display. Native API values remain bytes/seconds internally.
Existing automatic defaults are updated on load; explicitly selected user units
are preserved. Entity IDs and existing entries are preserved.

If the menu still looks stale, close the dialog, refresh the HA page (or reopen
the companion app), then start a new Add device flow.

See the [changelog](https://github.com/bwalshin/prusa-extras/blob/main/CHANGELOG.md) and [releases](https://github.com/bwalshin/prusa-extras/releases) for version-specific changes.
