# Telemetry contract and runtime enforcement

Moved from the root README. How the publisher gets the contract schema and what it does when a payload is invalid.

## Telemetry Contract

The canonical v2 MQTT payload schema is centrally owned in
**[chaithubk/medtech-telemetry-contract](https://github.com/chaithubk/medtech-telemetry-contract)**.

This repository keeps no copy of it. `contracts/vitals/contract-pin.json` names the release
and its commit, and the schema is downloaded at that commit for tests and image builds. See
[contracts/README.md](../contracts/README.md) for how it reaches each place and how to update
the pin.

> **Policy:** Every payload published by this service must validate against the pinned
> schema. CI enforces this via `tests/test_contract_schema_v2.py`.

### Drift detection

Primary mechanism is release-driven (repository dispatch from contract release
events). A scheduled workflow (`.github/workflows/contract-drift-check.yml`) is
kept as a fallback and checks weekly for missed updates.

### Runtime contract enforcement

In production (Yocto image), the device rootfs ships the canonical schema at:

```
/usr/share/medtech/contracts/vitals/vitals.schema.json
```

The publisher **requires this schema file to be present** and loads it at
startup.  Every outbound payload is validated against the schema before it is
published to MQTT.  There is no opt-in flag — enforcement is always on.

- If the schema file is **missing, unreadable, or not valid JSON** at startup →
  the service **exits with code 1** (hard-fail, do not enter the publish loop).
- If a payload **does not conform to the schema** before publishing → the service
  **exits with code 1** (hard-fail, do not publish invalid telemetry).

Override the schema path for local testing or non-Yocto deployments:

```bash
export MEDTECH_VITALS_SCHEMA="$(python scripts/contract_schemas.py)/vitals/vitals.schema.json"
python -m src --scenario healthy
```

> **Yocto note:** the contract recipe installs the schema to
> `/usr/share/medtech/contracts/vitals/vitals.schema.json`. Setting
> `MEDTECH_VITALS_SCHEMA` is only necessary when the schema lives at a
> non-default location (e.g. local development or alternative rootfs layouts).

## Version rule (ADR 0003)

The publisher emits exactly the pinned contract version as `version`
(`contracts/vitals/contract-pin.json`, `v3.0.0` -> `3.0.0`); startup fails if the tag is
not strict `MAJOR.MINOR.PATCH`. `src/contract_compat.py` is the shared helper, copied
unchanged from `medtech-telemetry-contract/helpers/python/`; `tests/vectors/` holds the
shared vectors. Each release declares its contract in the
`org.medtech.contract.version` image label and a `Contract:` line in the release notes.
A release that changes the pinned contract MAJOR is a service MAJOR bump.
