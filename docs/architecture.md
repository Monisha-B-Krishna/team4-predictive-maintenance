# Architecture

**Owner:** Jerish

## Diagram

```mermaid
flowchart LR
    A[NASA C-MAPSS text files<br/>train / test / RUL] -->|download_data.py| B[(data/raw/CMAPSSData)]
    B -->|ingest.py · Spark| C[(raw/readings.parquet)]
    C -->|validate.py · Spark<br/>schema, nulls, duplicates, ranges, gaps| D[(validated/)]
    C -.bad rows + reason.-> Q[(quarantine/)]
    D -->|profile.py · Spark| DQ[data_quality_report.json]
    D -->|build_features.py · Spark windows + SQL| E[(curated/features.parquet<br/>curated/asset_summary.parquet)]
    E -->|train.py · scikit-learn| M[(models/rf_v1.joblib)]
    M --> V[val_predictions.parquet]
    V -->|evaluate.py| K[metrics.json · threshold_curve.csv<br/>error_analysis.csv · figures]
    M -->|predict.py + policy.py| P[(outputs/predictions.parquet)]
    P --> UI[Streamlit app<br/>Fleet · Asset · Worklist · Cost · Data Status]
    K --> UI
    DQ --> UI
```

`run_pipeline.py` runs every arrow in order (ingest → validate → profile → features → train → evaluate → predict), logs each step to `outputs/pipeline.log`, and stops with a non-zero exit code at the first failure.

## Components
| Layer | Technology | Files | Notes |
| --- | --- | --- | --- |
| Ingestion | PySpark | `src/ingestion/ingest.py` | Explicit 26-column schema; malformed lines kept for validation |
| Validation | PySpark | `src/quality/validate.py` | Bad rows quarantined with a reason, never silently dropped |
| Profiling | PySpark | `src/quality/profile.py` | Per-column stats; finds near-constant sensors |
| Feature engineering | PySpark window functions + Spark SQL | `src/features/build_features.py` | `Window.partitionBy("unit_id").orderBy("cycle")`: 126 rolling features in one pass |
| Storage | Parquet on local disk, partitioned by dataset | `data/` | Raw is never changed; each layer rewritten on rerun (idempotent) |
| ML | scikit-learn random forests | `src/models/` | Engine-level split; baselines; threshold policy |
| App | Streamlit + Plotly | `app/` | Reads only output files: the UI never recomputes models |
| Tests | pytest | `tests/` | Unit, data-quality, integration |

## Data flow and layers
1. **Raw**: exact copy of NASA files, plus typed Parquet (`data/raw`).
2. **Validated**: only rows that passed every check (`data/validated`); failures in `data/quarantine`.
3. **Curated**: model-ready features and one-row-per-engine summary (`data/curated`).
4. **Serving**: predictions, metrics and reports (`outputs/`) read by the app.

## Why this design
- **Spark for the heavy, repeatable part.** Rolling windows over every engine and cycle are what Spark does well, and the same code scales from 75k rows on a laptop to a cluster by changing `spark.master`.
- **pandas + scikit-learn for modelling.** 75k rows × 140 features fits in memory easily. Spark MLlib would add complexity without benefit at this size (see roadmap).
- **Files as contracts** (`docs/contracts.md`) let each team member build their layer independently.
