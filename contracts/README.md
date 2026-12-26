# Telemetry contract pin

[medtech-telemetry-contract](https://github.com/chaithubk/medtech-telemetry-contract) owns the
message schemas. This repo keeps no copy, only `contract-pin.json`: the release tag, its
commit, the schemas this service uses and a summary of the last update.

| Where the schema is needed | How it gets there |
|---|---|
| Tests and local runs | `scripts/contract_schemas.py` downloads it once into `.contract-schemas/<commit>/`, which git ignores |
| Container image | The `contract` stage of the `Dockerfile` downloads it while the image is built |
| Device image | The `medtech-system` recipe in medtech-device-os installs it from the contract repo |

Every download uses the pinned commit, never a branch or tag, and each file must match its
SHA-256 in the pin. Nothing is downloaded at runtime.

## Update the pin

Do not edit the pin by hand. A contract release starts the **Update Telemetry Contract** workflow,
which opens a PR. A weekly check catches missed releases. To do it yourself:

```bash
python scripts/update_contract_pin.py --tag latest   # or --tag v3.1.0
```

The device pins the contract in its own recipe, so update medtech-device-os in the same milestone.
