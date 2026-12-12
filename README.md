# Team 4 – Engine Health Monitor (Predictive Maintenance)

Big Data Analytics final project, Project 4. A maintenance planning manager sees which turbofan engines
(NASA C-MAPSS) are closest to failure, why, and what to do next.

**Pipeline:** raw text → validated → Spark features → RUL + risk model → Streamlit dashboard.

| Layer | Folder | Owner |
| --- | --- | --- |
| Ingestion, Spark features, model, pipeline, app skeleton | `src/ingestion`, `src/features`, `src/models/{train,predict,policy}.py`, `src/pipeline`, `app/` | Monisha |
| Download, validation, profiling, dataset card | `scripts/download_data.py`, `src/quality/`, `docs/dataset_card.md` | Navaneeth |
| Baselines, evaluation, error analysis, model card | `src/models/{baseline,evaluate}.py`, `docs/model_card.md` | Christina |
| App pages 2–5, integration test, architecture, runbook | `app/pages/2_*`–`5_*`, `app/components/charts.py` | Jerish |
| Business case, requirements, KPIs, UAT, cost, responsible use | `docs/` | Shamritha |

## 1. Setup (once)

Needs Python 3.10/3.11, Java 17 and Git. On Windows also `winutils.exe` + `HADOOP_HOME`.

```bash
git clone https://github.com/<monisha-username>/team4-predictive-maintenance.git
cd team4-predictive-maintenance
python -m venv .venv
# Mac/Linux: source .venv/bin/activate   |   Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/check_setup.py          # must print ALL GOOD
```

## 2. Get the data

Download "NASA Turbofan Jet Engine Data Set" from Kaggle (zip), then:
```bash
python scripts/download_data.py --zip "/path/to/archive.zip"     # must end with ALL FILES OK
```

## 3. Run

```bash
python -m src.pipeline.run_pipeline --sample          # 1-minute check on the committed real-data sample
python -m src.pipeline.run_pipeline                   # full run: FD001 + FD003 (3–7 min)
streamlit run app/streamlit_app.py                    # app at http://localhost:8501
pytest                                                # unit, data-quality and integration tests
```

Steps: ingest → validate → profile → features → train → evaluate → predict. Logs: console + `outputs/pipeline.log`.
Outputs: `outputs/predictions.parquet`, `outputs/metrics.json`, `outputs/figures/`, `outputs/data_quality_report.json`.

| Part | Owner | Status |
| --- | --- | --- |
| Repo, config, Spark session, ingest, Spark features, train, predict, pipeline, app skeleton + Fleet Overview | Monisha | Done |
| Download script, validation + quarantine, profiling, sensor ranges, data-quality tests, dataset card, data dictionary | Navaneeth | Done |
| Baselines, evaluation, threshold trade-off, error analysis, model tests, model card | Christina | Done |
| Asset Detail, Worklist, Cost Scenarios, Data Status pages, charts, integration test, architecture, runbook | Jerish | Done |
| Proposal, business case, requirements, KPIs, cost scenarios, UAT, responsible use, cost estimate, report | Shamritha | Done |

Docs: `docs/` (start with `business_case.md`, `architecture.md`, `model_card.md`, `runbook.md`).

## 4. How we work

- Never push to `main`. Branch `<name>/<task>` → pull request → review → merge.
- Edit only your own files (`.github/CODEOWNERS`). Contract changes: see `docs/contracts.md`.
- Log AI tool use in `docs/ai_usage_log.md`.
- Data is not committed (see `.gitignore`). `data/sample/` is the only data in Git.
- Values in the app are labelled Observed, Predicted, Simulated or MOCK.

## Troubleshooting
- **"Constructor SparkSession ... does not exist"**: another Spark install is interfering. Run `echo 'unset SPARK_HOME' >> .venv/bin/activate`, then re-activate.
- **"Connection refused localhost:9000"**: Hadoop/HDFS settings are interfering. Run `echo 'unset HADOOP_CONF_DIR HADOOP_HOME YARN_CONF_DIR' >> .venv/bin/activate`, then re-activate.
- On WSL/Ubuntu with Python 3.12+: create the env with `uv venv --python 3.11 .venv`.
