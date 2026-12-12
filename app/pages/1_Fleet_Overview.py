"""Fleet Overview: KPI cards + risk-ranked engines. Owner: Monisha."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.loaders import is_mock, load_predictions  # noqa: E402

st.title("Fleet Overview")
preds = load_predictions()
if preds is None:
    st.stop()
if is_mock(preds):
    st.error("MOCK data")

bands = st.multiselect("Risk band", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
view = preds[preds["risk_band"].isin(bands)].sort_values("risk_prob", ascending=False)

c1, c2, c3 = st.columns(3)
c1.metric("Engines at high risk (predicted)", int((preds["risk_band"] == "High").sum()))
c2.metric("Inspect now (predicted)", int((preds["action"] == "Inspect now").sum()))
c3.metric("Median predicted RUL (cycles)", f"{preds['pred_rul'].median():.0f}")

st.dataframe(
    view[["unit_id", "risk_band", "risk_prob", "pred_rul", "action", "maintenance_window", "top_reasons"]],
    use_container_width=True, hide_index=True,
)
st.caption("All values on this page are model predictions, not observed failures.")
