"""Validate the optional blueprint with HA's own automation blueprint schema."""

from pathlib import Path

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.util import yaml


def test_automation_blueprint_is_valid():
    path = Path(__file__).parents[1] / "blueprints/automation/prusa_extras/print_lifecycle.yaml"
    blueprint = Blueprint(
        yaml.load_yaml(str(path)), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA
    )
    assert blueprint.domain == "automation"
    assert set(blueprint.inputs) == {"printer", "print_event", "actions"}
