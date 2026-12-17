# Documentation policy and versioning

Moved from the root README.

## Documentation Classification

This repository intentionally keeps both implementation-facing and product-facing
documentation. Each document is explicitly classified to reduce drift:

- **Normative (must match code/tests/contracts):** `README.md`, `contracts/README.md`,
  `contracts/vitals/vitals.schema.json`, `contracts/vitals/contract-pin.json`
- **Aspirational (planning/learning, may describe future intent):**
  `PRODUCT_REQUIREMENTS.md`, `docs/prd/PRD-002-vitals-publisher.md`,
  `docs/product-learning.md`, `docs/product-evidence/*`, `docs/validation/*`

If normative and aspirational documents disagree, treat the normative set as the
runtime source of truth and update aspirational docs accordingly.

## Versioning Policy

Service versioning is intentionally independent from telemetry contract schema
versioning:

- Service release/version tracks application behavior and operational changes.
- Contract schema version tracks payload compatibility in the telemetry contract.

The payload `version` field is derived from pinned contract metadata, while service
release tags are managed independently.

## Synthetic Data and Privacy Statement

No real patient PHI/PII is used, transmitted, or stored by this service. Synthetic
records may contain person-like demographic fields generated for realism.
