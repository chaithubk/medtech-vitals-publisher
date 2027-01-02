# Vitals Publisher

> Educational project for learning and practising systems engineering, built on public standards with synthetic data only. Not a clinical device.

Generates realistic patient vital signs and publishes them over MQTT to `medtech/vitals/latest`, once per second by default. This service is the only writer on that topic.

- Three scenarios: `healthy`, `sepsis` and `critical`.
- Sepsis progresses through stages: `pre_sepsis`, `sepsis_onset`, `sepsis`, `septic_shock`.
- Optional patient data from [Synthea](https://synthetichealth.github.io/synthea/).
- Same `--seed`, same sequence of readings.
- Every payload is checked against the telemetry contract before it is sent. An invalid payload stops the service.

No real patient data is used, sent or stored.

## Quick start

Needs Python 3.12+ and an MQTT broker (the dev container starts Mosquitto for you).

```bash
pip install -r requirements.txt
export MEDTECH_VITALS_SCHEMA="$(python scripts/contract_schemas.py)/vitals/vitals.schema.json"
python -m src --scenario healthy
```

More examples:

```bash
python -m src --scenario sepsis                         # sepsis progression
python -m src --scenario sepsis --stage sepsis_onset    # start at a stage
python -m src --scenario sepsis --patient-id PAT-007 --seed 42
python -m src --scenario sepsis --interval 5            # publish every 5 seconds
```

Watch the output:

```bash
mosquitto_sub -h localhost -p 1883 -t medtech/vitals/latest -v
```

## Settings

Set these as environment variables. The most common ones:

| Variable | Default | Meaning |
|---|---|---|
| `MQTT_BROKER` | `localhost` | Broker host |
| `MQTT_PORT` | `1883` | Broker port |
| `SCENARIO` | `healthy` | `healthy`, `sepsis` or `critical` |
| `SEED` | `42` | Random seed |
| `PUBLISH_INTERVAL_S` | `1` | Seconds between readings |

The full list is in [Configuration](docs/configuration.md).

## Tests and checks

```bash
python -m pytest -q          # no broker needed
bash tools/check_ci.sh       # same checks as CI
```

## More documentation

| Topic | Where |
|---|---|
| Dev container and Git setup | [docs/development-setup.md](docs/development-setup.md) |
| All settings and options | [docs/configuration.md](docs/configuration.md) |
| Payload fields, stages and scoring | [docs/payload-reference.md](docs/payload-reference.md) |
| Contract schema, updates and runtime checks | [docs/contract.md](docs/contract.md) |
| Synthea data and the demo dataset | [docs/synthea.md](docs/synthea.md) |
| Code layout, tests and debugging | [docs/testing-and-debugging.md](docs/testing-and-debugging.md) |
| Which docs are authoritative, versioning | [docs/documentation-policy.md](docs/documentation-policy.md) |
| Design decisions | [ADR-001](docs/adr/ADR-001-contract-management-migration.md) |

The payload format is owned by [medtech-telemetry-contract](https://github.com/chaithubk/medtech-telemetry-contract).

## License

Apache 2.0. See [LICENSE](LICENSE).
