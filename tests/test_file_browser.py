"""Read-only metadata browsing with actual pyprusalink/HTTP transport and HA UI."""

from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import probatio
import pytest
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.config_validation import custom_serializer
from homeassistant.helpers.update_coordinator import UpdateFailed
from pyprusalink import PrusaLink

from custom_components.prusa_extras.coordinator import PrusaExtrasCoordinator
from custom_components.prusa_extras.file_browser import MetadataBrowser, metadata_path
from tests.test_setup import prepare


@pytest.mark.parametrize(
    "storage,parts",
    [
        ("../local", ()),
        ("http://elsewhere", ()),
        ("/local", ("..",)),
        ("/local", (".",)),
        ("/local", ("a/b",)),
        ("/local", ("a\\b",)),
        ("/local", ("raw",)),
        ("/local", ("a\0b",)),
    ],
)
def test_invalid_paths(storage, parts):
    with pytest.raises(ValueError):
        metadata_path(storage, parts)


def test_filename_encoding():
    assert metadata_path("/local", ("PrusaLink gcodes", "Frame #1[2] & blue.gcode")) == (
        "/api/v1/files/local/PrusaLink%20gcodes/Frame%20%231%5B2%5D%20%26%20blue.gcode"
    )
    assert "%252e%252e" in metadata_path("/local", ("%2e%2e",))


async def test_real_client_storage_folder_file_metadata_gets_only(hass, entry, responses):
    requests = []
    detail = deepcopy(responses["job"]["file"])
    detail.update(name="Frame #1[2] & blue.gcode", display_name="Frame #1[2] & blue.gcode", type="PRINT_FILE")
    payloads = {
        "/api/v1/storage": {
            "storage_list": [
                {"path": "/local", "name": "PrusaLink gcodes", "available": True},
                {"path": "/sdcard", "available": False},
            ]
        },
        "/api/v1/files/local/": {
            "type": "FOLDER",
            "children": [{"type": "FOLDER", "name": "PrusaLink gcodes"}],
        },
        "/api/v1/files/local/PrusaLink gcodes": {
            "type": "FOLDER",
            "children": [{"type": "PRINT_FILE", "name": detail["name"]}],
        },
        "/api/v1/files/local/PrusaLink gcodes/Frame #1[2] & blue.gcode": detail,
    }

    def respond(request):
        requests.append(request)
        assert request.method == "GET"
        assert request.headers["accept"] == "application/json"
        assert not request.url.query
        assert not request.url.path.endswith("/raw")
        return httpx.Response(200, json=payloads[request.url.path])

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(respond), headers={"Accept": "application/json"}
    ) as client:
        api = PrusaLink(client, "http://printer.test", "maker", "password")
        coordinator = PrusaExtrasCoordinator(hass, entry, api, responses["info"], responses["version"])
        coordinator.async_set_update_error(UpdateFailed("Previous poll failed"))
        browser = MetadataBrowser(coordinator)
        await browser.storages()
        assert len(browser.items) == 1
        await browser.choose("item_0")
        await browser.choose("item_0")
        assert await browser.choose("item_0") == "detail"
        assert coordinator.selected_file["file"]["meta"]["filament used [g]"] == 127.95
        assert not coordinator.last_update_success
        assert coordinator.last_successful_update is None
        assert "127.95" in browser.detail_text()
        assert len(requests) == 4
        assert b"%23" in requests[-1].url.raw_path
        assert b"%26" in requests[-1].url.raw_path


async def test_pagination_and_invalid_selection():
    coordinator = SimpleNamespace(config_entry=SimpleNamespace(data={}))
    browser = MetadataBrowser(coordinator)
    browser.storage = "/local"
    browser.items = [{"name": f"file_{i}.gcode", "type": "PRINT_FILE"} for i in range(125)]
    assert len([x for x in browser.choices() if x.startswith("item_")]) == 50
    await browser.choose("next")
    assert "item_50" in browser.choices()
    await browser.choose("next")
    assert len([x for x in browser.choices() if x.startswith("item_")]) == 25
    assert "next" not in browser.choices()
    with pytest.raises(ValueError):
        await browser.choose("item_-1")
    await browser.choose("previous")
    assert browser.page == 1


async def test_demo_browser_ui_keeps_print_settings_and_history_independent(hass):
    await prepare(hass)
    with patch(
        "custom_components.prusa_extras.AsyncClient", side_effect=AssertionError("Unexpected network")
    ):
        flow = await hass.config_entries.flow.async_init("prusa_extras", context={"source": "user"})
        form = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "demo"})
        result = await hass.config_entries.flow.async_configure(form["flow_id"], {})
        entry = result["result"]
        await hass.async_block_till_done()
        coordinator = entry.runtime_data
        options, last_success = dict(entry.options), coordinator.last_successful_update
        active = deepcopy(coordinator.tracker.active)
        menu = await hass.config_entries.options.async_init(entry.entry_id)
        assert menu["menu_options"]["files"] == "Browse file metadata"
        screen = await hass.config_entries.options.async_configure(menu["flow_id"], {"next_step_id": "files"})
        assert screen["step_id"] == "files"
        # Validate frontend serialization too: labels must not become blank rows.
        fields = probatio.to_field_list(screen["data_schema"], custom_serializer=custom_serializer)
        assert ("item_0", "Demo local (/local)") in fields[0]["options"]
        screen = await hass.config_entries.options.async_configure(screen["flow_id"], {"selection": "item_0"})
        # Demo root sorts Samples folder before the Calibration Cube file.
        screen = await hass.config_entries.options.async_configure(screen["flow_id"], {"selection": "item_1"})
        assert screen["step_id"] == "file_details"
        assert "12.5" in screen["description_placeholders"]["details"]
        await hass.async_block_till_done()
        state = next(state for state in hass.states.async_all() if state.entity_id.endswith("file_metadata"))
        assert state.state == "Calibration Cube.gcode"
        assert state.attributes["filament_weight"] == 12.5
        assert state.attributes["filament_length"] == 4.2
        assert coordinator.tracker.active == active
        assert coordinator.last_successful_update == last_success
        assert dict(entry.options) == options
        # Closing the read-only flow must not save an empty options dictionary.
        closed = await hass.config_entries.options.async_configure(screen["flow_id"], {"selection": "close"})
        assert closed["type"] == FlowResultType.ABORT
        assert dict(entry.options) == options
        # The inspected metadata survives a reload separately from active print data.
        old_id = state.entity_id
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get(old_id).state == "Calibration Cube.gcode"
        assert entry.runtime_data.tracker.active["summary"]["filament_weight"] == 127.95
        details = next(state for state in hass.states.async_all() if state.entity_id.endswith("job_details"))
        assert details.state == "printing"
        assert details.attributes["job_id"] == 596
        assert details.attributes["filename"] == "DEMO - Example Frame.gcode"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_folder_failure_preserves_selection(hass, entry, responses):
    def respond(request):
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        api = PrusaLink(client, "http://printer.test", "maker", "password")
        coordinator = PrusaExtrasCoordinator(hass, entry, api, responses["info"], responses["version"])
        browser = MetadataBrowser(coordinator)
        browser.storage = "/local"
        browser.parts = ("Good Folder",)
        from pyprusalink.types import NotFound

        with pytest.raises(NotFound):
            await browser.folder(("Missing Folder",))
        assert browser.parts == ("Good Folder",)
        assert coordinator.selected_file is None
        from custom_components.prusa_extras.config_flow import PrusaExtrasOptionsFlow

        flow = PrusaExtrasOptionsFlow()
        flow.hass = hass
        flow._browser = browser
        old_options = dict(entry.options)
        with patch.object(PrusaExtrasOptionsFlow, "config_entry", property(lambda _: entry)):
            error = await flow.async_step_files({"selection": "refresh"})
        assert error["errors"] == {"base": "cannot_browse"}
        assert dict(entry.options) == old_options
