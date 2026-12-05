"""Tests use real HA 2026.12.0 classes and mocked printer transport."""

import json
from pathlib import Path
from types import MappingProxyType
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant


@pytest.fixture
def responses():
    root = Path(__file__).parent / "fixtures"
    return {
        name: json.loads((root / f"{name}.json").read_text()) for name in ("status", "job", "info", "version")
    }


@pytest.fixture
def entry():
    return ConfigEntry(
        domain="prusa_extras",
        state=ConfigEntryState.SETUP_IN_PROGRESS,
        version=1,
        minor_version=1,
        data={"host": "http://printer.test", "username": "maker", "password": "test-password"},
        options={},
        source="user",
        title="MK3S Extras",
        unique_id="EXAMPLE-TEST-SERIAL",
        discovery_keys=MappingProxyType({}),
        subentries_data=[],
    )


@pytest_asyncio.fixture
async def hass(tmp_path):
    instance = HomeAssistant(str(tmp_path))
    instance.config_entries = ConfigEntries(instance, {})
    yield instance
    await instance.async_stop(force=True)


@pytest.fixture
def api(responses):
    result = AsyncMock()
    for name in ("status", "job", "info", "version"):
        getattr(result, f"get_{name}").return_value = responses[name]
    return result
