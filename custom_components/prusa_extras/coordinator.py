"""Shared polling for all supplementary entities."""

import asyncio
import logging
from datetime import timedelta
from time import monotonic

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from pyprusalink import PrusaLink
from pyprusalink.types import InvalidAuth, PrusaLinkError

from .const import CONF_DEMO, DOMAIN, PRINT_EVENT
from .data import mapping, normalize_job
from .lifecycle import PrintTracker
from .polling import polling_interval

_LOGGER = logging.getLogger(__name__)


class PrusaExtrasCoordinator(DataUpdateCoordinator):
    """One status and one job GET per refresh; static data loaded at setup."""

    def __init__(self, hass, entry, api: PrusaLink, info, version):
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=polling_interval(entry.options)[1]),
        )
        self.api = api
        self.info = info
        self.version = version
        self.static_loaded = bool(info and version)
        self.tracker = PrintTracker()
        self.last_successful_update = None
        self._event_listeners = set()
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.history")
        self._store_ready = False
        self._last_checkpoint = 0.0
        self.selected_file = None
        self.polling_profile = polling_interval(entry.options)[0]
        self._failure_count = 0

    def _set_polling(self, snapshot=None, failed=False):
        self._failure_count = self._failure_count + 1 if failed else 0
        self.polling_profile, seconds = polling_interval(
            self.config_entry.options, snapshot, self._failure_count
        )
        self.update_interval = timedelta(seconds=seconds)

    async def _async_setup(self):
        saved = mapping(await self.store.async_load())
        self.tracker = PrintTracker(saved.get("tracker"))
        self.selected_file = saved.get("selected_file")
        timestamp = saved.get("last_successful_update")
        self.last_successful_update = (
            dt_util.parse_datetime(timestamp) if isinstance(timestamp, str) else None
        )
        if not self.static_loaded:
            self.info = mapping(saved.get("info"))
            self.version = mapping(saved.get("version"))
        self._store_ready = True

    def _stored_data(self):
        return {
            "tracker": self.tracker.dump(),
            "info": self.info,
            "version": self.version,
            "selected_file": self.selected_file,
            "last_successful_update": self.last_successful_update.isoformat()
            if self.last_successful_update
            else None,
        }

    def async_select_file(self, record):
        """Publish a selected snapshot without altering connectivity or last-poll time."""
        from copy import deepcopy

        self.selected_file = deepcopy(record)
        if self._store_ready:
            self.store.async_delay_save(self._stored_data, 1)
        self.async_update_listeners()

    async def async_save_history(self):
        if self._store_ready:
            await self.store.async_save(self._stored_data())

    def async_add_event_listener(self, listener):
        self._event_listeners.add(listener)
        return lambda: self._event_listeners.discard(listener)

    def _publish_event(self, event):
        entry = self.config_entry
        try:
            device = dr.async_get(self.hass).async_get_device(
                identifiers={(DOMAIN, entry.unique_id or entry.entry_id)}
            )
        except RuntimeError:
            device = None
        payload = {
            **event,
            "config_entry_id": entry.entry_id,
            "printer_id": entry.unique_id or entry.entry_id,
            "device_id": device.id if device else None,
            "demo": bool(entry.data.get(CONF_DEMO)),
        }
        self.hass.bus.async_fire(PRINT_EVENT, payload)
        for listener in tuple(self._event_listeners):
            listener(payload)

    def async_set_update_error(self, err):
        self.tracker.connection_lost()
        self._set_polling(failed=True)
        super().async_set_update_error(err)

    async def _fetch_snapshot(self):
        status = await self.api.get_status()
        job = await self.api.get_job()
        if not self.static_loaded:
            self.info = mapping(await self.api.get_info())
            self.version = mapping(await self.api.get_version())
            self.static_loaded = True
        if not isinstance(status, dict) or not isinstance(status.get("printer"), dict):
            raise UpdateFailed("PrusaLink status is missing printer information")
        if job is not None and not isinstance(job, dict):
            raise UpdateFailed("PrusaLink job response is not an object")
        return {"status": mapping(status), "job": normalize_job(job, status)}

    async def _async_update_data(self):
        try:
            async with asyncio.timeout(15):
                # Sequential requests reduce concurrent load on the printer.
                snapshot = await self._fetch_snapshot()
        except InvalidAuth as err:
            self.tracker.connection_lost()
            self._set_polling(failed=True)
            raise ConfigEntryAuthFailed("Check the PrusaLink username and password") from err
        except (PrusaLinkError, TimeoutError, OSError) as err:
            self.tracker.connection_lost()
            self._set_polling(failed=True)
            raise UpdateFailed("Unable to refresh PrusaLink data") from err
        except Exception as err:
            self.tracker.connection_lost()
            self._set_polling(failed=True)
            # Includes transport errors from the HTTP client used by pyprusalink.
            raise UpdateFailed("PrusaLink returned an unexpected response") from err
        self._set_polling(snapshot)
        now = dt_util.utcnow()
        previous_active = self.tracker.active is not None
        previous_summary = self.tracker.last_print
        events = self.tracker.observe(snapshot, now.isoformat())
        self.last_successful_update = now
        important_change = (
            events
            or previous_active != (self.tracker.active is not None)
            or previous_summary != self.tracker.last_print
        )
        if self._store_ready and (important_change or monotonic() - self._last_checkpoint >= 300):
            # Checkpoint active jobs periodically, and save transitions promptly.
            self.store.async_delay_save(self._stored_data, 1)
            self._last_checkpoint = monotonic()
        for event in events:
            self._publish_event(event)
        return snapshot
