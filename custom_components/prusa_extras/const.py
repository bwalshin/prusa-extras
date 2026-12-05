"""Constants for Prusa Extras."""

DOMAIN = "prusa_extras"
DEFAULT_INTERVAL = 30
DEFAULT_ACTIVE_INTERVAL = 10
DEFAULT_IDLE_INTERVAL = 60
CONF_ADAPTIVE = "adaptive_polling"
CONF_ACTIVE_INTERVAL = "active_interval"
CONF_IDLE_INTERVAL = "idle_interval"
CONF_INTERVAL = "scan_interval"
CONF_CURRENCY = "cost_currency"
CONF_DEMO = "demo"
CONF_DEMO_STATE = "demo_state"
DEMO_STATES = ("PRINTING", "PAUSED", "FINISHED", "STOPPED", "IDLE", "ERROR", "OFFLINE")
DEMO_UNIQUE_ID = "prusa_extras_demo"
PRINT_EVENT = "prusa_extras_print_event"
PRINT_EVENT_TYPES = ("started", "paused", "resumed", "finished", "stopped", "error")
