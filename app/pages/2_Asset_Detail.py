"""Asset Detail: one engine's predicted state, reasons and sensor history. Owner: Jerish."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.charts import sensor_trend  # noqa: E402
from components.loaders import CFG, is_mock, load_engine_history, load_predictions  # noqa: E402

st.set_page_config(page_title="Asset Detail", layout="wide")
st.title("Asset Detail")
preds = load_predictions()
if preds is None or is_mock(preds):
    st.warning("Needs real predictions: run `python -m src.pipeline.run_pipeline` first.")
    st.stop()

ranked = preds.sort_values(["risk_prob", "pred_rul"], ascending=[False, True])
unit = st.selectbox("Engine (highest risk first)", ranked["unit_id"].tolist())
row = ranked.set_index("unit_id").loc[unit]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Cycles flown (observed)", int(row["cycle"]))
c2.metric("Predicted RUL (cycles)", f"{row['pred_rul']:.0f}")
c3.metric("Risk of failure ≤30 cycles (predicted)", f"{row['risk_prob']:.0%}")
c4.metric("Recommended action", row["action"])
st.info(f"**Maintenance window:** {row['maintenance_window']}  ·  **Why:** {row['top_reasons']}")

reason_sensors = [r.split()[0] for r in row["top_reasons"].split(", ")]
kept = CFG["features"]["kept_sensors"]
chosen = st.multiselect("Sensors to plot", kept, default=[s for s in reason_sensors if s in kept][:3])
if chosen:
    cols = tuple(chosen) + tuple(f"{s}_mean_w10" for s in chosen)
    st.plotly_chart(sensor_trend(load_engine_history(unit, cols), chosen), use_container_width=True)
st.caption("Sensor readings are observed. RUL, risk, action and window are model predictions "
           f"({row['model_version']}). 'sd' = standard deviations away from a healthy engine's level.")
