"""Actual HA states, event delivery and history restored while offline."""

from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.data_entry_flow import FlowResultType

from custom_components.prusa_extras.const import PRINT_EVENT
from tests.test_setup import prepare


async def test_events_history_offline_restart_and_entry_removal(hass):
    await prepare(hass)
    received = []

    async def collect(event):
        received.append(dict(event.data))

    unsubscribe = hass.bus.async_listen(PRINT_EVENT, collect)

    async def scenario(entry, state):
        menu = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(menu["flow_id"], {"next_step_id": "demo"})
        result = await hass.config_entries.options.async_configure(flow["flow_id"], {"demo_state": state})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    def find(suffix):
        return next(state for state in hass.states.async_all() if state.entity_id.endswith(suffix))

    with patch(
        "custom_components.prusa_extras.AsyncClient", side_effect=AssertionError("Unexpected network")
    ):
        flow = await hass.config_entries.flow.async_init("prusa_extras", context={"source": "user"})
        form = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "demo"})
        result = await hass.config_entries.flow.async_configure(form["flow_id"], {})
        entry = result["result"]
        await hass.async_block_till_done()
        assert not received  # Loaded during a print: no fabricated start event.
        assert find("printer_connection").state == "on"
        assert find("last_print_summary").state == "unknown"

        await scenario(entry, "IDLE")
        assert find("last_print_outcome").state == "unknown"  # outcome string, not proven finished
        await scenario(entry, "PRINTING")
        await scenario(entry, "PAUSED")
        await scenario(entry, "PAUSED")
        await scenario(entry, "PRINTING")
        await scenario(entry, "FINISHED")
        await scenario(entry, "FINISHED")
        assert [item["event_type"] for item in received] == ["started", "paused", "resumed", "finished"]
        assert all(
            item["config_entry_id"] == entry.entry_id and item["device_id"] and item["demo"]
            for item in received
        )
        assert find("print_lifecycle").attributes["event_type"] == "finished"
        assert find("last_print_outcome").state == "finished"
        assert float(find("last_print_duration").state) == pytest.approx(49957 / 3600)
        assert find("last_print_summary").attributes["filament_type"] == "PLA"
        assert find("last_print_summary").attributes["filament_weight"] == 127.95
        original_summary_id = find("last_print_summary").entity_id
        last_success = find("last_successful_update").state

        await scenario(entry, "OFFLINE")
        assert find("printer_connection").state == "off"
        assert find("remaining_print_time").state == "unavailable"
        assert find("last_print_summary").state == "DEMO - Example Frame.gcode"
        assert find("last_successful_update").state == last_success
        assert len(received) == 4
        # Unload/reload simulates startup while the printer remains unreachable.
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert find("printer_connection").state == "off"
        assert find("last_print_summary").entity_id == original_summary_id
        assert find("last_print_outcome").state == "finished"
        assert find("last_print_summary").attributes["filament_weight"] == 127.95
        assert find("last_successful_update").state == last_success
        assert len(received) == 4
        # Reconnection is a baseline; do not replay starts/completions.
        await scenario(entry, "PRINTING")
        assert find("printer_connection").state == "on"
        assert len(received) == 4
        await scenario(entry, "STOPPED")
        assert received[-1]["event_type"] == "stopped"
        assert find("last_print_outcome").state == "stopped"
        assert len(received) == 5
        key = entry.runtime_data.store.key
        await entry.runtime_data.async_save_history()
        history_path = Path(hass.config.path(".storage", key))
        assert history_path.exists()
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert not history_path.exists()
    unsubscribe()
