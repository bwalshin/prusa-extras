# Installation

Requires **Home Assistant 2026.12.0 or newer**, a reachable local PrusaLink instance, and its login credentials. HACS is recommended.

## HACS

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
See [Development](https://github.com/bwalshin/prusa-extras/wiki/Development) for the release workflow.

## Manual installation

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

## Removal

Delete the **Prusa Extras** integration entry under Devices & services. Then, if
desired, remove `/config/custom_components/prusa_extras` and restart HA. The
built-in PrusaLink integration is independent.
