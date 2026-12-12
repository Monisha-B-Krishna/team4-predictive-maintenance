# Engine Health Monitor: Predictive Maintenance with Big Data

**Team 4 · Big Data Analytics Industry Project (Project 4) · MSc Data Science, CHRIST (Deemed to be University)**

**Live app:** https://team4-engine-health.streamlit.app · **Demo video:** [Google Drive](https://drive.google.com/file/d/14E9wMwhMPrH6iQxEg3uxekn1u1EA_OgJ/view?usp=sharing) · **Report:** [`report/Team4_Report.pdf`](report/Team4_Report.pdf)

A maintenance planning manager sees which turbofan engines are closest to failure, why, and what to do this week.
Built on NASA C-MAPSS simulated engine data with a Spark pipeline, random-forest models and a Streamlit dashboard.

## Results (held-out engines never seen in training)

| Measure | Our model | Simple alternative |
| --- | --- | --- |
| Error in predicted cycles left (MAE / RMSE) | **9.9 / 13.8** | 36.4 / 41.7 (guess the average) · 14.8 / 18.1 (linear model) |
| NASA official test set, 200 engines (MAE / RMSE) | **10.7 / 15.3** | 43.0 RMSE (guess the average) |
| Failures caught within 30 cycles (recall) / alerts correct (precision) | **90% / 93%** | 68% / 93% (hand-set sensor rule) |
| Engines that failed with no warning | **0 of 40** | – |
| Median warning before failure | **30.5 cycles** | 20.5 cycles (sensor rule) |

Current fleet (200 in-service engines): **43 Inspect now · 8 Schedule · 149 Monitor**.

## Architecture

NASA text files → **Spark** ingest → **Spark** validation (quarantine) → **Spark** profiling → **Spark** window features + SQL
→ random forest (scikit-learn) → evaluation vs baselines → predictions + action policy → **Streamlit** app.
Diagram and design notes: [`docs/architecture.md`](docs/architecture.md).

```
app/            Streamlit dashboard (Home, Fleet overview, Engine detail, Worklist, Cost scenarios, Data & model status)
config/         config.yaml (paths, windows, model, thresholds) · sensor_ranges.yaml
data/sample/    small real-data sample used by tests (full data is not committed)
demo_data/      results snapshot used by the online app
docs/           proposal, business case, requirements, KPIs, dataset card, model card, architecture, runbook, ...
report/         final report (PDF) and screenshots
scripts/        setup check, data download, demo snapshot, mock outputs
src/            ingestion · quality · features · models · pipeline
tests/          unit, data-quality, evaluation and integration tests (23)
```

## 1. Setup (once)

Needs **Python 3.11**, **Java 17 or 21** and Git. On Windows use **WSL (Ubuntu)**.

```bash
git clone https://github.com/Monisha-B-Krishna/team4-predictive-maintenance.git
cd team4-predictive-maintenance
uv venv --python 3.11 .venv          # or: python3.11 -m venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt   # or: pip install -r requirements.txt
python scripts/check_setup.py        # must print ALL GOOD
```

## 2. Get the data

Download "NASA Turbofan Jet Engine Data Set" from Kaggle (a zip), then:
```bash
python scripts/download_data.py --zip "/path/to/archive.zip"     # must end with ALL FILES OK
```

## 3. Run

```bash
python -m src.pipeline.run_pipeline --sample   # about 1 minute, committed sample
python -m src.pipeline.run_pipeline            # full run: FD001 + FD003, 75,043 readings (3–7 min)
pytest                                         # 23 tests
streamlit run app/streamlit_app.py             # dashboard at http://localhost:8501 (run from the repo root)
```

Pipeline steps: ingest → validate → profile → features → train → evaluate → predict (`--steps` runs a subset).
Logs: console + `outputs/pipeline.log`. Outputs: `outputs/predictions.parquet`, `metrics.json`, `figures/`, `data_quality_report.json`.

## 4. Online app

The live app runs on Streamlit Community Cloud from this repo (`app/streamlit_app.py`, Python 3.11, `app/requirements.txt`).
It reads the committed snapshot in `demo_data/`. To refresh it after a new run: `python scripts/make_demo_data.py`, then commit and push.

## Team and contributions

| Member | Reg. no. | Role | Main files |
| --- | --- | --- | --- |
| Monisha B K (lead) | 2548417 | Architecture, Spark ingestion and features, model training and prediction, pipeline, app, deployment | `src/ingestion`, `src/features`, `src/models/train.py`, `predict.py`, `policy.py`, `src/pipeline`, `app/` |
| Navaneeth Kishor C H | 2548418 | Data download, validation and quarantine, profiling, data-quality tests, dataset card | `scripts/download_data.py`, `src/quality/`, `tests/test_validate.py`, `docs/dataset_card.md` |
| Christina Biju | 2548407 | Baselines, evaluation, threshold trade-off, error analysis, model card | `src/models/baseline.py`, `evaluate.py`, `tests/test_models.py`, `docs/model_card.md` |
| Jerish J P | 2548414 | Dashboard pages, charts, integration test, architecture, runbook | `app/pages/`, `app/components/charts.py`, `tests/test_integration.py`, `docs/runbook.md` |
| Shamritha NA | 2548423 | Proposal, business case, requirements, KPIs, cost scenarios, UAT, responsible use | `docs/proposal.md`, `business_case.md`, `requirements.md`, `kpis.md`, `cost_scenarios.md` |

AI assistance was used and is logged in [`docs/ai_usage_log.md`](docs/ai_usage_log.md).

## Limitations

Simulated engines (one type, two fault modes, one flight condition); risk scores are a ranking, not calibrated odds;
cost figures are illustrative scenarios. Decision support only: it never replaces mandated inspections.

## Troubleshooting

- **"Constructor SparkSession ... does not exist"**: another Spark install is interfering. Run `echo 'unset SPARK_HOME' >> .venv/bin/activate`, then re-activate.
- **"Connection refused localhost:9000"**: Hadoop/HDFS settings are interfering. Run `echo 'unset HADOOP_CONF_DIR HADOOP_HOME YARN_CONF_DIR' >> .venv/bin/activate`, then re-activate.
- **pip fails on Python 3.12+**: create the environment with `uv venv --python 3.11 .venv`.
- More in [`docs/runbook.md`](docs/runbook.md).
