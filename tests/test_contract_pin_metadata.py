"""The contract pin names the release, its commit and the schemas this service uses."""

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
CONTRACTS_DIR = REPO_ROOT / "contracts"
PIN_FILE = CONTRACTS_DIR / "contract-pin.json"


def _load_json(
    path: Path,
) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_pin_file_exists_and_has_required_fields():
    assert PIN_FILE.exists(), f"Missing contract pin metadata: {PIN_FILE}"
    pin = _load_json(PIN_FILE)

    required = {
        "contract_repo",
        "tag",
        "commit_sha",
        "schemas",
        "synced_at_utc",
        "compatibility",
        "schema_diff",
        "application_code_changes_required",
    }
    missing = required - set(pin.keys())
    assert not missing, f"Missing required metadata fields: {sorted(missing)}"


def test_pin_names_the_vitals_schema():
    pin = _load_json(PIN_FILE)
    assert pin["schemas"] == {"medtech/vitals/latest": "schemas/vitals/vitals.schema.json"}
    assert set(pin["sha256"]) == set(pin["schemas"].values())
    assert re.fullmatch(r"[0-9a-f]{40}", pin["commit_sha"])


def test_repo_keeps_no_schema_copy():
    assert not list(CONTRACTS_DIR.rglob("*.schema.json"))


def test_compatibility_metadata_shape():
    pin = _load_json(PIN_FILE)
    compatibility = pin["compatibility"]
    assert isinstance(
        compatibility,
        dict,
    )
    assert "classification" in compatibility
    assert "breaking" in compatibility
    assert isinstance(
        compatibility["breaking"],
        bool,
    )


def test_schema_diff_metadata_shape():
    pin = _load_json(PIN_FILE)
    schema_diff = pin["schema_diff"]
    assert isinstance(
        schema_diff,
        dict,
    )
    expected = {
        "required_added",
        "required_removed",
        "properties_added",
        "properties_removed",
        "type_changed",
    }
    assert expected.issubset(schema_diff.keys())
    for key in expected:
        assert isinstance(
            schema_diff[key],
            list,
        ), f"Expected list at schema_diff.{key}"
