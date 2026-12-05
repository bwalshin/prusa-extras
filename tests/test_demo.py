"""Offline demo values, scenarios and isolation from the real printer entry."""

from types import MappingProxyType
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntry, ConfigEntryDisabler
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.prusa_extras.config_flow import PrusaExtrasOptionsFlow
from custom_components.prusa_extras.data import extract
from custom_components.prusa_extras.demo import demo_snapshot, load_demo_data
from tests.test_setup import prepare


def test_demo_uses_sample_values_and_preserves_fixture():
    data = load_demo_data()
    snapshot = demo_snapshot(data)
    values = extract(snapshot["job"])
    assert values["filament_type"] == "PLA"
    assert values["filament_weight"] == 127.95
    assert values["filament_length"] == 40.60819
    assert values["estimated_duration"] == 49957
    later = demo_snapshot(data, elapsed=60)
    assert later["job"]["time_printing"] == 6422
    assert later["job"]["time_remaining"] == 43680
    assert later["job"]["progress"] > snapshot["job"]["progress"]
    assert data["job"]["time_printing"] == 6362
    assert later["job"]["time_printing"] == later["status"]["job"]["time_printing"]


@pytest.mark.parametrize("state", ["PAUSED", "FINISHED", "IDLE", "ERROR"])
def test_scenarios(state):
    data = demo_snapshot(load_demo_data(), state, elapsed=120)
    assert data["status"]["printer"]["state"] == state
    if state == "IDLE":
        assert data["job"] is None
        assert "job" not in data["status"]
    else:
        assert data["job"]["state"] == state
        assert data["job"]["file"]["meta"]["filament used [g]"] == 127.95
    if state == "PAUSED":
        assert data["job"]["time_printing"] == 6362
    if state == "FINISHED":
        assert data["job"]["time_remaining"] == 0
        assert data["job"]["progress"] == 100
    if state == "ERROR":
        assert data["status"]["printer"]["status_printer"]["ok"] is False


def test_demo_completes_when_time_runs_out():
    snapshot = demo_snapshot(load_demo_data(), elapsed=50000)
    assert snapshot["job"]["state"] == "FINISHED"
    assert snapshot["job"]["time_remaining"] == 0


async def test_demo_options(hass):
    entry = ConfigEntry(
        domain="prusa_extras",
        version=1,
        minor_version=1,
        data={"demo": True},
        options={},
        source="user",
        title="Prusa Extras Demo",
        unique_id="prusa_extras_demo",
        discovery_keys=MappingProxyType({}),
        subentries_data=[],
    )
    flow = PrusaExtrasOptionsFlow()
    flow.hass = hass
    with patch.object(PrusaExtrasOptionsFlow, "config_entry", property(lambda _: entry)):
        form = await flow.async_step_demo()
        assert form["step_id"] == "demo"
        assert form["data_schema"]({}) == {"demo_state": "PRINTING"}
        result = await flow.async_step_demo({"demo_state": "PAUSED"})
        assert result["data"] == {"demo_state": "PAUSED"}


async def test_demo_full_flow_zero_network_and_independent_entry(hass, entry):
    await prepare(hass)
    # Add a real printer entry without setting it up or making network calls.
    entry = ConfigEntry(
        domain="prusa_extras",
        version=1,
        minor_version=1,
        data=dict(entry.data),
        options={},
        source="user",
        title="MK3S Extras",
        unique_id=entry.unique_id,
        discovery_keys=MappingProxyType({}),
        subentries_data=[],
        disabled_by=ConfigEntryDisabler.USER,
    )
    hass.config_entries._entries[entry.entry_id] = entry
    real_data, real_options = dict(entry.data), dict(entry.options)
    real_identity = entry.unique_id
    with (
        patch(
            "custom_components.prusa_extras.AsyncClient",
            side_effect=AssertionError("Demo made a network client"),
        ),
        patch(
            "custom_components.prusa_extras.config_flow.AsyncClient",
            side_effect=AssertionError("Demo validated a printer"),
        ),
    ):
        start = await hass.config_entries.flow.async_init("prusa_extras", context={"source": "user"})
        assert start["type"] == FlowResultType.MENU
        form = await hass.config_entries.flow.async_configure(start["flow_id"], {"next_step_id": "demo"})
        assert form["type"] == FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(form["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        demo_entry = result["result"]
        assert demo_entry.unique_id != real_identity
        assert dict(entry.data) == real_data
        assert dict(entry.options) == real_options
        assert demo_entry.data == {"demo": True}
        states = [state for state in hass.states.async_all() if "demo" in state.entity_id]
        assert len(states) == 31
        weight = next(state for state in states if state.entity_id.endswith("estimated_filament_weight"))
        assert weight.state == "127.95"
        assert not hasattr(demo_entry.runtime_data, "http_client")
        # Dynamic timing uses the same entity instance and data pipeline.
        coordinator = demo_entry.runtime_data
        before = coordinator.data["job"]["time_remaining"]
        coordinator.started -= 60
        await coordinator.async_refresh()
        assert coordinator.data["job"]["time_remaining"] < before
        # Reload through HA options: idle clears print-specific values.
        menu = await hass.config_entries.options.async_init(demo_entry.entry_id)
        options = await hass.config_entries.options.async_configure(menu["flow_id"], {"next_step_id": "demo"})
        saved = await hass.config_entries.options.async_configure(options["flow_id"], {"demo_state": "IDLE"})
        assert saved["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert hass.states.get(weight.entity_id).state == "unknown"
        job_details = next(
            state for state in hass.states.async_all() if state.entity_id.endswith("job_details")
        )
        assert job_details.state == "idle"
        assert job_details.attributes["filename"] is None
        assert job_details.attributes["polling_interval_seconds"] == 60
        # Online idle is unknown, a communication failure is unavailable, and
        # a successful idle refresh restores unknown without inventing values.
        coordinator = demo_entry.runtime_data
        elapsed = next(state for state in states if state.entity_id.endswith("elapsed_print_time"))
        ironing = next(state for state in states if state.entity_id.endswith("ironing"))
        assert hass.states.get(elapsed.entity_id).state == "unknown"
        assert hass.states.get(ironing.entity_id).state == "unknown"
        coordinator.async_set_update_error(UpdateFailed("Offline simulation"))
        await hass.async_block_till_done()
        assert hass.states.get(weight.entity_id).state == "unavailable"
        assert hass.states.get(ironing.entity_id).state == "unavailable"
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(weight.entity_id).state == "unknown"
        # Restore sample printing via options, then check duplicate protection.
        menu = await hass.config_entries.options.async_init(demo_entry.entry_id)
        options = await hass.config_entries.options.async_configure(menu["flow_id"], {"next_step_id": "demo"})
        await hass.config_entries.options.async_configure(options["flow_id"], {"demo_state": "PRINTING"})
        await hass.async_block_till_done()
        assert hass.states.get(weight.entity_id).state == "127.95"
        duplicate = await hass.config_entries.flow.async_init("prusa_extras", context={"source": "user"})
        form = await hass.config_entries.flow.async_configure(duplicate["flow_id"], {"next_step_id": "demo"})
        aborted = await hass.config_entries.flow.async_configure(form["flow_id"], {})
        assert aborted["type"] == FlowResultType.ABORT
        assert aborted["reason"] == "already_configured"
        await hass.config_entries.async_unload(demo_entry.entry_id)
