"""Supplementary PrusaLink sensors for Home Assistant."""

from functools import partial
from time import monotonic

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.exceptions import ConfigEntryNotReady
from httpx import AsyncClient
from pyprusalink import PrusaLink

from .const import CONF_DEMO, CONF_DEMO_STATE
from .coordinator import PrusaExtrasCoordinator
from .demo import PrusaDemoCoordinator, load_demo_data

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.EVENT]


async def async_setup_entry(hass, entry):
    if entry.data.get(CONF_DEMO):
        sample = await hass.async_add_executor_job(load_demo_data)
        coordinator = PrusaDemoCoordinator(hass, entry, sample)
        try:
            await coordinator.async_config_entry_first_refresh()
        except ConfigEntryNotReady:
            coordinator.data = {"status": {}, "job": None}
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        entry.async_on_unload(entry.add_update_listener(async_reload_entry))
        return
    # pyprusalink 3.0.0 uses httpx auth; HA 2026.12's shared helper uses httpx2.
    # Own this client explicitly to avoid crossing those incompatible auth APIs.
    client = await hass.async_add_executor_job(
        partial(AsyncClient, timeout=10, trust_env=False, headers={"Accept": "application/json"})
    )
    api = PrusaLink(client, entry.data[CONF_HOST], entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    coordinator = PrusaExtrasCoordinator(hass, entry, api, {}, {})
    coordinator.http_client = client
    try:
        try:
            await coordinator.async_config_entry_first_refresh()
        except ConfigEntryNotReady:
            # Register connectivity/history even when booting with printer off.
            # Future scheduled refreshes will recover the current-data entities.
            coordinator.data = {"status": {}, "job": None}
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        await client.aclose()
        raise
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))


async def async_reload_entry(hass, entry):
    if entry.data.get(CONF_DEMO):
        # Scenario changes must exercise transitions, not create a new baseline.
        state = entry.options.get(CONF_DEMO_STATE, "PRINTING")
        if entry.runtime_data.current_demo_state != state:
            entry.runtime_data.started = monotonic()
            entry.runtime_data.current_demo_state = state
        await entry.runtime_data.async_refresh()
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    await entry.runtime_data.async_save_history()
    if not entry.data.get(CONF_DEMO):
        await entry.runtime_data.http_client.aclose()


async def async_remove_entry(hass, entry):
    from homeassistant.helpers.storage import Store

    from .const import DOMAIN

    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.history").async_remove()
