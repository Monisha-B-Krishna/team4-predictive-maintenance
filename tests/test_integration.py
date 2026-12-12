"""Integration test: pipeline on the committed sample -> outputs the app reads. Owner: Jerish.

Runs in a subprocess with a temporary config, so it never touches real outputs and never
stops the Spark session that the other tests share.
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]

C3_COLS = {"unit_id", "dataset", "split", "last_cycle", "n_readings"}
C4_COLS = {"unit_id", "cycle", "pred_rul", "risk_prob", "risk_band", "action", "maintenance_window",
           "top_reasons", "model_version", "run_ts", "value_type"}


def test_pipeline_end_to_end_on_sample(tmp_path):
    cfg = yaml.safe_load((ROOT / "config" / "config.yaml").read_text())
    for key, rel in cfg["paths"].items():
        if key not in ("raw_input", "sample_input", "sensor_ranges"):   # inputs stay, outputs go to tmp
            cfg["paths"][key] = str(tmp_path / rel)
    cfg["paths"]["sample_input"] = str(ROOT / cfg["paths"]["sample_input"])
    cfg["paths"]["sensor_ranges"] = str(ROOT / cfg["paths"]["sensor_ranges"])
    cfg["model"]["n_estimators"] = 20                                  # keep the test quick
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml.safe_dump(cfg))

    r = subprocess.run([sys.executable, "-m", "src.pipeline.run_pipeline", "--sample", "--config", str(cfg_file)],
                       cwd=ROOT, capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-3000:]
    assert "finished OK" in r.stderr + r.stdout

    p = {k: Path(v) for k, v in cfg["paths"].items()}
    summary, preds = pd.read_parquet(p["asset_summary"]), pd.read_parquet(p["predictions"])
    assert C3_COLS <= set(summary.columns)
    assert C4_COLS <= set(preds.columns)
    assert len(preds) > 0 and preds["risk_prob"].between(0, 1).all()
    assert set(preds["action"]) <= {"Inspect now", "Schedule in window", "Monitor"}
    metrics = json.loads(p["metrics"].read_text())
    assert {"validation", "alert_threshold"} <= set(metrics)
    dq = json.loads(p["data_quality_report"].read_text())
    assert dq["rows_validated"] + dq["rows_quarantined"] == dq["rows_in"]
