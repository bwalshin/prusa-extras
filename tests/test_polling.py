"""Adaptive timing, bounded backoff and compatibility with fixed polling."""

from unittest.mock import patch

import pytest

from custom_components.prusa_extras.config_flow import PrusaExtrasOptionsFlow
from custom_components.prusa_extras.polling import polling_interval
from tests.test_runtime import coordinator_for


@pytest.mark.parametrize(
    "state,profile,interval",
    [
        ("PRINTING", "active", 10),
        ("PAUSED", "active", 10),
        ("ERROR", "active", 10),
        ("ATTENTION", "active", 10),
        ("IDLE", "idle", 60),
        ("READY", "idle", 60),
        ("FINISHED", "idle", 60),
        ("STOPPED", "idle", 60),
    ],
)
def test_default_profiles(state, profile, interval):
    assert polling_interval({}, {"status": {"printer": {"state": state}}}) == (profile, interval)


def test_custom_profiles_and_fixed_fallback():
    options = {"active_interval": 7, "idle_interval": 120, "scan_interval": 25}
    assert polling_interval(options, {"job": {"state": "PRINTING"}}) == ("active", 7)
    assert polling_interval(options) == ("idle", 120)
    assert polling_interval({**options, "adaptive_polling": False}, failures=9) == ("fixed", 25)
    assert polling_interval({"adaptive_polling": False}) == ("fixed", 30)
    assert [polling_interval({}, failures=i)[1] for i in range(1, 7)] == [60, 120, 240, 300, 300, 300]


async def test_live_coordinator_backoff_and_recovery(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    assert coordinator.update_interval.total_seconds() == 10
    responses["status"]["printer"]["state"] = "IDLE"
    api.get_job.return_value = None
    await coordinator.async_refresh()
    assert coordinator.polling_profile == "idle"
    assert coordinator.update_interval.total_seconds() == 60
    api.get_status.side_effect = OSError("offline")
    for expected in (60, 120, 240, 300):
        await coordinator.async_refresh()
        assert not coordinator.last_update_success
        assert coordinator.polling_profile == "offline"
        assert coordinator.update_interval.total_seconds() == expected
    api.get_status.side_effect = None
    responses["status"]["printer"]["state"] = "PRINTING"
    api.get_job.return_value = responses["job"]
    await coordinator.async_refresh()
    assert coordinator.last_update_success
    assert coordinator.polling_profile == "active"
    assert coordinator.update_interval.total_seconds() == 10


async def test_options_bounds_and_preservation(hass, entry):
    flow = PrusaExtrasOptionsFlow()
    flow.hass = hass
    with patch.object(PrusaExtrasOptionsFlow, "config_entry", property(lambda _: entry)):
        result = await flow.async_step_settings({"active_interval": 3})
        assert "active_interval" in result["errors"]
        result = await flow.async_step_settings({"active_interval": 60, "idle_interval": 15})
        assert "idle_interval" in result["errors"]
        result = await flow.async_step_settings(
            {"active_interval": 5, "idle_interval": 90, "adaptive_polling": False, "scan_interval": 20}
        )
        assert result["data"]["adaptive_polling"] is False
        assert result["data"]["scan_interval"] == 20
