"""Setup forms, actual HA platform loading, options, and client cleanup."""

import shutil
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from homeassistant import loader
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry, device_registry, entity_registry, frame

from custom_components.prusa_extras import async_setup_entry, async_unload_entry
from custom_components.prusa_extras.config_flow import PrusaExtrasConfigFlow, PrusaExtrasOptionsFlow


async def prepare(hass):
    source = Path(__file__).parents[1] / "custom_components" / "prusa_extras"
    target = Path(hass.config.path("custom_components/prusa_extras"))
    shutil.copytree(source, target)
    loader.async_setup(hass)
    frame.async_setup(hass)
    device_registry.async_setup(hass)
    await hass.config_entries.async_initialize()
    await area_registry.async_load(hass, load_empty=True)
    await device_registry.async_load(hass, load_empty=True)
    await entity_registry.async_load(hass, load_empty=True)


async def test_flow_form_and_validation(hass, responses):
    await prepare(hass)
    flow = PrusaExtrasConfigFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    form = await flow.async_step_user()
    assert form["type"] == FlowResultType.MENU
    assert form["menu_options"] == {"printer": "Connect a printer", "demo": "Demo printer (sample data)"}
    form = await flow.async_step_printer()
    assert form["type"] == FlowResultType.FORM
    data = form["data_schema"]({"host": "printer.test", "username": "maker", "password": "secret"})
    invalid = await flow.async_step_user({**data, "host": "http://printer.test/api/v1/job"})
    assert invalid["errors"] == {"host": "invalid_host"}
    with patch(
        "custom_components.prusa_extras.config_flow.validate",
        AsyncMock(return_value=(responses["info"], responses["version"])),
    ):
        result = await flow.async_step_user(data)
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["host"] == "http://printer.test"


async def test_wrong_credentials_show_form(hass):
    from pyprusalink.types import InvalidAuth

    flow = PrusaExtrasConfigFlow()
    flow.hass = hass
    with patch("custom_components.prusa_extras.config_flow.validate", AsyncMock(side_effect=InvalidAuth())):
        result = await flow.async_step_user({"host": "printer.test", "username": "maker", "password": "bad"})
    assert result["errors"] == {"base": "invalid_auth"}


async def test_options_bounds_and_currency(hass, entry):
    flow = PrusaExtrasOptionsFlow()
    flow.hass = hass
    # HA normally attaches the entry through flow_id.
    with patch.object(PrusaExtrasOptionsFlow, "config_entry", property(lambda _: entry)):
        menu = await flow.async_step_init()
        assert menu["type"] == FlowResultType.MENU
        form = await flow.async_step_settings()
        assert form["data_schema"]({})["scan_interval"] == 30
        result = await flow.async_step_init({"scan_interval": 1, "cost_currency": ""})
        assert "scan_interval" in result["errors"]
        result = await flow.async_step_init({"scan_interval": 30, "cost_currency": "$"})
        assert "cost_currency" in result["errors"]
        result = await flow.async_step_init({"scan_interval": 15, "cost_currency": "usd"})
        assert result["data"] == {
            "scan_interval": 15,
            "cost_currency": "USD",
            "adaptive_polling": True,
            "active_interval": 10,
            "idle_interval": 60,
        }


async def test_setup_and_unload_close_owned_client(hass, entry, responses):
    client = AsyncMock()
    api = AsyncMock()
    for name in ("status", "job", "info", "version"):
        getattr(api, "get_" + name).return_value = responses[name]
    with (
        patch("custom_components.prusa_extras.AsyncClient", return_value=client),
        patch("custom_components.prusa_extras.PrusaLink", return_value=api),
        patch.object(hass.config_entries, "async_forward_entry_setups", AsyncMock()),
        patch.object(hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)),
    ):
        await async_setup_entry(hass, entry)
        client.aclose.assert_not_called()
        await async_unload_entry(hass, entry)
        client.aclose.assert_awaited_once()


@pytest.mark.parametrize("stage", ["get_info", "get_status"])
async def test_offline_setup_loads_history_and_unload_closes_client(hass, entry, responses, stage):
    client, api = AsyncMock(), AsyncMock()
    for name in ("status", "job", "info", "version"):
        getattr(api, "get_" + name).return_value = responses[name]
    getattr(api, stage).side_effect = OSError("offline")
    with (
        patch("custom_components.prusa_extras.AsyncClient", return_value=client),
        patch("custom_components.prusa_extras.PrusaLink", return_value=api),
        patch.object(hass.config_entries, "async_forward_entry_setups", AsyncMock()),
        patch.object(hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)),
    ):
        await async_setup_entry(hass, entry)
        assert not entry.runtime_data.last_update_success
        assert entry.runtime_data.data == {"status": {}, "job": None}
        await async_unload_entry(hass, entry)
    client.aclose.assert_awaited_once()


async def test_startup_auth_failure_is_not_treated_as_offline(hass, entry):
    from homeassistant.exceptions import ConfigEntryAuthFailed
    from pyprusalink.types import InvalidAuth

    client, api = AsyncMock(), AsyncMock()
    api.get_status.side_effect = InvalidAuth()
    with (
        patch("custom_components.prusa_extras.AsyncClient", return_value=client),
        patch("custom_components.prusa_extras.PrusaLink", return_value=api),
        pytest.raises(ConfigEntryAuthFailed),
    ):
        await async_setup_entry(hass, entry)
    client.aclose.assert_awaited_once()


async def test_full_ha_flow_loads_states_and_unloads(hass, responses):
    """Load actual HA sensor/binary_sensor platforms via config-entry flow."""
    await prepare(hass)
    paths = {
        "/api/v1/status": "status",
        "/api/v1/job": "job",
        "/api/v1/info": "info",
        "/api/version": "version",
    }
    real_client = httpx.AsyncClient
    clients = []

    def client_factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(
            lambda request: httpx.Response(200, json=responses[paths[request.url.path]])
        )
        client = real_client(*args, **kwargs)
        clients.append(client)
        return client

    with (
        patch("custom_components.prusa_extras.AsyncClient", side_effect=client_factory),
        patch("custom_components.prusa_extras.config_flow.AsyncClient", side_effect=client_factory),
    ):
        result = await hass.config_entries.flow.async_init(
            "prusa_extras",
            context={"source": "user"},
            data={"host": "printer.test", "username": "maker", "password": "secret"},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY, result
        await hass.async_block_till_done()
        entry = result["result"]
        states = [state for state in hass.states.async_all() if "extras" in state.entity_id]
        assert len(states) == 31, [(state.entity_id, state.state) for state in hass.states.async_all()]
        weight = next(state for state in states if state.entity_id.endswith("estimated_filament_weight"))
        assert weight.state == "127.95"
        sd_free = next(
            state
            for state in states
            if "sdcard" in state.entity_id and state.entity_id.endswith("free_space")
        )
        assert sd_free.state == "unknown"
        durations = {
            "remaining_print_time": 43740 / 3600,
            "original_estimated_duration": 49957 / 3600,
            "elapsed_print_time": 6362 / 3600,
        }
        duration_states = {}
        for suffix, expected in durations.items():
            state = next(state for state in states if state.entity_id.endswith(suffix))
            assert state.attributes["unit_of_measurement"] == "h"
            assert float(state.state) == pytest.approx(expected)
            duration_states[suffix] = state
        local_free = next(
            state for state in states if "local" in state.entity_id and state.entity_id.endswith("free_space")
        )
        assert local_free.attributes["unit_of_measurement"] == "GB"
        assert float(local_free.state) == pytest.approx(25.63192832)
        await hass.config_entries.async_unload(entry.entry_id)
        assert all(client.is_closed for client in clients)
        # Simulate registry defaults left by 0.2.0. Reload must update saved units
        # without replacing entity IDs. Preserve one explicit user unit override.
        registry = entity_registry.async_get(hass)
        for state in duration_states.values():
            registry.async_update_entity_options(
                state.entity_id, "sensor.private", {"suggested_unit_of_measurement": "s"}
            )
        registry.async_update_entity_options(
            local_free.entity_id, "sensor.private", {"suggested_unit_of_measurement": "B"}
        )
        elapsed_id = duration_states["elapsed_print_time"].entity_id
        registry.async_update_entity_options(elapsed_id, "sensor", {"unit_of_measurement": "min"})
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        for suffix in ("remaining_print_time", "original_estimated_duration"):
            state = hass.states.get(duration_states[suffix].entity_id)
            assert state.attributes["unit_of_measurement"] == "h"
            assert float(state.state) == pytest.approx(durations[suffix])
        assert hass.states.get(local_free.entity_id).attributes["unit_of_measurement"] == "GB"
        assert float(hass.states.get(local_free.entity_id).state) == pytest.approx(25.63192832)
        assert hass.states.get(elapsed_id).attributes["unit_of_measurement"] == "min"
        assert float(hass.states.get(elapsed_id).state) == pytest.approx(6362 / 60)
        await hass.config_entries.async_unload(entry.entry_id)
