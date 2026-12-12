"""Save a small snapshot of the pipeline results to demo_data/ so the app can run online
(Streamlit Community Cloud) without Spark, the raw data or the model. Owner: Monisha.

    python scripts/make_demo_data.py      # after a full pipeline run; then commit demo_data/
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common.config import load_config  # noqa: E402

cfg = load_config()
P, sensors = cfg["paths"], cfg["features"]["kept_sensors"]
OUT = ROOT / "demo_data"
OUT.mkdir(exist_ok=True)

# 1. Small files copied as they are
for key in ("predictions", "metrics", "data_quality_report"):
    shutil.copy(P[key], OUT / Path(P[key]).name)
for name in ("threshold_curve.csv", "error_analysis.csv"):
    src = Path(P["metrics"]).parent / name
    if src.exists():
        shutil.copy(src, OUT / name)

# 2. Sensor history of the in-service engines only (what Engine detail plots)
cols = ["unit_id", "split", "cycle", "rul"] + sensors + [f"{s}_mean_w10" for s in sensors]
feats = pd.read_parquet(P["features"], columns=cols)
feats[feats["split"] == "test"].drop(columns=["split", "rul"]).to_parquet(OUT / "engine_history.parquet", index=False)

# 3. Healthy-engine levels (mean, std per sensor) for the normal-range band
train = feats[feats["split"] == "train"]
healthy = train[train["rul"] == train["rul"].max()]
(OUT / "healthy_levels.json").write_text(json.dumps(
    {s: [float(healthy[s].mean()), float(healthy[s].std())] for s in sensors}, indent=2))

for f in sorted(OUT.iterdir()):
    print(f"{f.name:30s} {f.stat().st_size / 1e6:6.2f} MB")
