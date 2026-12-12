# Runbook

**Owner:** Jerish

## Setup (once)
Needs Python 3.10/3.11, Java 17 or 21, Git. On Windows use WSL (Ubuntu) or set up `winutils.exe` + `HADOOP_HOME`.
```bash
git clone https://github.com/Monisha-B-Krishna/team4-predictive-maintenance.git
cd team4-predictive-maintenance
uv venv --python 3.11 .venv   # or: python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/check_setup.py  # must end with ALL GOOD
python scripts/download_data.py --zip "<path to Kaggle archive.zip>"   # must end with ALL FILES OK
```

## Run
| Task | Command | Time (laptop) |
| --- | --- | --- |
| Full pipeline | `python -m src.pipeline.run_pipeline` | 3–7 min (training is the slow step) |
| Quick check on sample | `python -m src.pipeline.run_pipeline --sample` | ~1 min |
| Only some steps | `python -m src.pipeline.run_pipeline --steps evaluate,predict` | seconds |
| App | `streamlit run app/streamlit_app.py` → open http://localhost:8501 | – |
| Tests | `pytest` | ~2 min |

A successful run ends with `pipeline: finished OK`. Check `outputs/pipeline.log` for row counts per step.

## Common errors and fixes
| Symptom | Cause | Fix |
| --- | --- | --- |
| `JAVA_HOME is not set` / `java not found` | Java missing | Install Java 17 (Temurin), reopen terminal |
| `Constructor SparkSession ... does not exist` | Another Spark install (`SPARK_HOME`) is used | `echo 'unset SPARK_HOME' >> .venv/bin/activate`, re-activate |
| `Connection refused localhost:9000` | Hadoop config points Spark at HDFS | `echo 'unset HADOOP_CONF_DIR HADOOP_HOME YARN_CONF_DIR' >> .venv/bin/activate` (code also forces `file:///`) |
| pip fails building numpy/pandas | Python 3.12+ | Use Python 3.11 (`uv venv --python 3.11 .venv`) |
| `Missing .../train_FD001.txt` | Data not downloaded | Run `scripts/download_data.py --zip ...` |
| App says "No predictions yet" | Pipeline not run | Run the full pipeline |
| A step logs `SKIPPED (not implemented yet)` | That module has no `run()` yet | Expected during development; nothing else breaks |
| Out of memory | Small laptop | Set `spark.driver_memory: 1g` and `model.n_estimators: 80` in `config.yaml` |

## Recovery
- **Bad output / half-written files:** delete `data/validated`, `data/curated`, `outputs/` and rerun. Every step rebuilds from raw.
- **Corrupt raw data:** `scripts/download_data.py` re-extracts from the zip and checks line counts.
- **Bad commit on `main`:** `git revert <commit>` through a pull request. Never force-push shared history.
- **Quarantined rows appear:** open `data/quarantine/` (`pandas.read_parquet`), read the `reason` column, fix the source or widen `config/sensor_ranges.yaml` only with a written reason.

## Failure modes and monitoring
| Failure mode | Detection | Response |
| --- | --- | --- |
| Input file malformed | `bad_field_count` in quarantine; validation check = fail | Re-download; investigate source |
| Sensor drift / new range | `out_of_range` count rises | Review ranges; retrain if behaviour changed |
| Model quality drops | `metrics.json` RMSE / recall worse than last run | Do not deploy; investigate data and features |
| Pipeline step crashes | Non-zero exit + stack trace in `pipeline.log` | Fix, rerun from the failed step with `--steps` |
| Stale predictions | `run_ts` on Fleet / Data Status pages | Rerun pipeline |
