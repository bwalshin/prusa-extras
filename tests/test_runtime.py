"""Real HA coordinator/entities with mocked API; transport tested separately."""

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from pyprusalink.types import InvalidAuth

from custom_components.prusa_extras.binary_sensor import (
    PrusaFlag,
    PrusaReadOnlySensor,
)
from custom_components.prusa_extras.binary_sensor import (
    async_setup_entry as setup_binary,
)
from custom_components.prusa_extras.coordinator import PrusaExtrasCoordinator
from custom_components.prusa_extras.sensor import (
    DESCRIPTIONS,
    PrusaJobSensor,
    PrusaMessageSensor,
    PrusaStorageSensor,
)
from custom_components.prusa_extras.sensor import (
    async_setup_entry as setup_sensors,
)


async def coordinator_for(hass, entry, api, responses):
    coordinator = PrusaExtrasCoordinator(hass, entry, api, responses["info"], responses["version"])
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    entry.runtime_data = coordinator
    return coordinator


async def test_one_request_per_endpoint_for_all_entities(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    sensors, binary = [], []
    await setup_sensors(hass, entry, sensors.extend)
    await setup_binary(hass, entry, binary.extend)
    assert len(sensors) == 24
    assert len(binary) == 6
    assert len({entity.unique_id for entity in sensors + binary}) == 30
    api.get_status.assert_awaited_once()
    api.get_job.assert_awaited_once()
    assert coordinator.update_interval.total_seconds() == 10
    assert next(x for x in sensors if x.name == "Estimated filament weight").native_value == 127.95
    assert all(x.device_info.manufacturer == "Prusa" for x in sensors + binary)
    assert PrusaReadOnlySensor(coordinator, "/sdcard").is_on is True
    assert PrusaStorageSensor(coordinator, "/sdcard").available
    assert PrusaStorageSensor(coordinator, "/sdcard").native_value is None
    assert PrusaFlag(coordinator, "printer_problem", "Printer problem").is_on is False


async def test_job_removed_health_survives_and_returns(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    filament = PrusaJobSensor(coordinator, DESCRIPTIONS[0])
    message = PrusaMessageSensor(coordinator, "status_printer")
    assert filament.available
    api.get_job.return_value = None
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    assert filament.available
    assert filament.native_value is None
    assert filament.extra_state_attributes == {}
    assert message.available and message.native_value == "OK"
    api.get_job.return_value = responses["job"]
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    assert filament.available and filament.native_value == "PLA"


async def test_disconnect_and_recovery(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    entity = PrusaJobSensor(coordinator, DESCRIPTIONS[0])
    coordinator.async_set_update_error(UpdateFailed("offline"))
    assert not entity.available
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    assert entity.available


@pytest.mark.parametrize(
    "error,expected",
    [
        (InvalidAuth(), ConfigEntryAuthFailed),
        (TimeoutError(), UpdateFailed),
        (OSError(), UpdateFailed),
        (ValueError(), UpdateFailed),
    ],
)
async def test_refresh_errors(hass, entry, api, responses, error, expected):
    coordinator = await coordinator_for(hass, entry, api, responses)
    api.get_status.side_effect = error
    with pytest.raises(expected):
        await coordinator._async_update_data()


async def test_storage_appears_after_setup(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    entities = []
    await setup_sensors(hass, entry, entities.extend)
    responses["status"]["storage"].append({"path": "/new", "free_space": 0, "read_only": False})
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    new = [x for x in entities if isinstance(x, PrusaStorageSensor) and x.path == "/new"]
    assert len(new) == 1 and new[0].native_value == 0 and new[0].available
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    assert len([x for x in entities if isinstance(x, PrusaStorageSensor) and x.path == "/new"]) == 1
    responses["status"]["storage"] = []
    coordinator.async_set_updated_data(await coordinator._async_update_data())
    assert new[0].available
    assert new[0].native_value is None


async def test_no_assumed_currency(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    entity = PrusaJobSensor(coordinator, next(x for x in DESCRIPTIONS if x.key == "filament_cost"))
    assert entity.native_value == 3.2
    assert entity.native_unit_of_measurement is None
    assert entity.device_class is None


async def test_raw_http_roundtrip_and_digest_auth(responses):
    """Exercise the actual pyprusalink client, including a Digest challenge."""
    import httpx
    from pyprusalink import PrusaLink

    seen = []

    def respond(request):
        seen.append(request)
        if "authorization" not in request.headers:
            return httpx.Response(
                401,
                headers={
                    "www-authenticate": 'Digest realm="PrusaLink", nonce="testnonce", algorithm=MD5, qop="auth"'
                },
            )
        paths = {
            "/api/v1/status": "status",
            "/api/v1/job": "job",
            "/api/v1/info": "info",
            "/api/version": "version",
        }
        assert request.method == "GET"
        return httpx.Response(200, json=responses[paths[request.url.path]])

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        api = PrusaLink(client, "http://printer.test", "maker", "test-password")
        assert (await api.get_status())["storage"][1]["read_only"] is True
        assert (await api.get_job())["file"]["meta"]["filament used [g]"] == 127.95
        assert (await api.get_info())["nozzle_diameter"] == 0.4
        assert (await api.get_version())["server"] == "0.8.1"
        assert any(x.headers.get("authorization", "").startswith("Digest ") for x in seen)


async def test_http_204_real_client():
    import httpx
    from pyprusalink import PrusaLink

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(204))
    ) as client:
        assert await PrusaLink(client, "http://printer.test", "maker", "password").get_job() is None


async def test_missing_health_is_unknown(hass, entry, api, responses):
    coordinator = await coordinator_for(hass, entry, api, responses)
    coordinator.data["status"]["printer"].pop("status_printer")
    assert PrusaFlag(coordinator, "printer_problem", "Printer problem").is_on is None
    assert PrusaFlag(coordinator, "printer_problem", "Printer problem").available
