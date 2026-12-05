"""Transitions, missed outcomes, duplicate suppression and persisted tracking."""

from copy import deepcopy

import pytest

from custom_components.prusa_extras.demo import demo_snapshot, load_demo_data
from custom_components.prusa_extras.lifecycle import PrintTracker

NOW = "2026-12-05T08:00:00+00:00"


def snapshot(state="PRINTING", job_id=596):
    data = demo_snapshot(load_demo_data(), state)
    if data["job"]:
        data["job"]["id"] = data["status"]["job"]["id"] = job_id
    return data


def types(events):
    return [event["event_type"] for event in events]


def test_first_observation_never_emits_start_or_finish():
    for state in ("PRINTING", "PAUSED", "FINISHED", "ERROR", "IDLE"):
        assert PrintTracker().observe(snapshot(state), NOW) == []


def test_complete_lifecycle_and_duplicate_suppression():
    tracker = PrintTracker()
    assert tracker.observe(snapshot("IDLE"), NOW) == []
    assert types(tracker.observe(snapshot(), NOW)) == ["started"]
    assert tracker.observe(snapshot(), NOW) == []
    assert types(tracker.observe(snapshot("PAUSED"), NOW)) == ["paused"]
    assert types(tracker.observe(snapshot(), NOW)) == ["resumed"]
    assert types(tracker.observe(snapshot("FINISHED"), NOW)) == ["finished"]
    summary = deepcopy(tracker.last_print)
    assert summary["outcome"] == "finished"
    assert summary["filament_type"] == "PLA"
    assert summary["filament_weight"] == 127.95
    assert summary["time_printing"] == 49957
    assert summary["end_observed_at"] == NOW
    assert tracker.observe(snapshot("FINISHED"), NOW) == []
    assert tracker.observe(snapshot("IDLE"), NOW) == []
    assert tracker.last_print == summary


@pytest.mark.parametrize("state,outcome", [("STOPPED", "stopped"), ("FINISHED", "finished")])
def test_reported_terminal_outcome(state, outcome):
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    assert types(tracker.observe(snapshot(state), NOW)) == [outcome]
    assert tracker.last_print["outcome"] == outcome


def test_error_can_recover_without_premature_final_summary():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    assert types(tracker.observe(snapshot("ERROR"), NOW)) == ["error"]
    assert tracker.last_print is None
    assert tracker.observe(snapshot("ERROR"), NOW) == []
    assert tracker.observe(snapshot(), NOW) == []
    assert types(tracker.observe(snapshot("FINISHED"), NOW)) == ["finished"]
    assert tracker.last_print["outcome"] == "finished"


def test_error_then_disappearance_retains_error_outcome():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    tracker.observe(snapshot("ERROR"), NOW)
    assert tracker.observe(snapshot("IDLE"), NOW) == []
    assert tracker.last_print["outcome"] == "error"


def test_disappearing_job_does_not_invent_completion():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    assert tracker.observe(snapshot("IDLE"), NOW) == []
    assert tracker.last_print["outcome"] == "unknown"
    assert tracker.last_print["end_reason"] == "job_no_longer_reported"


def test_replacement_summarizes_old_run_and_starts_new_run():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    assert types(tracker.observe(snapshot(job_id=597), NOW)) == ["started"]
    assert tracker.last_print["job_id"] == 596
    assert tracker.last_print["outcome"] == "unknown"
    assert tracker.active["summary"]["job_id"] == 597


def test_offline_is_not_an_end_event_and_reconnect_is_a_baseline():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    tracker.connection_lost()
    assert tracker.active is not None and tracker.last_print is None
    assert tracker.observe(snapshot("FINISHED"), NOW) == []
    assert tracker.last_print["outcome"] == "finished"


def test_restart_preserves_active_context_and_suppresses_replay():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    restored = PrintTracker(tracker.dump())
    assert restored.observe(snapshot("PAUSED"), NOW) == []
    assert types(restored.observe(snapshot(), NOW)) == ["resumed"]
    restored.observe(snapshot("FINISHED"), NOW)
    last = deepcopy(restored.last_print)
    again = PrintTracker(restored.dump())
    assert again.observe(snapshot("FINISHED"), NOW) == []
    assert again.last_print == last


def test_terminal_metadata_absent_preserves_known_filament_and_name():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    terminal = snapshot("FINISHED")
    del terminal["job"]["file"]
    assert types(tracker.observe(terminal, NOW)) == ["finished"]
    assert tracker.last_print["filament_weight"] == 127.95
    assert tracker.last_print["filename"] == "DEMO - Example Frame.gcode"


def test_reused_id_can_start_new_run_after_reported_finish():
    tracker = PrintTracker()
    tracker.observe(snapshot("FINISHED"), NOW)
    assert types(tracker.observe(snapshot(), NOW)) == ["started"]
    assert types(tracker.observe(snapshot("FINISHED"), NOW)) == ["finished"]


def test_history_snapshot_is_defensive_copy():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    saved = tracker.dump()
    saved["active"]["summary"]["filament_weight"] = 0
    assert tracker.active["summary"]["filament_weight"] == 127.95


def test_missing_job_while_status_printing_does_not_end_the_run():
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    data = snapshot()
    data["job"] = None
    assert tracker.observe(data, NOW) == []
    assert tracker.active is not None and tracker.last_print is None
    assert tracker.observe(snapshot(), NOW) == []


@pytest.mark.parametrize("state", ["FINISHED", "STOPPED"])
def test_explicit_printer_terminal_state_without_job_payload(state):
    tracker = PrintTracker()
    tracker.observe(snapshot(), NOW)
    data = snapshot(state)
    data["job"] = None
    assert types(tracker.observe(data, NOW)) == [state.lower()]
    assert tracker.last_print["outcome"] == state.lower()
    assert tracker.observe(data, NOW) == []
