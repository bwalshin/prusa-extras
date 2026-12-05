"""State-based intervals with bounded retry backoff."""

from .const import (
    CONF_ACTIVE_INTERVAL,
    CONF_ADAPTIVE,
    CONF_IDLE_INTERVAL,
    CONF_INTERVAL,
    DEFAULT_ACTIVE_INTERVAL,
    DEFAULT_IDLE_INTERVAL,
    DEFAULT_INTERVAL,
)
from .data import mapping


def polling_interval(options, snapshot=None, failures=0):
    if not options.get(CONF_ADAPTIVE, True):
        return "fixed", options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
    idle = options.get(CONF_IDLE_INTERVAL, DEFAULT_IDLE_INTERVAL)
    if failures:
        return "offline", min(300, max(60, idle) * 2 ** min(failures - 1, 4))
    snapshot = mapping(snapshot)
    state = mapping(snapshot.get("job")).get("state") or mapping(
        mapping(snapshot.get("status")).get("printer")
    ).get("state")
    if state in ("PRINTING", "PAUSED", "BUSY", "ATTENTION", "ERROR"):
        return "active", options.get(CONF_ACTIVE_INTERVAL, DEFAULT_ACTIVE_INTERVAL)
    return "idle", idle
