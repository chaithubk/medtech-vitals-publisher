"""Shared pytest fixtures for the test suite."""

import pytest

from scripts import contract_schemas

VITALS_SCHEMA = contract_schemas.cached() / "vitals" / "vitals.schema.json"


@pytest.fixture(autouse=True)
def use_pinned_schema(
    monkeypatch,
):
    """Point VITALS_SCHEMA_PATH at the pinned contract schema for all tests.

    This ensures VitalsSimulator construction (which calls
    initialize_runtime_schema at startup) succeeds in the test environment
    without needing a device rootfs at /usr/share/medtech/...
    """
    monkeypatch.setattr(
        "src.config.VITALS_SCHEMA_PATH",
        str(VITALS_SCHEMA),
    )
