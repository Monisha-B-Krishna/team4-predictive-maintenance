# Compute and cost estimate

**Owner:** Shamritha

## This project (laptop)
| Item | Size / time |
| --- | --- |
| Raw text (all 4 subsets) | about 45 MB; FD001+FD003 about 16 MB |
| Parquet (raw + validated + curated) | under 100 MB (columnar, compressed) |
| Model file | about 10–35 MB |
| Full pipeline run | 3–7 min on a 4–8 core laptop (training is about 70%) |
| Money cost | **$0**: open-source stack, local machine, public data |

## At scale (illustrative)
A real fleet of 2,000 engines, about 4 flights a day and 30 snapshots per flight, gives about 240k rows a day or about 90M rows a year.
- The same Spark code runs on a small cluster (e.g. 3–5 worker nodes) by changing `spark.master`. A daily batch of this size takes minutes.
- Storage of a few GB a year in Parquet on object storage costs a few dollars a month.
- Cloud compute for a daily batch job is roughly the price of a few node-hours a day. Exact figures depend on provider and region, so we give no number.
- Model training at this size would move to Spark MLlib or distributed gradient boosting.

## Roadmap
1. Handle six operating conditions (FD002/FD004) with per-condition normalisation.
2. Gradient boosting / LSTM comparison; probability calibration.
3. Simulated streaming: replay test engines cycle by cycle and update risk live.
4. Scheduled daily runs with drift monitoring on `metrics.json` and quarantine counts.
5. Docker image for one-command setup.
