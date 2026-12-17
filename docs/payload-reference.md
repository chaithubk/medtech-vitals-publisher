# Payload reference

Moved from the root README. Every field the publisher sends on `medtech/vitals/latest`, plus stages and scoring rules.

All messages are published to `medtech/vitals/latest` as JSON.

```json
{
  "version": "2.1.1",
  "patient_id": "P001",
  "scenario": "sepsis",
  "scenario_stage": "sepsis_onset",
  "timestamp": 1712973600000,
  "hr": 118.3,
  "bp_sys": 101.5,
  "bp_dia": 63.2,
  "o2_sat": 91.8,
  "temperature": 39.1,
  "respiratory_rate": 23.4,
  "wbc": 15.2,
  "lactate": 2.7,
  "creatinine": 1.6,
  "altered_mentation": false,
  "sirs_score": 3,
  "qsofa_score": 2,
  "sepsis_stage": "septic_shock",
  "sepsis_onset_ts": 1712973480000,
  "quality": "degraded",
  "source": "simulator"
}
```

### Field Reference

| Field             | Type        | Description                                                     |
|-------------------|-------------|-----------------------------------------------------------------|
| `version`         | `string`    | Contract schema version in SemVer format, sourced from the pinned contract metadata |
| `patient_id`      | `string`    | Patient identifier                                              |
| `scenario`        | `string`    | High-level scenario: `healthy`, `sepsis`, `critical`            |
| `scenario_stage`  | `string`    | Active progression stage (see stages below)                     |
| `timestamp`       | `integer`   | Wall-clock time in **milliseconds** since Unix epoch            |
| `hr`              | `float`     | Heart rate (bpm)                                                |
| `bp_sys`          | `float`     | Systolic blood pressure (mmHg)                                  |
| `bp_dia`          | `float`     | Diastolic blood pressure (mmHg)                                 |
| `o2_sat`          | `float`     | Peripheral O2 saturation (%)                                    |
| `temperature`     | `float`     | Core body temperature (°C)                                      |
| `respiratory_rate`| `float`     | Respiratory rate (breaths/min)                                  |
| `wbc`             | `float`     | White blood cell count (x10^3/uL) — simulated/estimated         |
| `lactate`         | `float`     | Serum lactate (mmol/L) — simulated/estimated                    |
| `creatinine`      | `float`     | Serum creatinine (mg/dL) — organ dysfunction marker             |
| `altered_mentation` | `bool`    | True when GCS < 15 (qSOFA mental-status criterion)              |
| `sirs_score`      | `integer`   | SIRS criteria met (0-4)                                         |
| `qsofa_score`     | `integer`   | qSOFA score (0-3)                                               |
| `sepsis_stage`    | `string`    | Classified stage: `none`, `sirs`, `sepsis`, `septic_shock`      |
| `sepsis_onset_ts` | `int/null`  | ms-epoch when sepsis first detected; `null` if not yet          |
| `quality`         | `string`    | Signal quality: `"good"`, `"degraded"`, or `"poor"`            |
| `source`          | `string`    | Data source: `"simulator"` (built-in engine) or `"synthea"` (Synthea bridge) |

### Progression Stages

| Stage          | Description                                         |
|----------------|-----------------------------------------------------|
| `healthy`      | Stable normal physiology                            |
| `pre_sepsis`   | Mild drift — SIRS may be < 2                        |
| `sepsis_onset` | Early deterioration — SIRS >= 2 starts here         |
| `sepsis`       | Progressive decline — qSOFA >= 2                    |
| `septic_shock` | Haemodynamic failure — bp_sys < 65 mmHg or lactate > 2 mmol/L |

### Scoring Definitions

**SIRS** (Systemic Inflammatory Response Syndrome) — each criterion adds 1 point:
1. Temperature > 38 °C or < 36 °C
2. Heart rate > 90 bpm
3. Respiratory rate > 20 breaths/min
4. WBC > 12,000/uL or < 4,000/uL

**qSOFA** (quick Sequential Organ Failure Assessment) — each criterion adds 1 point:
1. Respiratory rate >= 22 breaths/min
2. Systolic BP <= 100 mmHg
3. Altered mental status (GCS < 15)

**Sepsis staging** (simplified and illustrative; borrows qSOFA from Sepsis-3, Singer et al. 2016, but is not a Sepsis-3 implementation):
- `septic_shock`: qSOFA >= 2 AND (BP_sys < 65 OR lactate > 2.0)
- `sepsis`: qSOFA >= 2
- `sirs`: SIRS score >= 2
- `none`: otherwise
