"""Observed print transitions and a persistable summary, independent of HA."""

from copy import deepcopy

from .data import extract, mapping

ACTIVE_STATES = {"PRINTING", "PAUSED", "BUSY", "ATTENTION", "ERROR"}
TERMINAL_STATES = {"FINISHED", "STOPPED"}


def job_key(job):
    if job.get("id") is not None:
        return [job["id"]]
    file = mapping(job.get("file"))
    return [None, file.get("path"), file.get("m_timestamp")]


def summary_for(job, observed_at, first_observed_at, previous=None):
    file = mapping(job.get("file"))
    values = extract(job)
    values = {
        "job_id": job.get("id"),
        "filename": file.get("display_name") or file.get("name"),
        "first_observed_at": first_observed_at,
        "last_observed_at": observed_at,
        "last_reported_state": job.get("state"),
        **values,
        "estimate_basis": "Whole sliced file; not measured spool consumption",
    }
    previous = mapping(previous)
    return {key: previous.get(key) if value is None else value for key, value in values.items()}


class PrintTracker:
    """Only emit transitions between contiguous successful observations."""

    def __init__(self, saved=None):
        saved = mapping(saved)
        self.active = deepcopy(saved.get("active"))
        self.last_print = deepcopy(saved.get("last_print"))
        self.finalized_key = saved.get("finalized_key")
        self.previous_state = None
        self.previous_key = None
        self.contiguous = False

    def dump(self):
        return deepcopy(
            {"active": self.active, "last_print": self.last_print, "finalized_key": self.finalized_key}
        )

    def connection_lost(self):
        self.contiguous = False

    def _finish(self, outcome, reason, now):
        if self.active is None:
            return
        self.last_print = deepcopy(self.active["summary"])
        self.last_print.update(outcome=outcome, end_reason=reason, end_observed_at=now)
        self.finalized_key = self.active["key"]
        self.active = None

    def observe(self, snapshot, now):
        """Consume normalized data; return only events justified by observations."""
        status = mapping(snapshot.get("status"))
        job = mapping(snapshot.get("job"))
        printer_state = mapping(status.get("printer")).get("state")
        state = job.get("state") or printer_state
        key = job_key(job) if job else None
        events = []
        can_emit = self.contiguous
        previous_state, previous_key = self.previous_state, self.previous_key

        if not job:
            # The two endpoints can briefly disagree during a job transition.
            # Missing job metadata while the printer still reports an active
            # state is a telemetry gap, not evidence that this job ended.
            if state in ("PRINTING", "PAUSED", "BUSY", "ATTENTION") or state is None:
                self.contiguous = False
                return []
            # Empty job response cannot prove completion or cancellation.
            if self.active:
                if state in TERMINAL_STATES:
                    details = self.active["summary"]
                    if can_emit:
                        events.append(
                            {
                                "event_type": state.lower(),
                                "job_id": details.get("job_id"),
                                "filename": details.get("filename"),
                            }
                        )
                    self._finish(state.lower(), "printer_reported_terminal_state", now)
                else:
                    outcome = (
                        "error"
                        if state == "ERROR" or self.active["summary"].get("last_reported_state") == "ERROR"
                        else "unknown"
                    )
                    self._finish(outcome, "job_no_longer_reported", now)
            if can_emit and state == "ERROR" and previous_state != "ERROR":
                events.append({"event_type": "error", "job_id": None, "filename": None})
        else:
            if self.active and self.active["key"] != key:
                self._finish("unknown", "replaced_by_another_job", now)

            if state in ACTIVE_STATES:
                if not self.active:
                    self.active = {"key": key, "summary": summary_for(job, now, now)}
                    # A reported active run after a terminal state may reuse an ID.
                    self.finalized_key = None
                else:
                    first = self.active["summary"]["first_observed_at"]
                    self.active["summary"] = summary_for(job, now, first, self.active["summary"])
            elif state in TERMINAL_STATES and self.finalized_key != key:
                first = self.active["summary"]["first_observed_at"] if self.active else now
                previous = self.active["summary"] if self.active else None
                self.active = {"key": key, "summary": summary_for(job, now, first, previous)}
                self._finish(state.lower(), "reported_by_prusa", now)

            if can_emit:
                event_type = None
                if state == "PRINTING":
                    if key == previous_key and previous_state == "PAUSED":
                        event_type = "resumed"
                    elif (
                        key != previous_key
                        or previous_state in TERMINAL_STATES
                        or previous_state in ("IDLE", "READY")
                    ):
                        event_type = "started"
                elif state == "PAUSED" and (state != previous_state or key != previous_key):
                    event_type = "paused"
                elif state in TERMINAL_STATES and (state != previous_state or key != previous_key):
                    # Do not emit a terminal event for a wholly unobserved job.
                    if key == previous_key and previous_state in ACTIVE_STATES:
                        event_type = state.lower()
                elif state == "ERROR" and (state != previous_state or key != previous_key):
                    event_type = "error"
                if event_type:
                    file = mapping(job.get("file"))
                    events.append(
                        {
                            "event_type": event_type,
                            "job_id": job.get("id"),
                            "filename": file.get("display_name") or file.get("name"),
                        }
                    )

        self.previous_state, self.previous_key = state, key
        self.contiguous = True
        for event in events:
            event.update(previous_state=previous_state, state=state, observed_at=now)
        return events
