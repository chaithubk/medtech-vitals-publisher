# Configuration and usage

Moved from the root README. All simulator options and environment variables.

## Running the Simulator

```bash
# The contract schema, needed once per shell
export MEDTECH_VITALS_SCHEMA="$(python scripts/contract_schemas.py)/vitals/vitals.schema.json"

# Default scenario (healthy)
python -m src --scenario healthy

# Sepsis progression scenario
python -m src --scenario sepsis

# Sepsis starting at a specific stage
python -m src --scenario sepsis --stage sepsis_onset

# Set a specific patient ID and seed for reproducibility
python -m src --scenario sepsis --patient-id PAT-007 --seed 42

# Override publish interval (e.g. 5 seconds for faster testing)
python -m src --scenario sepsis --interval 5

# Use Synthea output as data source
python -m src --scenario sepsis --synthea-path data/synthea/csv --patient-id <uuid>
```

### Environment Variables

| Variable                | Default                                              | Description                                               |
|-------------------------|------------------------------------------------------|-----------------------------------------------------------|
| `MQTT_BROKER`           | `localhost`                                          | Broker hostname or IP                                     |
| `MQTT_PORT`             | `1883`                                               | Broker TCP port                                           |
| `SCENARIO`              | `healthy`                                            | Clinical scenario (`healthy`, `sepsis`, `critical`)       |
| `PATIENT_ID`            | `P001`                                               | Patient identifier in every v2 payload                    |
| `SYNTHEA_DATA_PATH`     | *(empty)*                                            | Path to Synthea `output/csv` directory                    |
| `SCENARIO_STAGE`        | *(empty)*                                            | Starting stage within scenario                            |
| `SEED`                  | `42`                                                 | RNG seed for deterministic replay                         |
| `PUBLISH_INTERVAL_S`    | `1`                                                  | Seconds between published readings                        |
| `LOGLEVEL`              | `INFO`                                               | Logging verbosity                                         |
| `MEDTECH_VITALS_SCHEMA` | `/usr/share/medtech/contracts/vitals/vitals.schema.json` | Runtime schema path (overrides device rootfs default) |
