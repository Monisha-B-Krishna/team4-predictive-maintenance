"""Score each in-service engine's latest cycle -> outputs/predictions.parquet (contract C4). Owner: Monisha.

Which engines are "the fleet"? The NASA *test* engines: they stop part-way through their life,
exactly like engines still in service. (Train engines ran to failure: they are history.)

Run on its own:  python -m src.models.predict
"""
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.common.logger import get_logger
from src.models.policy import decide_action


def healthy_levels(train: pd.DataFrame, sensors: list[str]) -> dict:
    """Mean/std of each sensor while engines are still healthy (RUL at the cap)."""
    healthy = train[train["rul"] == train["rul"].max()]
    return {s: (float(healthy[s].mean()), float(healthy[s].std() or 1e-9)) for s in sensors}


def top_reasons(row: pd.Series, stats: dict, w: int, k: int = 3) -> str:
    """The k sensors whose recent level (rolling mean over w cycles) is furthest from healthy, in std devs."""
    z = {s: (row[f"{s}_mean_w{w}"] - m) / sd for s, (m, sd) in stats.items()}
    top = sorted(z.items(), key=lambda kv: -abs(kv[1]))[:k]
    return ", ".join(f"{s} {'high' if v > 0 else 'low'} ({abs(v):.1f} sd)" for s, v in top)


def maintenance_window(pred_rul: float, buffer: int) -> str:
    latest = int(max(np.floor(pred_rul) - buffer, 0))
    if latest == 0:
        return "now"
    return f"within {latest} cycle" + ("" if latest == 1 else "s")


def run(spark, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p, pol = cfg["paths"], cfg["policy"]
    bundle = joblib.load(Path(p["models_dir"]) / f"{cfg['model']['version']}.joblib")
    cols = bundle["feature_columns"]

    df = pd.read_parquet(p["features"])
    sensors = cfg["features"]["kept_sensors"]
    stats = healthy_levels(df[df["split"] == "train"], sensors)
    level_w = sorted(cfg["features"]["windows"])[len(cfg["features"]["windows"]) // 2]  # middle window (10)
    fleet = df[df["split"] == "test"]
    if fleet.empty:  # e.g. a sample with no test files: fall back to the latest cycle of every engine
        fleet = df
    latest = fleet.loc[fleet.groupby("unit_id")["cycle"].idxmax()].copy()

    latest["pred_rul"] = bundle["regressor"].predict(latest[cols]).round(1)
    latest["risk_prob"] = bundle["classifier"].predict_proba(latest[cols])[:, 1].round(3)
    decided = [decide_action(r, q, cfg) for r, q in zip(latest["risk_prob"], latest["pred_rul"])]
    latest["risk_band"] = [d[0] for d in decided]
    latest["action"] = [d[1] for d in decided]
    latest["maintenance_window"] = [maintenance_window(q, pol["schedule_buffer_cycles"]) for q in latest["pred_rul"]]
    latest["top_reasons"] = [top_reasons(r, stats, level_w)
                             for _, r in latest.iterrows()]
    latest["model_version"] = bundle["model_version"]
    latest["run_ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    latest["value_type"] = "prediction"

    out = latest[["unit_id", "dataset", "cycle", "pred_rul", "risk_prob", "risk_band", "action",
                  "maintenance_window", "top_reasons", "model_version", "run_ts", "value_type"]]
    out = out.sort_values(["risk_prob", "pred_rul"], ascending=[False, True])
    Path(p["predictions"]).parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(p["predictions"], index=False)
    counts = out["action"].value_counts().to_dict()
    logger.info("predict: scored %d engines -> %s", len(out), counts)
    return {"engines": len(out), **counts}


if __name__ == "__main__":
    from src.common.config import load_config

    cfg = load_config()
    run(None, cfg, get_logger(log_file=cfg["paths"]["log"]))
