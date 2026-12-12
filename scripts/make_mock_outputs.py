"""Write FAKE output files with the exact contract columns, so the app and evaluation
code can be built before the real model exists. Owner: Monisha.

    python scripts/make_mock_outputs.py           # writes only files that don't exist yet
    python scripts/make_mock_outputs.py --force   # overwrite (careful: replaces real outputs)

Every mock row has model_version = "MOCK" so nobody mistakes it for real results.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.common.config import load_config  # noqa: E402
from src.models.policy import decide_action  # noqa: E402

cfg = load_config()
P = cfg["paths"]
SENSORS = cfg["features"]["kept_sensors"]
TW = max(cfg["features"]["windows"])
rng = np.random.default_rng(7)


def write_parquet(df, path, force):
    path = Path(path)
    if path.exists() and not force:
        print(f"skip {path} (exists; use --force to overwrite)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_dir():  # a real Spark output is a folder
        import shutil
        shutil.rmtree(path)
    df.to_parquet(path, index=False)
    print(f"wrote {path} ({len(df)} rows, MOCK)")


def main(force):
    units = [f"FD001_train_{i}" for i in range(1, 21)]
    last_cycle = rng.integers(120, 360, len(units))

    summary = pd.DataFrame({"unit_id": units, "dataset": "FD001", "split": "train",
                            "last_cycle": last_cycle, "n_readings": last_cycle})
    for s in SENSORS:
        summary[s] = rng.normal(500, 20, len(units)).round(3)
        summary[f"{s}_slope_w{TW}"] = rng.normal(0.02, 0.01, len(units)).round(5)
    write_parquet(summary, P["asset_summary"], force)

    pred_rul = rng.uniform(2, 125, len(units)).round(1)
    risk = np.clip(1 - pred_rul / 125 + rng.normal(0, 0.08, len(units)), 0, 1).round(3)
    bands, actions = zip(*[decide_action(r, p, cfg) for r, p in zip(risk, pred_rul)])
    preds = pd.DataFrame({
        "unit_id": units, "cycle": last_cycle, "pred_rul": pred_rul, "risk_prob": risk,
        "risk_band": bands, "action": actions,
        "maintenance_window": [f"in next {max(int(p) - 10, 0)}-{int(p)} cycles" for p in pred_rul],
        "top_reasons": [", ".join(rng.choice(SENSORS, 3, replace=False)) for _ in units],
        "model_version": "MOCK", "run_ts": pd.Timestamp.now(tz="UTC").isoformat(), "value_type": "prediction",
    })
    write_parquet(preds, P["predictions"], force)

    for path, obj in [
        (P["metrics"], {"model_version": "MOCK",
                        "baseline_mean_rul": {"mae": 45.0, "rmse": 52.0},
                        "model": {"mae": 18.0, "rmse": 24.0, "precision": 0.8, "recall": 0.85,
                                  "warning_lead_time_median": 22, "alert_rate": 0.12}}),
        (P["data_quality_report"], {"model_version": "MOCK", "rows_in": 20631, "rows_validated": 20631,
                                    "rows_quarantined": 0, "checks": {"schema": "pass", "duplicates": "pass",
                                                                      "ranges": "pass", "missing_cycles": "pass"}}),
    ]:
        if Path(path).exists() and not force:
            print(f"skip {path} (exists)")
            continue
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(obj, indent=2))
        print(f"wrote {path} (MOCK)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    main(ap.parse_args().force)
