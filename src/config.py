"""Configuration constants for the MedTech Vitals Publisher.

All runtime-tunable values are read from environment variables with sensible defaults.
"""

import os
from typing import Mapping, Optional, Tuple


def _get_int_env(
    name: str,
    default: int,
) -> int:
    """Parse an integer environment variable with a safe fallback.

    Args:
        name: Environment variable name.
        default: Value to use when the variable is absent or non-numeric.

    Returns:
        Parsed integer value, or *default* when the variable is unset or invalid.
    """
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def mqtt_credentials(env: Optional[Mapping[str, str]] = None) -> Optional[Tuple[str, str]]:
    """Broker credentials from the environment, or None for an anonymous connection.

    MQTT_USERNAME selects the account. The password is read from the file named by
    MQTT_PASSWORD_FILE (systemd LoadCredential), else MQTT_PASSWORD, so no secret is
    baked into an image or a repo.
    """
    env = os.environ if env is None else env
    user = env.get("MQTT_USERNAME", "")
    if not user:
        return None
    path = env.get("MQTT_PASSWORD_FILE", "")
    if path:
        with open(path, encoding="utf-8") as fh:
            return user, fh.read().strip()
    return user, env.get("MQTT_PASSWORD", "")


# MQTT connection settings
MQTT_BROKER: str = os.environ.get(
    "MQTT_BROKER",
    "localhost",
)
MQTT_PORT: int = _get_int_env(
    "MQTT_PORT",
    1883,
)
MQTT_TOPIC: str = "medtech/vitals/latest"
MQTT_STATUS_TOPIC: str = "medtech/vitals/status"
MQTT_QOS: int = 1

# Publishing cadence (override with PUBLISH_INTERVAL_S env var or --interval CLI flag)
PUBLISH_INTERVAL_S: int = _get_int_env(
    "PUBLISH_INTERVAL_S",
    1,
)

# Patient / simulation settings
PATIENT_ID: str = os.environ.get(
    "PATIENT_ID",
    "P001",
)
SYNTHEA_DATA_PATH: str = os.environ.get(
    "SYNTHEA_DATA_PATH",
    "",
)
SCENARIO_STAGE: str = os.environ.get(
    "SCENARIO_STAGE",
    "",
)
SEED: int = _get_int_env(
    "SEED",
    42,
)

# Runtime contract validation
# Default path matches the Yocto rootfs install location; override with MEDTECH_VITALS_SCHEMA.
VITALS_SCHEMA_PATH: str = os.environ.get(
    "MEDTECH_VITALS_SCHEMA",
    "/usr/share/medtech/contracts/vitals/vitals.schema.json",
)

# Vital-sign ranges and quality scores per scenario (v1 legacy — kept for backward
# compatibility; v2 ranges are defined in src/progression.py)
SCENARIOS: dict = {
    "healthy": {
        "hr": (
            60,
            100,
        ),
        "bp_sys": (
            90,
            130,
        ),
        "bp_dia": (
            60,
            85,
        ),
        "o2_sat": (
            95,
            100,
        ),
        "temp": (
            36.5,
            37.5,
        ),
        "quality": 95,
    },
    "sepsis": {
        "hr": (
            110,
            140,
        ),
        "bp_sys": (
            100,
            160,
        ),
        "bp_dia": (
            65,
            100,
        ),
        "o2_sat": (
            90,
            95,
        ),
        "temp": (
            38.5,
            40,
        ),
        "quality": 85,
    },
    "critical": {
        "hr": (
            140,
            180,
        ),
        "bp_sys": (
            80,
            200,
        ),
        "bp_dia": (
            40,
            120,
        ),
        "o2_sat": (
            60,
            90,
        ),
        "temp": (
            40,
            42,
        ),
        "quality": 75,
    },
}
