"""Supplementary job flags, printer health and storage state."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory

from .data import extract, mapping, storage_token, storages
from .entity import PrusaExtrasEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [PrusaConnectionSensor(coordinator)]
        + [
            PrusaFlag(coordinator, key, name)
            for key, name in (
                ("ironing", "Ironing"),
                ("inaccurate_estimates", "Inaccurate time estimates"),
                ("printer_problem", "Printer problem"),
            )
        ]
    )
    known = set()

    def discover_storage():
        new = set(storages(mapping(coordinator.data).get("status"))) - known
        if new:
            known.update(new)
            async_add_entities([PrusaReadOnlySensor(coordinator, path) for path in sorted(new)])

    discover_storage()
    entry.async_on_unload(coordinator.async_add_listener(discover_storage))


class PrusaConnectionSensor(PrusaExtrasEntity, BinarySensorEntity):
    """Unlike current-data entities, this stays available when polling fails."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator):
        super().__init__(coordinator, "printer_connection", "Printer connection")

    @property
    def available(self):
        return True

    @property
    def is_on(self):
        return self.coordinator.last_update_success

    @property
    def extra_state_attributes(self):
        timestamp = self.coordinator.last_successful_update
        return {
            "last_successful_update": timestamp.isoformat() if timestamp else None,
            "connection_scope": "Local PrusaLink API; not Prusa Connect cloud",
            "polling_profile": self.coordinator.polling_profile,
            "polling_interval_seconds": self.coordinator.update_interval.total_seconds(),
        }


class PrusaFlag(PrusaExtrasEntity, BinarySensorEntity):
    def __init__(self, coordinator, key, name):
        super().__init__(coordinator, key, name)
        self.key = key
        if key in ("printer_problem", "inaccurate_estimates"):
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        else:
            self._attr_icon = "mdi:iron"

    @property
    def is_on(self):
        if self.key == "printer_problem":
            ok = mapping(mapping(self.status.get("printer")).get("status_printer")).get("ok")
            return not ok if isinstance(ok, bool) else None
        return extract(self.job).get(self.key)


class PrusaReadOnlySensor(PrusaExtrasEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:lock-outline"

    def __init__(self, coordinator, path):
        super().__init__(coordinator, "storage_read_only_" + storage_token(path), f"Storage {path} read only")
        self.path = path

    @property
    def item(self):
        return storages(self.status).get(self.path, {})

    @property
    def is_on(self):
        value = self.item.get("read_only")
        return value if isinstance(value, bool) else None

    @property
    def extra_state_attributes(self):
        return dict(self.item)
