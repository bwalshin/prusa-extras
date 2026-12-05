"""Validate bundled brand assets through Home Assistant's local resolver."""

from pathlib import Path

from homeassistant import loader
from homeassistant.components.brands import _read_brand_file
from PIL import Image

from tests.test_setup import prepare


async def test_local_brand_assets(hass):
    await prepare(hass)
    integration = await loader.async_get_integration(hass, "prusa_extras")
    assert integration.has_branding
    brand = Path(integration.file_path) / "brand"
    for name, size in (
        ("icon.png", 256),
        ("icon@2x.png", 512),
        ("dark_icon.png", 256),
        ("dark_icon@2x.png", 512),
    ):
        with Image.open(brand / name) as image:
            assert image.format == "PNG"
            assert image.size == (size, size)
        assert _read_brand_file(brand, name) == (brand / name).read_bytes()
    # HA falls back to the square icon when no separate logo is bundled.
    assert _read_brand_file(brand, "logo.png") == (brand / "icon.png").read_bytes()
