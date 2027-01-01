"""
PIMES Runtime Service Configuration
"""

from config_loader import load_config

_cfg = load_config()

# ----------------------------------------------------------------------
# Runtime
# ----------------------------------------------------------------------

RUNTIME_VERSION = _cfg["runtime"]["version"]
MODEL_VERSION = _cfg["runtime"]["model_version"]

# ----------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------

CHECKPOINT_PATH = _cfg["model"]["checkpoint"]
DEVICE = _cfg["model"]["device"]

# ----------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------

DATA_ROOT = _cfg["data"]["root"]
STATIONS_CSV = _cfg["data"]["stations_csv"]
PRIOR_DIRECTORY = _cfg["data"]["prior_directory"]
OUTPUT_DIRECTORY = _cfg["data"]["output_directory"]

# ----------------------------------------------------------------------
# Scheduler
# ----------------------------------------------------------------------

INTERVAL_SECONDS = _cfg["scheduler"]["interval_seconds"]

# ----------------------------------------------------------------------
# Cosmic
# ----------------------------------------------------------------------

KP_DEFAULT = _cfg["cosmic"]["kp_default"]
DST_DEFAULT = _cfg["cosmic"]["dst_default"]

# ----------------------------------------------------------------------
# Options
# ----------------------------------------------------------------------

ENABLE_HEALTH_CHECK = _cfg["options"]["enable_health_check"]
ENABLE_LOGGER = _cfg["options"]["enable_logger"]
ENABLE_JSON_OUTPUT = _cfg["options"]["enable_json_output"]
ENABLE_TIMING = _cfg["options"]["enable_timing"]

# ----------------------------------------------------------------------
# Database
# ----------------------------------------------------------------------

DB_HOST = _cfg["database"]["host"]
DB_PORT = _cfg["database"]["port"]
DB_NAME = _cfg["database"]["database"]
DB_USER = _cfg["database"]["user"]
DB_PASSWORD = _cfg["database"]["password"]


def get_config():
    return _cfg

# ----------------------------------------------------------------------
# Security
# ----------------------------------------------------------------------

API_KEY = _cfg["security"]["api_key"]

ENABLE_API_KEY = _cfg["security"]["enable_api_key"]

# ----------------------------------------------------------------------
# Alert Engine
# ----------------------------------------------------------------------

ALERT_ENABLED = _cfg["alert"]["enabled"]

ALERT_THRESHOLD = _cfg["alert"]["probability_threshold"]

ALERT_COOLDOWN_HOURS = _cfg["alert"]["cooldown_hours"]

ALERT_MINIMUM_STATIONS = _cfg["alert"]["minimum_station_count"]

