"""Version rule (ADR 0003): shared vectors, and the emitted version matches the pin."""

import json
from pathlib import Path

import pytest

from src import contract_compat as cc
from src.schema import SCHEMA_VERSION

ROOT = Path(__file__).resolve().parent.parent
VECTORS = json.loads((ROOT / "tests" / "vectors" / "version-compat.json").read_text())


@pytest.mark.parametrize("case", VECTORS["cases"], ids=lambda c: repr(c["payload"]))
def test_version_vectors(case):
    assert cc.check_version(case["payload"], VECTORS["pin"]) == case["outcome"]


def test_emitted_version_is_the_pin():
    pin = json.loads((ROOT / "contracts" / "vitals" / "contract-pin.json").read_text())
    assert SCHEMA_VERSION == pin["tag"].lstrip("v")
    assert cc.check_version(SCHEMA_VERSION, SCHEMA_VERSION) == cc.ACCEPT
