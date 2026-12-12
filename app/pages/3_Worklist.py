"""Worklist: what the maintenance team should do this week. Owner: Jerish."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.charts import risk_bar  # noqa: E402
from components.loaders import is_mock, load_predictions  # noqa: E402

st.set_page_config(page_title="Worklist", layout="wide")
st.title("Maintenance worklist")
preds = load_predictions()
if preds is None:
    st.warning("No predictions yet. Run the pipeline.")
    st.stop()
if is_mock(preds):
    st.error("MOCK data")

actions = st.multiselect("Show actions", ["Inspect now", "Schedule in window", "Monitor"],
                         default=["Inspect now", "Schedule in window"])
work = preds[preds["action"].isin(actions)].sort_values(["risk_prob", "pred_rul"], ascending=[False, True])

c1, c2, c3 = st.columns(3)
c1.metric("Inspect now", int((preds["action"] == "Inspect now").sum()))
c2.metric("Schedule in window", int((preds["action"] == "Schedule in window").sum()))
c3.metric("Monitor", int((preds["action"] == "Monitor").sum()))

st.dataframe(work[["unit_id", "dataset", "action", "maintenance_window", "pred_rul", "risk_prob", "top_reasons"]],
             use_container_width=True, hide_index=True)
st.download_button("Download worklist (CSV)", work.to_csv(index=False), "worklist.csv", "text/csv")
st.plotly_chart(risk_bar(preds), use_container_width=True)
st.caption("All actions are model recommendations (predicted). An engineer confirms each one before work is scheduled.")
