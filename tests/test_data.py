"""Behavior against the supplied MK3S response and edge cases."""

from copy import deepcopy

import pytest

from custom_components.prusa_extras.data import (
    extract,
    job_attributes,
    normalize_host,
    normalize_job,
    number,
    redact,
    storage_token,
    storages,
)


def test_supplied_job(responses):
    values = extract(responses["job"])
    assert values == {
        "filament_type": "PLA",
        "filament_weight": 127.95,
        "filament_length": 40.60819,
        "filament_volume": 97.67,
        "filament_cost": 3.2,
        "estimated_duration": 49957,
        "time_printing": 6362,
        "time_remaining": 43740,
        "layer_height": 0.15,
        "infill": 20,
        "brim_width": 5,
        "max_print_height": 20,
        "ironing": False,
        "inaccurate_estimates": False,
    }


def test_metadata_is_preserved_and_not_mutated(responses):
    attributes = job_attributes(responses["job"])
    assert attributes["job_id"] == 596
    assert attributes["slicer_metadata"]["filament used [g] per tool"] == [127.95]
    attributes["slicer_metadata"]["filament used [g] per tool"][0] = 0
    assert responses["job"]["file"]["meta"]["filament used [g] per tool"] == [127.95]


def test_missing_metadata_is_not_zero():
    assert all(value is None for value in extract(None).values())
    assert extract({"file": {"meta": {"filament cost": 0, "ironing": 0}}})["filament_cost"] == 0


@pytest.mark.parametrize("value", [None, True, "not a number", float("nan"), float("inf"), []])
def test_invalid_numbers(value):
    assert number(value) is None


@pytest.mark.parametrize("state", ["PRINTING", "PAUSED", "FINISHED", "STOPPED", "ERROR", "ATTENTION"])
def test_job_states_keep_returned_metadata(state, responses):
    job = deepcopy(responses["job"])
    status = deepcopy(responses["status"])
    job["state"] = status["printer"]["state"] = state
    assert normalize_job(job, status)["id"] == 596


@pytest.mark.parametrize("state", ["IDLE", "READY"])
def test_idle_drops_stale_metadata(state, responses):
    responses["status"]["printer"]["state"] = state
    assert normalize_job(responses["job"], responses["status"]) is None


def test_new_job_race_drops_old_file(responses):
    responses["status"]["job"]["id"] = 597
    assert normalize_job(responses["job"], responses["status"]) is None


def test_http_204_and_missing_job(responses):
    assert normalize_job(None, responses["status"]) is None


def test_read_only_sd_does_not_invent_free_space(responses):
    items = storages(responses["status"])
    assert items["/local"]["free_space"] == 25631928320
    assert "free_space" not in items["/sdcard"]
    assert items["/sdcard"]["read_only"] is True
    assert storages({"storage": {"path": "/usb", "free_space": 0}})["/usb"]["free_space"] == 0
    assert storages({"storage": None}) == {}
    assert storage_token("/a-b") != storage_token("/a_b")


def test_human_duration_fallback(responses):
    del responses["job"]["file"]["meta"]["estimated_print_time"]
    assert extract(responses["job"])["estimated_duration"] == 49957
    responses["job"]["file"]["meta"]["estimated printing time (normal mode)"] = "unknown"
    assert extract(responses["job"])["estimated_duration"] is None


@pytest.mark.parametrize(
    "value",
    [
        "http://user:password@printer",
        "ftp://printer",
        "http://printer/api/v1/job",
        "http://printer?token=secret",
        "http://printer:99999",
    ],
)
def test_invalid_hosts(value):
    with pytest.raises(ValueError):
        normalize_host(value)


def test_host_normalization():
    assert normalize_host(" PrusaLink:8080/ ") == "http://prusalink:8080"
    assert normalize_host("https://[::1]:443") == "https://[::1]:443"


def test_diagnostics_redact_private_fields(responses):
    snapshot = redact(responses)
    assert snapshot["info"]["serial"] == "**REDACTED**"
    assert snapshot["job"]["file"] == "**REDACTED**"
    assert snapshot["status"]["printer"]["status_connect"]["message"] == "**REDACTED**"
    assert snapshot["version"]["firmware"] == "3.14.1-8237"
