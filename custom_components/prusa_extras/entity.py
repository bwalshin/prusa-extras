"""Common entity behavior."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .data import mapping


class PrusaExtrasEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key, name):
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{key}"
        self._attr_name = name

    @property
    def device_info(self):
        coordinator = self.coordinator
        entry = coordinator.config_entry
        info, version = coordinator.info, coordinator.version
        return DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=entry.title,
            manufacturer="Prusa",
            model=version.get("original", "PrusaLink"),
            sw_version=version.get("firmware"),
            serial_number=info.get("serial"),
            configuration_url=entry.data.get("host"),
            suggested_area=info.get("location") or None,
        )

    @property
    def job(self):
        return mapping(self.coordinator.data).get("job")

    @property
    def status(self):
        return mapping(mapping(self.coordinator.data).get("status"))
