# Polling and currency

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
