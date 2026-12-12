"""Train the main RUL regressor + failure classifier. Owner: Monisha.

Input : data/curated/features.parquet (train split only)
Output: models/rf_v1.joblib          (both models + the exact feature list)
        outputs/train_report.json    (validation + official-test scores, vs a simple baseline)

Run on its own:  python -m src.models.train
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit

from src.common.logger import get_logger

MODEL_VERSION = "rf_v1"
# Columns that contain (or are computed from) the answer. Giving them to the model = cheating.
LEAKY = {"rul", "rul_uncapped", "fail_within_h", "max_cycle", "cycle_norm"}


def feature_columns(df: pd.DataFrame, sensors: list[str]) -> list[str]:
    """Model inputs: current kept-sensor values + every rolling feature. Never IDs or label columns."""
    rolling = [c for c in df.columns if "_mean_w" in c or "_std_w" in c or "_slope_w" in c]
    cols = sensors + rolling
    assert not LEAKY & set(cols), f"leaky columns in features: {LEAKY & set(cols)}"
    return cols


def rmse(y, p) -> float:
    return float(np.sqrt(mean_squared_error(y, p)))


def run(spark, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p = cfg["paths"]
    df = pd.read_parquet(p["features"])
    train = df[df["split"] == "train"].reset_index(drop=True)
    test = df[df["split"] == "test"].reset_index(drop=True)
    cols = feature_columns(train, cfg["features"]["kept_sensors"])

    # 1. Hold out 20% of ENGINES (not rows) for validation, so no engine is in both sets.
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    tr_idx, va_idx = next(gss.split(train, groups=train["unit_id"]))
    tr, va = train.iloc[tr_idx], train.iloc[va_idx]
    assert not set(tr["unit_id"]) & set(va["unit_id"]), "engine leakage between train and validation"

    reg = RandomForestRegressor(n_estimators=200, max_depth=12, min_samples_leaf=5, n_jobs=-1, random_state=42)
    clf = RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=5, n_jobs=-1,
                                 class_weight="balanced", random_state=42)
    reg.fit(tr[cols], tr["rul"])
    clf.fit(tr[cols], tr["fail_within_h"])

    va_pred = reg.predict(va[cols])
    va_alert = clf.predict(va[cols])
    baseline = np.full(len(va), tr["rul"].mean())  # "always guess the average": the model must beat this
    report = {
        "model_version": MODEL_VERSION,
        "n_train_engines": int(tr["unit_id"].nunique()),
        "n_val_engines": int(va["unit_id"].nunique()),
        "validation": {
            "rul_mae": round(mean_absolute_error(va["rul"], va_pred), 2),
            "rul_rmse": round(rmse(va["rul"], va_pred), 2),
            "baseline_mean_rul_rmse": round(rmse(va["rul"], baseline), 2),
            "fail_precision": round(precision_score(va["fail_within_h"], va_alert), 3),
            "fail_recall": round(recall_score(va["fail_within_h"], va_alert), 3),
        },
    }

    # 2. Official C-MAPSS test: score each test engine at its LAST cycle against RUL_FD00x.txt.
    if len(test) and test["rul"].notna().any():
        last = test.loc[test.groupby("unit_id")["cycle"].idxmax()]
        t_pred = reg.predict(last[cols])
        report["official_test_last_cycle"] = {
            "n_engines": int(len(last)),
            "rul_rmse": round(rmse(last["rul"], t_pred), 2),
            "rul_mae": round(mean_absolute_error(last["rul"], t_pred), 2),
        }

    # 3. Refit on ALL training engines for the final model, then save everything predict.py needs.
    reg.fit(train[cols], train["rul"])
    clf.fit(train[cols], train["fail_within_h"])
    models_dir = Path(p["models_dir"])
    models_dir.mkdir(parents=True, exist_ok=True)
    bundle = {"regressor": reg, "classifier": clf, "feature_columns": cols, "model_version": MODEL_VERSION,
              "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    joblib.dump(bundle, models_dir / f"{MODEL_VERSION}.joblib")

    Path(p["metrics"]).parent.mkdir(parents=True, exist_ok=True)
    (Path(p["metrics"]).parent / "train_report.json").write_text(json.dumps(report, indent=2))
    logger.info("train: %d features, report %s", len(cols), report)
    return {"model": MODEL_VERSION, **report["validation"]}


if __name__ == "__main__":
    from src.common.config import load_config

    cfg = load_config()
    run(None, cfg, get_logger(log_file=cfg["paths"]["log"]))
