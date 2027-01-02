#!/usr/bin/env python3
"""Move the telemetry contract pin to another release.

Writes ``contracts/contract-pin.json`` with the tag, its commit and a summary of
what changed in the vitals schema. The schema itself stays in the contract repository;
``contract_schemas.py`` downloads it at the pinned commit.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import contract_schemas

REPO_OWNER = "chaithubk"
REPO_NAME = "medtech-telemetry-contract"
REPO_ROOT = Path(__file__).parent.parent
METADATA_DEST = contract_schemas.PIN_FILE


def _read_pinned_tag() -> str:
    """Return the pinned contract tag from metadata."""
    if not METADATA_DEST.exists():
        raise RuntimeError(
            "No existing pin found. Expected contracts/contract-pin.json."
        )
    data = json.loads(METADATA_DEST.read_text(encoding="utf-8"))
    tag = str(data.get("tag", "")).strip()
    if not tag:
        raise RuntimeError("Missing 'tag' in contracts/contract-pin.json")
    return tag


def _api_request(url: str) -> urllib.request.Request:
    """A GitHub API request, with GH_TOKEN when set: anonymous calls share a low rate limit."""
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return urllib.request.Request(url, headers=headers)


def _fetch_latest_tag() -> str:
    """Return the latest published tag name from the contract repo via GitHub API."""
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases/latest"
    req = _api_request(url)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            return data["tag_name"]
    except Exception:
        # Fall back to listing tags if there are no GitHub releases
        url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/tags"
        req = _api_request(url)
        with urllib.request.urlopen(req, timeout=15) as resp:
            tags = json.loads(resp.read())
            if not tags:
                raise RuntimeError(f"No tags found in {REPO_OWNER}/{REPO_NAME}")
            return tags[0]["name"]


def _github_api_json(url: str) -> Any:
    """Call GitHub REST API and return decoded JSON payload."""
    req = _api_request(url)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def _fetch_commit_sha_for_tag(tag: str) -> str:
    """Resolve commit SHA for a given tag using the GitHub API."""
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/commits/{tag}"
    data = _github_api_json(url)
    sha = str(data.get("sha", "")).strip()
    if not sha:
        raise RuntimeError(f"Could not resolve commit SHA for tag {tag}")
    return sha


def _fetch_release_breaking_hint(tag: str) -> bool | None:
    """Best-effort breaking hint from release notes; returns None if unavailable."""
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases/tags/{tag}"
    try:
        release = _github_api_json(url)
    except urllib.error.HTTPError:
        return None
    body = str(release.get("body") or "")
    if not body:
        return None
    lowered = body.lower()
    return "breaking" in lowered or "incompatible" in lowered


def _vitals_schema(pin: dict[str, Any]) -> dict[str, Any]:
    """The vitals schema of *pin*, from the local download or the contract repository."""
    path = contract_schemas.cached(pin) / "vitals" / "vitals.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_semver_tag(tag: str) -> tuple[int, int, int] | None:
    """Return (major, minor, patch) for v-prefixed tags; otherwise None."""
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def _schema_diff(
    old_schema: dict[str, Any] | None, new_schema: dict[str, Any]
) -> dict[str, list[str]]:
    """Compute high-value schema diff slices for review and compatibility hints."""
    old_schema = old_schema or {}
    old_required = set(old_schema.get("required", []))
    new_required = set(new_schema.get("required", []))
    old_props = (
        old_schema.get("properties", {})
        if isinstance(old_schema.get("properties", {}), dict)
        else {}
    )
    new_props = (
        new_schema.get("properties", {})
        if isinstance(new_schema.get("properties", {}), dict)
        else {}
    )

    type_changed: list[str] = []
    for key in sorted(set(old_props.keys()) & set(new_props.keys())):
        old_type = (
            old_props.get(key, {}).get("type")
            if isinstance(old_props.get(key, {}), dict)
            else None
        )
        new_type = (
            new_props.get(key, {}).get("type")
            if isinstance(new_props.get(key, {}), dict)
            else None
        )
        if old_type != new_type:
            type_changed.append(key)

    return {
        "required_added": sorted(new_required - old_required),
        "required_removed": sorted(old_required - new_required),
        "properties_added": sorted(set(new_props.keys()) - set(old_props.keys())),
        "properties_removed": sorted(set(old_props.keys()) - set(new_props.keys())),
        "type_changed": type_changed,
    }


def _compatibility_from_semver_and_diff(
    previous_tag: str | None, target_tag: str, diff: dict[str, list[str]]
) -> tuple[str, bool, str]:
    """Return (classification, breaking, source) for compatibility metadata."""
    breaking_by_diff = bool(
        diff["required_removed"] or diff["properties_removed"] or diff["type_changed"]
    )
    if breaking_by_diff:
        return "breaking", True, "schema_diff"

    if previous_tag:
        prev = _parse_semver_tag(previous_tag)
        tgt = _parse_semver_tag(target_tag)
        if prev and tgt:
            if tgt[0] > prev[0]:
                return "breaking", True, "semver"
            if tgt[1] > prev[1]:
                return "minor", False, "semver"
            if tgt[2] > prev[2]:
                return "patch", False, "semver"
            if tgt == prev:
                return "patch", False, "semver"

    return "unknown", False, "insufficient_data"


def _build_summary_markdown(
    previous_tag: str | None,
    target_tag: str,
    metadata: dict[str, Any],
) -> str:
    """Render human-readable update summary for automated vendor PR body."""
    diff = metadata["schema_diff"]
    compat = metadata["compatibility"]
    app_changes = "Yes" if metadata["application_code_changes_required"] else "No"
    breaking = "Yes" if compat["breaking"] else "No"

    return "\n".join(
        [
            "## Contract Pin Update",
            "",
            f"- Previous tag: `{previous_tag or 'none'}`",
            f"- New tag: `{target_tag}`",
            f"- Commit SHA: `{metadata['commit_sha']}`",
            f"- Compatibility classification: `{compat['classification']}`",
            f"- Breaking change: **{breaking}**",
            f"- Application code changes likely needed: **{app_changes}**",
            "",
            "## Schema Diff Summary",
            "",
            f"- Required fields added: {len(diff['required_added'])}",
            f"- Required fields removed: {len(diff['required_removed'])}",
            f"- Properties added: {len(diff['properties_added'])}",
            f"- Properties removed: {len(diff['properties_removed'])}",
            f"- Property types changed: {len(diff['type_changed'])}",
            "",
            "## Compatibility Notes",
            "",
            "- `breaking`: requires migration checklist + consumer code review.",
            "- `minor`: review payload handling and optional field usage.",
            "- `patch`: low-risk compatibility update, still verify tests.",
            "",
            "## Changed Files",
            "",
            "- `contracts/contract-pin.json`",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Move the telemetry contract pin to another release."
    )
    parser.add_argument(
        "--tag",
        default=None,
        help=(
            "Contract repo tag to pin (e.g. v2.0.0). "
            "Use 'latest' to auto-resolve. "
            "Defaults to the version in contracts/contract-pin.json."
        ),
    )
    parser.add_argument(
        "--summary-file",
        default=None,
        help="Optional path to write a Markdown summary for PR descriptions.",
    )
    args = parser.parse_args(argv)

    # Resolve the desired tag
    if args.tag is None:
        tag = _read_pinned_tag()
        print(f"Using pinned tag from {METADATA_DEST.relative_to(REPO_ROOT)}: {tag}")
    elif args.tag.lower() == "latest":
        tag = _fetch_latest_tag()
        print(f"Resolved latest tag: {tag}")
    else:
        tag = args.tag
        print(f"Using requested tag: {tag}")

    previous = json.loads(METADATA_DEST.read_text(encoding="utf-8"))
    previous_tag = str(previous["tag"])
    target = {
        "contract_repo": f"{REPO_OWNER}/{REPO_NAME}",
        "tag": tag,
        "commit_sha": _fetch_commit_sha_for_tag(tag),
        "schemas": previous["schemas"],
    }
    if all(previous.get(key) == value for key, value in target.items()):
        print(f"Contract is already pinned to {tag}.")
        return 0

    target["sha256"] = contract_schemas.hashes(target)
    diff = _schema_diff(_vitals_schema(previous), _vitals_schema(target))
    classification, breaking, compat_source = _compatibility_from_semver_and_diff(
        previous_tag, tag, diff
    )
    breaking_hint = _fetch_release_breaking_hint(tag)
    if breaking_hint is True and not breaking:
        classification = "breaking"
        breaking = True
        compat_source = "release_notes"

    metadata = {
        **target,
        "synced_at_utc": dt.datetime.now(dt.UTC)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z"),
        "compatibility": {
            "classification": classification,
            "breaking": breaking,
            "source": compat_source,
            "release_notes_breaking_hint": breaking_hint,
        },
        "schema_diff": diff,
        "application_code_changes_required": bool(
            diff["required_added"]
            or diff["required_removed"]
            or diff["properties_removed"]
            or diff["type_changed"]
        ),
    }

    METADATA_DEST.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"  {METADATA_DEST.relative_to(REPO_ROOT)} — UPDATED")

    if args.summary_file:
        summary = _build_summary_markdown(previous_tag, tag, metadata)
        summary_path = Path(args.summary_file)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(summary + "\n", encoding="utf-8")
        print(f"  {summary_path} — wrote PR summary")

    return 0


if __name__ == "__main__":
    sys.exit(main())
