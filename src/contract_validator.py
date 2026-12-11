"""Runtime contract validation for outbound v2 telemetry payloads.

This module loads the JSON Schema from the device rootfs
(``MEDTECH_VITALS_SCHEMA`` or the default path
``/usr/share/medtech/contracts/vitals/vitals.schema.json``) and validates every
outbound payload before it is published.

The schema is loaded **once** at startup via :func:`initialize_runtime_schema`
and the resulting dict is stored on the simulator instance.  Every outbound
payload is then validated by :func:`validate_before_publish` before the MQTT
publish call.

Hard-fail behaviour (``sys.exit(1)``):

- Schema file missing, unreadable, or not valid JSON at startup.
- Outbound payload does not conform to the schema.

Validation uses ``fastjsonschema`` (pure Python, draft-04/06/07). The schema is
compiled once into a Python function and cached, so per-publish validation is a
plain function call. ``jsonschema`` >= 4.18 pulls ``rpds-py`` (Rust) into the
device image, which forces a full Rust toolchain build in Yocto.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Tuple

import fastjsonschema

from src import config

logger = logging.getLogger(__name__)

# Compiled validators keyed by id(schema). The schema dict is kept in the value
# so its id cannot be reused while the entry exists.
_COMPILED: Dict[int, Tuple[Dict[str, Any], Callable[[Any], Any]]] = {}

ValidationError = fastjsonschema.JsonSchemaValueException


def _compiled_validator(
    schema: Dict[str, Any],
) -> Callable[[Any], Any]:
    """Return the compiled validator for *schema*, compiling it on first use."""
    entry = _COMPILED.get(id(schema))
    if entry is None or entry[0] is not schema:
        entry = (schema, fastjsonschema.compile(schema))
        _COMPILED[id(schema)] = entry
    return entry[1]


def load_runtime_schema(
    path: str,
) -> Dict[str, Any]:
    """Load and parse the JSON Schema from *path*.

    Args:
        path: Filesystem path to the JSON Schema file.

    Returns:
        Parsed schema dict.

    Raises:
        FileNotFoundError: When the file does not exist.
        OSError: When the file cannot be read (permission error, etc.).
        json.JSONDecodeError: When the file content is not valid JSON.
    """
    schema_path = Path(path)
    if not schema_path.exists():
        raise FileNotFoundError(f"Runtime schema not found: {path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_payload(
    payload: Dict[
        str,
        Any,
    ],
    schema: Dict[
        str,
        Any,
    ],
) -> None:
    """Validate *payload* against *schema*.

    Args:
        payload: JSON-serialisable dict to validate.
        schema: JSON Schema dict.

    Raises:
        ValidationError: When validation fails.
        fastjsonschema.JsonSchemaDefinitionException: When *schema* is invalid.
    """
    _compiled_validator(schema)(payload)


def initialize_runtime_schema() -> Dict[
    str,
    Any,
]:
    """Load the runtime schema at startup; hard-fail if unavailable.

    Reads the schema path from :attr:`src.config.VITALS_SCHEMA_PATH`.
    If the file is missing, unreadable, or malformed, the process exits
    with code 1 (hard-fail).

    Returns:
        Parsed schema dict to be stored and reused for per-publish validation.
    """
    schema_path = config.VITALS_SCHEMA_PATH
    try:
        schema = load_runtime_schema(schema_path)
        logger.info(
            "Runtime schema loaded from '%s'",
            schema_path,
        )
        return schema
    except FileNotFoundError as exc:
        logger.critical(
            "Runtime schema missing at '%s': %s – aborting",
            schema_path,
            exc,
        )
        sys.exit(1)
    except OSError as exc:
        logger.critical(
            "Runtime schema unreadable at '%s': %s – aborting",
            schema_path,
            exc,
        )
        sys.exit(1)
    except json.JSONDecodeError as exc:
        logger.critical(
            "Runtime schema at '%s' is not valid JSON: %s – aborting",
            schema_path,
            exc,
        )
        sys.exit(1)


def validate_before_publish(
    payload: Dict[
        str,
        Any,
    ],
    schema: Dict[
        str,
        Any,
    ],
) -> None:
    """Validate *payload* against *schema* before publishing; hard-fail on violation.

    Args:
        payload: Outbound v2 telemetry payload dict (not yet JSON-serialised).
        schema: The runtime schema loaded by :func:`initialize_runtime_schema`.
    """
    try:
        validate_payload(
            payload,
            schema,
        )
    except ValidationError as exc:
        logger.critical(
            "Outbound payload failed contract validation: %s – aborting",
            exc.message,
        )
        sys.exit(1)
