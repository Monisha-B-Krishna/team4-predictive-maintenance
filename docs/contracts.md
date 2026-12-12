# Data contracts

**Owner:** Monisha. Change a column only through a PR labelled `contract-change`, approved by everyone who reads that file.

| File | Written by | Read by | Key columns |
| --- | --- | --- | --- |
| `data/raw/readings.parquet` | ingest.py | validate.py | dataset, unit_id, unit, cycle, split, n_fields, op_setting_1..3, s1..s21 |
| `data/validated/readings.parquet` | validate.py | build_features.py | same as raw, minus n_fields |
| `data/curated/features.parquet` | build_features.py | train.py, baseline.py, evaluate.py | keys + rul, rul_uncapped, fail_within_h, cycle_norm, max_cycle, s{k}_{mean,std,slope}_w{N} |
| `data/curated/asset_summary.parquet` | build_features.py | app | unit_id, dataset, split, last_cycle, n_readings, latest s{k}, s{k}_slope_w20 |
| `outputs/predictions.parquet` | predict.py | app | unit_id, cycle, pred_rul, risk_prob, risk_band, action, maintenance_window, top_reasons, model_version, run_ts, value_type |
| `outputs/metrics.json` | evaluate.py | app, report | baseline + model metrics |
| `outputs/data_quality_report.json` | profile.py / validate.py | app | rows_in, rows_validated, rows_quarantined, checks |

`unit_id` = `<dataset>_<split>_<unit>`, e.g. `FD001_train_7`, because train and test unit numbers both start at 1.
Never use `cycle_norm`, `max_cycle`, `rul`, `rul_uncapped` as model inputs: they leak the answer.
