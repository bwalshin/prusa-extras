# Troubleshooting

## Unknown and Unavailable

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

## Confirm a live installation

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

## Reporting a problem

Open an [issue](https://github.com/bwalshin/prusa-extras/issues) with your integration version, Home Assistant version, printer model, PrusaLink version, expected behavior and relevant logs. Redact credentials, serial numbers, local addresses and personal filenames. Downloaded integration diagnostics redact credentials and identifying fields.

Live idle diagnostics and file browsing have been confirmed on an MK3S Raspberry Pi PrusaLink 0.8.1 setup. A physical print-cycle test remains pending; demo and automated tests cover print transitions.
