"""Data Status: pipeline health, data quality, model quality and limitations. Owner: Jerish."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.charts import threshold_tradeoff  # noqa: E402
from components.loaders import CFG, load_json, load_output_csv, load_predictions  # noqa: E402

st.set_page_config(page_title="Data Status", layout="wide")
st.title("Data & model status")

dq, metrics, preds = load_json("data_quality_report"), load_json("metrics"), load_predictions()

st.subheader("Data quality (observed)")
if dq:
    c1, c2, c3 = st.columns(3)
    c1.metric("Rows read", f"{dq.get('rows_in', 0):,}")
    c2.metric("Rows validated", f"{dq.get('rows_validated', 0):,}")
    c3.metric("Rows quarantined", f"{dq.get('rows_quarantined', 0):,}")
    st.table(pd.DataFrame(dq.get("checks", {}).items(), columns=["Check", "Result"]))
    st.write(f"Engines per dataset: {dq.get('engines', {})}. Near-constant sensors left out: "
             f"{', '.join(dq.get('near_constant_sensors', [])) or '-'}")
else:
    st.info("No data quality report yet (outputs/data_quality_report.json).")

st.subheader("Model quality (held-out engines)")
if metrics:
    v = metrics["validation"]
    rows = [{"Model": "Random forest (ours)", "RUL MAE": v["model"]["rul_mae"], "RUL RMSE": v["model"]["rul_rmse"]}]
    for name, b in v["baselines"].items():
        if "rul_rmse" in b:
            rows.append({"Model": f"Baseline: {name}", "RUL MAE": b["rul_mae"], "RUL RMSE": b["rul_rmse"]})
    st.table(pd.DataFrame(rows))
    m = v["model"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Failure recall", m["recall"])
    c2.metric("Failure precision", m["precision"])
    c3.metric("Median warning lead time (cycles)", m.get("median_lead_time_cycles"))
    c4.metric("Missed failures", m.get("missed_failures"))
    if "official_test_last_cycle" in metrics:
        t = metrics["official_test_last_cycle"]["model"]
        st.write(f"Official NASA test engines: RUL RMSE **{t['rul_rmse']}**, MAE **{t['rul_mae']}** cycles.")
    curve = load_output_csv("threshold_curve.csv")
    if curve is not None:
        st.plotly_chart(threshold_tradeoff(curve, metrics.get("alert_threshold")), use_container_width=True)
else:
    st.info("No metrics yet (outputs/metrics.json).")

if preds is not None:
    st.write(f"Predictions: {len(preds)} engines, model `{preds['model_version'].iloc[0]}`, run {preds['run_ts'].iloc[0]}.")

st.subheader("Limitations")
st.markdown(f"""
- Trained and tested on **simulated** NASA engines ({', '.join(CFG['datasets'])}), one engine type, two fault modes.
- RUL above {CFG['labels']['rul_cap']} cycles is treated as healthy (capped), so long-range estimates are rough.
- Risk probabilities rank engines; they are not calibrated odds.
- Labels on every page: **observed** = sensor data, **predicted** = model output, **simulated** = cost scenarios.
- The tool supports engineers; it never replaces mandated inspections.
""")
