"""Train the main RUL regressor + failure classifier. Owner: Monisha.

Input : data/curated/features.parquet (train split only)
Output: models/<version>.joblib            (both models + the exact feature list + healthy-trend stats)
        outputs/train_report.json          (quick scores vs a simple baseline)
        outputs/val_predictions.parquet    (held-out predictions, used by Christina's evaluate.py)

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


def make_models(mcfg: dict):
    common = dict(n_estimators=mcfg["n_estimators"], max_depth=mcfg["max_depth"],
                  min_samples_leaf=mcfg["min_samples_leaf"], max_features=mcfg["max_features"],
                  n_jobs=-1, random_state=mcfg["random_state"])
    return RandomForestRegressor(**common), RandomForestClassifier(class_weight="balanced", **common)


def healthy_trend_stats(train: pd.DataFrame, sensors: list[str], w: int) -> dict:
    """Mean/std of each sensor's slope while engines are still healthy (RUL at the cap).
    predict.py uses these to say which sensors are trending abnormally ("top reasons")."""
    healthy = train[train["rul"] == train["rul"].max()]
    return {s: (float(healthy[f"{s}_slope_w{w}"].mean()), float(healthy[f"{s}_slope_w{w}"].std() or 1e-9))
            for s in sensors}


def run(spark, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p, mcfg = cfg["paths"], cfg["model"]
    sensors = cfg["features"]["kept_sensors"]
    version = mcfg["version"]
    df = pd.read_parquet(p["features"])
    train = df[df["split"] == "train"].reset_index(drop=True)
    test = df[df["split"] == "test"].reset_index(drop=True)
    cols = feature_columns(train, sensors)

    # 1. Hold out 20% of ENGINES (not rows) for validation, so no engine is in both sets.
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=mcfg["random_state"])
    tr_idx, va_idx = next(gss.split(train, groups=train["unit_id"]))
    tr, va = train.iloc[tr_idx], train.iloc[va_idx].copy()
    assert not set(tr["unit_id"]) & set(va["unit_id"]), "engine leakage between train and validation"

    reg, clf = make_models(mcfg)
    reg.fit(tr[cols], tr["rul"])
    clf.fit(tr[cols], tr["fail_within_h"])
    va["pred_rul"] = reg.predict(va[cols])
    va["risk_prob"] = clf.predict_proba(va[cols])[:, 1]
    va["set"] = "validation"
    baseline = np.full(len(va), tr["rul"].mean())  # "always guess the average": the model must beat this
    report = {
        "model_version": version,
        "datasets": cfg["datasets"],
        "n_features": len(cols),
        "n_train_engines": int(tr["unit_id"].nunique()),
        "n_val_engines": int(va["unit_id"].nunique()),
        "validation": {
            "rul_mae": round(mean_absolute_error(va["rul"], va["pred_rul"]), 2),
            "rul_rmse": round(rmse(va["rul"], va["pred_rul"]), 2),
            "baseline_mean_rul_rmse": round(rmse(va["rul"], baseline), 2),
            "fail_precision": round(precision_score(va["fail_within_h"], va["risk_prob"] >= 0.5), 3),
            "fail_recall": round(recall_score(va["fail_within_h"], va["risk_prob"] >= 0.5), 3),
        },
    }
    keep = ["unit_id", "dataset", "cycle", "rul", "rul_uncapped", "fail_within_h", "pred_rul", "risk_prob", "set"]
    outputs = [va[keep]]

    # 2. Official C-MAPSS test: score each test engine at its LAST cycle against RUL_FD00x.txt.
    #    (Scored with the 80%-engine model, so these engines were never seen in training.)
    if len(test) and test["rul"].notna().any():
        last = test.loc[test.groupby("unit_id")["cycle"].idxmax()].copy()
        last["pred_rul"] = reg.predict(last[cols])
        last["risk_prob"] = clf.predict_proba(last[cols])[:, 1]
        last["set"] = "official_test"
        report["official_test_last_cycle"] = {
            "n_engines": int(len(last)),
            "rul_rmse": round(rmse(last["rul"], last["pred_rul"]), 2),
            "rul_mae": round(mean_absolute_error(last["rul"], last["pred_rul"]), 2),
        }
        outputs.append(last[keep])
    Path(p["val_predictions"]).parent.mkdir(parents=True, exist_ok=True)
    pd.concat(outputs).to_parquet(p["val_predictions"], index=False)

    # 3. Refit on ALL training engines for the final model, then save everything predict.py needs.
    reg.fit(train[cols], train["rul"])
    clf.fit(train[cols], train["fail_within_h"])
    trend_w = max(cfg["features"]["windows"])
    bundle = {
        "regressor": reg, "classifier": clf, "feature_columns": cols, "model_version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "healthy_trend_stats": healthy_trend_stats(train, sensors, trend_w), "trend_window": trend_w,
        "feature_importance": dict(sorted(zip(cols, reg.feature_importances_.round(4).tolist()),
                                          key=lambda kv: -kv[1])[:15]),
    }
    Path(p["models_dir"]).mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, Path(p["models_dir"]) / f"{version}.joblib", compress=3)
    (Path(p["metrics"]).parent / "train_report.json").write_text(json.dumps(report, indent=2))
    logger.info("train: %d features, report %s", len(cols), report)
    return {"model": version, **report["validation"]}


if __name__ == "__main__":
    from src.common.config import load_config

    cfg = load_config()
    run(None, cfg, get_logger(log_file=cfg["paths"]["log"]))
