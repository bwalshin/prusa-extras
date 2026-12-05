# File metadata browser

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
file may have less metadata than a locally uploaded file. The live browser has been confirmed against the printer's storage. Its request shape was also checked against Prusa's API specification and Raspberry Pi server source.


See [Demo](https://github.com/bwalshin/prusa-extras/wiki/Demo#browse-sample-files) to try the browser without a print.
