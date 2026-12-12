"""Evaluation: metrics, baselines, threshold trade-off and error analysis. Owner: Christina.

Input : outputs/val_predictions.parquet (held-out engines, from train.py) + data/curated/features.parquet
Output: outputs/metrics.json, outputs/threshold_curve.csv, outputs/error_analysis.csv, outputs/figures/*.png

Run on its own:  python -m src.models.evaluate
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.common.logger import get_logger
from src.models import baseline
from src.models.train import feature_columns


# ---------- metric functions (plain numpy, unit-tested in tests/test_models.py) ----------
def rul_mae(y, p) -> float:
    return float(np.mean(np.abs(np.asarray(p, float) - np.asarray(y, float))))


def rul_rmse(y, p) -> float:
    return float(np.sqrt(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2)))


def nasa_score(y, p) -> float:
    """PHM08 challenge score: late predictions (pred > true) are punished harder than early ones,
    because predicting failure too late is the dangerous mistake. Lower is better."""
    d = np.asarray(p, float) - np.asarray(y, float)
    return float(np.sum(np.where(d < 0, np.exp(-d / 13) - 1, np.exp(d / 10) - 1)))


def classification_metrics(y, alert) -> dict:
    y, a = np.asarray(y).astype(int), np.asarray(alert).astype(int)
    tp, fp, fn = int(((a == 1) & (y == 1)).sum()), int(((a == 1) & (y == 0)).sum()), int(((a == 0) & (y == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
            "alert_rate": round(float(a.mean()) if len(a) else 0.0, 3)}


def warning_lead_time(df: pd.DataFrame, alert_col: str = "alert") -> pd.DataFrame:
    """Per run-to-failure engine: true RUL at the FIRST alert (= cycles of warning before failure).
    Engines that never alert get NaN (a missed failure)."""
    rows = []
    for uid, g in df.sort_values("cycle").groupby("unit_id"):
        hits = g[g[alert_col] == 1]
        rows.append({"unit_id": uid, "lead_time": float(hits["rul_uncapped"].iloc[0]) if len(hits) else np.nan})
    return pd.DataFrame(rows)


def lead_time_summary(lead: pd.DataFrame, min_warning: int = 10) -> dict:
    lt = lead["lead_time"]
    return {"engines": int(len(lt)), "missed_failures": int(lt.isna().sum()),
            "median_lead_time_cycles": None if lt.isna().all() else float(lt.median()),
            f"warned_at_least_{min_warning}_cycles_pct": round(float((lt >= min_warning).mean() * 100), 1)}


def threshold_curve(y, prob, thresholds=None) -> pd.DataFrame:
    """Missed failures vs unnecessary maintenance: precision/recall/alert rate at each alert threshold."""
    thresholds = thresholds if thresholds is not None else np.round(np.arange(0.1, 0.95, 0.05), 2)
    return pd.DataFrame([{"threshold": t, **classification_metrics(y, np.asarray(prob) >= t)} for t in thresholds])


def error_by_bucket(df: pd.DataFrame) -> pd.DataFrame:
    """Where is the model worst? MAE by dataset and true-RUL band."""
    bands = pd.cut(df["rul"], [-1, 30, 60, 90, 125], labels=["0-30", "31-60", "61-90", "91-125"])
    out = df.assign(rul_band=bands, abs_err=(df["pred_rul"] - df["rul"]).abs(), err=df["pred_rul"] - df["rul"])
    return (out.groupby(["dataset", "rul_band"], observed=True)
            .agg(rows=("abs_err", "size"), mae=("abs_err", "mean"), mean_error=("err", "mean"))
            .round(2).reset_index())


def _figures(val: pd.DataFrame, curve: pd.DataFrame, fig_dir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(val["rul"], val["pred_rul"], s=4, alpha=0.3)
    ax.plot([0, 125], [0, 125], color="black", lw=1)
    ax.set(xlabel="True RUL (cycles, capped at 125)", ylabel="Predicted RUL (cycles)",
           title="Predicted vs true RUL (held-out engines)")
    fig.tight_layout(); fig.savefig(fig_dir / "pred_vs_true.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(curve["threshold"], curve["recall"], label="Recall (failures caught)")
    ax.plot(curve["threshold"], curve["precision"], label="Precision (alerts that were right)")
    ax.plot(curve["threshold"], curve["alert_rate"], label="Alert rate", ls="--")
    ax.set(xlabel="Alert threshold on risk probability", ylabel="Rate", title="Missed failures vs unnecessary maintenance")
    ax.legend(); fig.tight_layout(); fig.savefig(fig_dir / "threshold_tradeoff.png", dpi=150); plt.close(fig)


def run(spark, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p = cfg["paths"]
    preds = pd.read_parquet(p["val_predictions"])
    val = preds[preds["set"] == "validation"].copy()
    test_last = preds[preds["set"] == "official_test"]
    feats = pd.read_parquet(p["features"])
    train = feats[(feats["split"] == "train") & ~feats["unit_id"].isin(val["unit_id"])]  # same engines train.py used
    val_feats = feats[feats["unit_id"].isin(val["unit_id"])].set_index(["unit_id", "cycle"]).loc[
        list(zip(val["unit_id"], val["cycle"]))].reset_index()
    cols = feature_columns(train, cfg["features"]["kept_sensors"])
    threshold = cfg["policy"]["risk_thresholds"]["high"]

    # Model
    val["alert"] = (val["risk_prob"] >= threshold).astype(int)
    model = {"rul_mae": round(rul_mae(val["rul"], val["pred_rul"]), 2),
             "rul_rmse": round(rul_rmse(val["rul"], val["pred_rul"]), 2),
             **classification_metrics(val["fail_within_h"], val["alert"]),
             **lead_time_summary(warning_lead_time(val))}
    # Baselines (same held-out engines)
    mean_pred = baseline.mean_rul_baseline(train, len(val))
    lin_pred = baseline.linear_baseline(train, val_feats, cols)
    thr = baseline.threshold_rule_fit(train)
    val["rule_alert"] = baseline.threshold_rule_alert(val_feats, thr)
    baselines = {
        "mean_rul": {"rul_mae": round(rul_mae(val["rul"], mean_pred), 2), "rul_rmse": round(rul_rmse(val["rul"], mean_pred), 2)},
        "linear_regression": {"rul_mae": round(rul_mae(val["rul"], lin_pred), 2), "rul_rmse": round(rul_rmse(val["rul"], lin_pred), 2)},
        "threshold_rule_s11": {"threshold": round(thr, 3), **classification_metrics(val["fail_within_h"], val["rule_alert"]),
                               **lead_time_summary(warning_lead_time(val, "rule_alert"))},
    }
    metrics = {"model_version": cfg["model"]["version"],
               "alert_threshold": threshold, "horizon_cycles": cfg["labels"]["horizon"],
               "validation_engines": int(val["unit_id"].nunique()),
               "validation": {"model": model, "baselines": baselines}}
    if len(test_last):
        metrics["official_test_last_cycle"] = {
            "engines": int(len(test_last)),
            "model": {"rul_mae": round(rul_mae(test_last["rul"], test_last["pred_rul"]), 2),
                      "rul_rmse": round(rul_rmse(test_last["rul"], test_last["pred_rul"]), 2),
                      "nasa_score": round(nasa_score(test_last["rul"], test_last["pred_rul"]), 1)},
            "mean_rul_baseline": {"rul_rmse": round(rul_rmse(test_last["rul"], np.full(len(test_last), train["rul"].mean())), 2)},
        }

    out = Path(p["metrics"]).parent
    curve = threshold_curve(val["fail_within_h"], val["risk_prob"])
    curve.to_csv(out / "threshold_curve.csv", index=False)
    error_by_bucket(val).to_csv(out / "error_analysis.csv", index=False)
    Path(p["metrics"]).write_text(json.dumps(metrics, indent=2))
    try:
        _figures(val, curve, out / "figures")
    except ImportError:
        logger.warning("evaluate: matplotlib not installed, figures skipped")
    logger.info("evaluate: model %s | baselines %s", model, {k: v.get("rul_rmse", v.get("recall")) for k, v in baselines.items()})
    return {"rul_rmse": model["rul_rmse"], "recall": model["recall"], "precision": model["precision"]}


if __name__ == "__main__":
    from src.common.config import load_config

    cfg = load_config()
    run(None, cfg, get_logger(log_file=cfg["paths"]["log"]))
