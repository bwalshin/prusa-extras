"""Observed print lifecycle events for Home Assistant automations."""

from typing import ClassVar

from homeassistant.components.event import EventEntity
from homeassistant.core import callback

from .const import PRINT_EVENT_TYPES
from .entity import PrusaExtrasEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PrusaLifecycleEvent(entry.runtime_data)])


class PrusaLifecycleEvent(PrusaExtrasEntity, EventEntity):
    _attr_event_types: ClassVar[list[str]] = list(PRINT_EVENT_TYPES)
    _attr_icon = "mdi:printer-3d"

    def __init__(self, coordinator):
        super().__init__(coordinator, "print_lifecycle", "Print lifecycle")

    @property
    def available(self):
        # This is a historical event, not current printer telemetry.
        return True

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.async_add_event_listener(self._handle_event))

    @callback
    def _handle_event(self, payload):
        self._trigger_event(payload["event_type"], dict(payload))
        self.async_write_ha_state()
