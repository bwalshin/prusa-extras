"""Additional job, slicing, storage and diagnostic sensors."""

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers import entity_registry as er

from .const import CONF_CURRENCY
from .data import extract, job_attributes, mapping, number, storage_token, storages
from .entity import PrusaExtrasEntity


@dataclass(frozen=True)
class Description:
    key: str
    name: str
    unit: str | None = None
    device_class: str | None = None
    icon: str = "mdi:printer-3d-nozzle"


DESCRIPTIONS = (
    Description("filament_type", "Filament type", icon="mdi:palette-swatch"),
    Description("filament_weight", "Estimated filament weight", "g", SensorDeviceClass.WEIGHT),
    Description("filament_length", "Estimated filament length", "m", SensorDeviceClass.DISTANCE),
    Description("filament_volume", "Estimated filament volume", "cm³"),
    Description("filament_cost", "Estimated filament cost", icon="mdi:cash"),
    Description("estimated_duration", "Original estimated duration", "s", SensorDeviceClass.DURATION),
    Description("time_printing", "Elapsed print time", "s", SensorDeviceClass.DURATION),
    Description("time_remaining", "Remaining print time", "s", SensorDeviceClass.DURATION),
    Description("layer_height", "Layer height", "mm", SensorDeviceClass.DISTANCE),
    Description("infill", "Infill", "%", icon="mdi:grid"),
    Description("brim_width", "Brim width", "mm", SensorDeviceClass.DISTANCE),
    Description("max_print_height", "Maximum print height", "mm", SensorDeviceClass.DISTANCE),
)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [PrusaJobSensor(coordinator, description) for description in DESCRIPTIONS]
        + [PrusaMessageSensor(coordinator, source) for source in ("status_printer", "status_connect")]
        + [PrusaVersionsSensor(coordinator)]
        + [PrusaLastUpdateSensor(coordinator)]
        + [PrusaJobDetailsSensor(coordinator), PrusaFileMetadataSensor(coordinator)]
        + [
            PrusaLastPrintSensor(coordinator, key, name, unit)
            for key, name, unit in (
                ("filename", "Last print summary", None),
                ("outcome", "Last print outcome", None),
                ("time_printing", "Last print duration", "s"),
                ("filament_weight", "Last print estimated filament weight", "g"),
            )
        ]
    )
    known = set()

    def discover_storage():
        new = set(storages(mapping(coordinator.data).get("status"))) - known
        if new:
            known.update(new)
            async_add_entities([PrusaStorageSensor(coordinator, path) for path in sorted(new)])

    discover_storage()
    entry.async_on_unload(coordinator.async_add_listener(discover_storage))


class PrusaUnitSensor(PrusaExtrasEntity, SensorEntity):
    """Apply improved display defaults to existing entities, respecting overrides."""

    async def async_prepare_to_add_to_hass(self):
        suggested = self.suggested_unit_of_measurement
        if suggested is not None:
            registry = er.async_get(self.hass)
            entity_id = registry.async_get_entity_id(
                self.platform.domain, self.platform.platform_name, self.unique_id
            )
            # HA stores an explicitly selected unit in sensor options and its
            # automatic default in sensor.private. Only change the latter.
            if (
                entity_id
                and (registered := registry.async_get(entity_id))
                and "unit_of_measurement" not in registered.options.get("sensor", {})
            ):
                private = dict(registered.options.get("sensor.private", {}))
                if private.get("suggested_unit_of_measurement") != suggested:
                    private["suggested_unit_of_measurement"] = suggested
                    registry.async_update_entity_options(entity_id, "sensor.private", private)
        await super().async_prepare_to_add_to_hass()


class PrusaJobSensor(PrusaUnitSensor):
    def __init__(self, coordinator, description):
        super().__init__(coordinator, description.key, description.name)
        self.description = description
        self._attr_native_unit_of_measurement = description.unit
        self._attr_device_class = description.device_class
        self._attr_icon = description.icon
        if description.device_class == SensorDeviceClass.DURATION:
            self._attr_suggested_unit_of_measurement = "h"
            self._attr_suggested_display_precision = 2
        if description.key == "filament_cost":
            currency = coordinator.config_entry.options.get(CONF_CURRENCY)
            if currency:
                self._attr_native_unit_of_measurement = currency
                self._attr_device_class = SensorDeviceClass.MONETARY

    @property
    def native_value(self):
        return extract(self.job).get(self.description.key)

    @property
    def extra_state_attributes(self):
        if self.description.key == "filament_type":
            return job_attributes(self.job) if self.job else {}
        if self.description.key == "filament_cost":
            return {
                "currency_source": "User configured"
                if self.native_unit_of_measurement
                else "Unspecified by Prusa"
            }
        return None


class PrusaMessageSensor(PrusaExtrasEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:message-alert-outline"

    def __init__(self, coordinator, source):
        super().__init__(
            coordinator,
            source + "_message",
            "Printer message" if source == "status_printer" else "Prusa Connect message",
        )
        self.source = source

    @property
    def native_value(self):
        message = mapping(mapping(self.status.get("printer")).get(self.source)).get("message")
        return message[:255] if isinstance(message, str) else None

    @property
    def extra_state_attributes(self):
        value = mapping(mapping(self.status.get("printer")).get(self.source))
        return {"ok": value.get("ok"), "full_message": value.get("message")}


class PrusaStorageSensor(PrusaUnitSensor):
    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = "B"
    _attr_suggested_unit_of_measurement = "GB"
    _attr_suggested_display_precision = 2
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:harddisk"

    def __init__(self, coordinator, path):
        super().__init__(coordinator, "storage_" + storage_token(path), f"Storage {path} free space")
        self.path = path

    @property
    def item(self):
        return storages(self.status).get(self.path, {})

    @property
    def native_value(self):
        return number(self.item.get("free_space"))

    @property
    def extra_state_attributes(self):
        return dict(self.item)


class PrusaVersionsSensor(PrusaExtrasEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:information-outline"

    def __init__(self, coordinator):
        super().__init__(coordinator, "prusalink_version", "PrusaLink version")

    @property
    def native_value(self):
        return self.coordinator.version.get("server")

    @property
    def extra_state_attributes(self):
        return {"version": self.coordinator.version, "printer_configuration": self.coordinator.info}


class PrusaLastUpdateSensor(PrusaExtrasEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator):
        super().__init__(coordinator, "last_successful_update", "Last successful update")

    @property
    def available(self):
        return True

    @property
    def native_value(self):
        return self.coordinator.last_successful_update


class PrusaLastPrintSensor(PrusaUnitSensor):
    _attr_icon = "mdi:printer-3d-nozzle"

    def __init__(self, coordinator, key, name, unit):
        super().__init__(coordinator, f"last_print_{key}", name)
        self.key = key
        self._attr_native_unit_of_measurement = unit
        if key == "time_printing":
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_suggested_unit_of_measurement = "h"
            self._attr_suggested_display_precision = 2
        elif key == "filament_weight":
            self._attr_device_class = SensorDeviceClass.WEIGHT

    @property
    def available(self):
        return True

    @property
    def native_value(self):
        value = mapping(self.coordinator.tracker.last_print).get(self.key)
        return value[:255] if isinstance(value, str) else value

    @property
    def extra_state_attributes(self):
        if self.key == "filename":
            return dict(self.coordinator.tracker.last_print or {})
        return None


class PrusaJobDetailsSensor(PrusaExtrasEntity, SensorEntity):
    _attr_icon = "mdi:file-document-outline"

    def __init__(self, coordinator):
        super().__init__(coordinator, "job_details", "Job details")

    @property
    def native_value(self):
        state = mapping(self.job).get("state") or mapping(self.status.get("printer")).get("state")
        return state.lower() if isinstance(state, str) else None

    @property
    def extra_state_attributes(self):
        return {
            **job_attributes(self.job),
            "progress_percent": mapping(self.job).get("progress"),
            "printer_state": mapping(self.status.get("printer")).get("state"),
            "polling_profile": self.coordinator.polling_profile,
            "polling_interval_seconds": self.coordinator.update_interval.total_seconds(),
        }


class PrusaFileMetadataSensor(PrusaExtrasEntity, SensorEntity):
    _attr_icon = "mdi:file-search-outline"

    def __init__(self, coordinator):
        super().__init__(coordinator, "file_metadata", "File metadata")

    @property
    def available(self):
        return True

    @property
    def native_value(self):
        detail = mapping(mapping(self.coordinator.selected_file).get("file"))
        value = detail.get("display_name") or detail.get("name")
        return value[:255] if isinstance(value, str) else None

    @property
    def extra_state_attributes(self):
        record = mapping(self.coordinator.selected_file)
        return (
            {
                **record,
                **extract({"file": record.get("file")}),
                "scope": "Selected file metadata; independent of active print",
            }
            if record
            else {}
        )
