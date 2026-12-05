"""Offline simulation through the same coordinator and entity data pipeline."""

import json
from copy import deepcopy
from pathlib import Path
from time import monotonic

from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import CONF_DEMO_STATE
from .coordinator import PrusaExtrasCoordinator
from .data import normalize_job


def load_demo_data():
    """Read packaged fixtures in HA's executor, never the event loop."""
    return json.loads(Path(__file__).with_name("demo_data.json").read_text(encoding="utf-8"))


def demo_snapshot(sample, state="PRINTING", elapsed=0):
    """Return an independent sample: no networking, file downloads or commands."""
    result = deepcopy(sample)
    status, job = result["status"], result["job"]
    if state == "IDLE":
        status["printer"]["state"] = "IDLE"
        status.pop("job", None)
        result["job"] = None
        return {"status": status, "job": None}
    if state == "PRINTING":
        elapsed = max(0, int(elapsed))
        initial_remaining = job["time_remaining"]
        if elapsed >= initial_remaining:
            state = "FINISHED"
        else:
            job["time_printing"] += elapsed
            job["time_remaining"] -= elapsed
            job["progress"] = round(12 + 88 * elapsed / initial_remaining, 2)
    if state == "FINISHED":
        job.update(
            progress=100.0, time_remaining=0, time_printing=job["file"]["meta"]["estimated_print_time"]
        )
        status["printer"]["axis_z"] = job["file"]["meta"]["max_layer_z"]
    if state == "ERROR":
        status["printer"]["status_printer"] = {"ok": False, "message": "Demo: simulated printer error"}
    status["printer"]["state"] = job["state"] = state
    status["job"] = {key: job[key] for key in ("id", "progress", "time_remaining", "time_printing")}
    return {"status": status, "job": normalize_job(job, status)}


class PrusaDemoCoordinator(PrusaExtrasCoordinator):
    """Advance sample print timing on polls without contacting any printer."""

    def __init__(self, hass, entry, sample):
        super().__init__(hass, entry, None, sample["info"], sample["version"])
        self.sample = sample
        self.started = monotonic()
        self.current_demo_state = entry.options.get(CONF_DEMO_STATE, "PRINTING")

    async def _fetch_snapshot(self):
        if self.config_entry.options.get(CONF_DEMO_STATE) == "OFFLINE":
            raise UpdateFailed("Demo: simulated disconnected printer")
        return demo_snapshot(
            self.sample,
            self.config_entry.options.get(CONF_DEMO_STATE, "PRINTING"),
            monotonic() - self.started,
        )
