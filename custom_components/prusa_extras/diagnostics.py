"""Redacted diagnostic snapshot; never includes config-entry credentials."""

from .data import redact


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    return redact(
        {
            "data": coordinator.data,
            "info": coordinator.info,
            "version": coordinator.version,
            "last_update_success": coordinator.last_update_success,
            "tracking": coordinator.tracker.dump(),
            "selected_file": coordinator.selected_file,
            "polling": {
                "profile": coordinator.polling_profile,
                "interval_seconds": coordinator.update_interval.total_seconds(),
            },
        }
    )
