# Synthea data

Moved from the root README. How to generate, use and keep the synthetic patient data, and how the Synthea bridge maps it to payload fields.

## Generating Synthea Datasets (CI Artifact)

The workflow `.github/workflows/generate-synthea-dataset.yml` downloads a
pinned [Synthea](https://github.com/synthetichealth/synthea) release, generates
a synthetic patient population exported as CSV files, and uploads the result as
a downloadable GitHub Actions artifact — no local Java or Synthea install
required.

### Triggering the workflow

1. Go to **Actions → Generate Synthea Dataset** in the GitHub UI.
2. Click **Run workflow** and fill in the inputs:

| Input | Default | Description |
|---|---|---|
| `synthea_version` | `3.3.0` | Synthea release tag (pinned for reproducibility) |
| `module` | `sepsis` | Clinical module to simulate |
| `population` | `10` | Number of synthetic patients |
| `seed` | `42` | Random seed (same seed → same patients) |
| `state` | `Massachusetts` | US state for demographic data |
| `artifact_name` | _(auto)_ | Override artifact name; auto-computed as `synthea-<module>-p<pop>-s<seed>-v<version>` |

3. When the run completes, download the **zip artifact** (CSV tables) and the
   **manifest artifact** (`manifest.json`) from the run's **Artifacts** section.

### Using the downloaded dataset

Unzip the artifact, then point the vitals publisher at the CSV directory with
`--synthea-path`:

```bash
unzip synthea-sepsis-p10-s42-v3.3.0.zip -d synthea_data/

python -m src.simulator \
  --scenario sepsis \
  --synthea-path synthea_data/csv
```

The `manifest.json` file records the exact inputs, git SHA, generation
timestamp, file count, and total data-row count so the dataset is fully
traceable and reproducible.

### Demo Dataset In This Repo

The checked-in demo dataset under `data/synthea/demo/csv` is intentionally
trimmed for fast local runs and tests. It currently keeps only:

- `observations.csv`
- `conditions.csv`
- `patients.csv`

Current improvements in the demo data:

- Seeded LOINC vital-sign rows for the sepsis patient
  (`79590754-4679-dafd-8aab-103706580fff`).
- `conditions.csv` still contains SNOMED-CT `91302008` for sepsis onset.
- `manifest.json` reflects the trimmed file count and row totals.

### `.env.demo` (What It Is For)

`.env.demo` is a convenience env preset for running the repo demo quickly with
the bundled dataset and known sepsis patient. It is optional and not required
for runtime.

Load it and run:

```bash
set -a; . ./.env.demo; set +a
python -m src --scenario sepsis
```

Equivalent explicit CLI command (without `.env.demo`):

```bash
python -m src \
  --scenario sepsis \
  --synthea-path data/synthea/demo/csv \
  --patient-id 79590754-4679-dafd-8aab-103706580fff \
  --seed 42 \
  --interval 5
```

### `.env.demo` In CI/CD

Current GitHub Actions workflows do **not** load or source `.env.demo`.

- CI tests/lint/build: `.github/workflows/ci.yml`
- Docker PR build: `.github/workflows/docker-build.yml`
- Dataset generator: `.github/workflows/generate-synthea-dataset.yml`
- Release pipeline: `.github/workflows/release.yml`

If you want CI to run with this preset, add an explicit step to source
`.env.demo` in the target workflow job.

### Keeping artifacts small

The default population of **10** keeps artifact size under ~1 MB and the job
runtime under 2 minutes. Increase `population` for more representative datasets
when needed (e.g. 1000 for load testing).

## Synthea Integration

[Synthea](https://synthetichealth.github.io/synthea/) is an open-source
synthetic patient generator maintained by MITRE Corporation.

### Generating a Cohort

1. **Download** the Synthea jar (requires Java 11+):

   ```bash
   wget https://github.com/synthetichealth/synthea/releases/latest/download/synthea-with-dependencies.jar
   ```

2. **Run** with the sepsis module and CSV export enabled:

   ```bash
   java -jar synthea-with-dependencies.jar \
       -s 42 \
       --exporter.csv.export=true \
       --exporter.fhir.export=false \
       -m sepsis \
       -p 50 \
       Massachusetts
   ```

3. **Identify** sepsis patients:

   ```python
   from src.synthea_bridge import SyntheaBridge
   b = SyntheaBridge("output/csv")
   print("Sepsis candidates:", b.list_sepsis_patients())
   ```

4. **Run** the publisher with a selected patient:

   ```bash
   python -m src \
       --scenario sepsis \
       --synthea-path output/csv \
       --patient-id <uuid-from-step-3> \
       --seed 42
   ```

### How the Bridge Works

The `SyntheaBridge` reads `observations.csv` and maps LOINC codes to v2 fields:

| LOINC   | Description             | v2 Field            |
|---------|-------------------------|---------------------|
| 8867-4  | Heart rate              | `hr`                |
| 8480-6  | Systolic BP             | `bp_sys`            |
| 8462-4  | Diastolic BP            | `bp_dia`            |
| 59408-5 | O2 saturation (pulse)   | `o2_sat`            |
| 8310-5  | Body temperature        | `temperature`       |
| 9279-1  | Respiratory rate        | `respiratory_rate`  |
| 6690-2  | WBC count               | `wbc`               |
| 2524-7  | Lactate                 | `lactate`           |

Fields absent from Synthea output (e.g. lactate in default modules) are filled
by the built-in progression engine as a fallback.
