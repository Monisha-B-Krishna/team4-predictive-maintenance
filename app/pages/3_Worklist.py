"""Worklist: what the maintenance team should do. Owner: Jerish."""
import streamlit as st

from components.labels import ACTION_MEANING, reasons_short
from components.loaders import is_mock, load_predictions
from components.ui import ACTION_COLORS, kpi, note, page_header, section, style_actions

page_header("Maintenance", "Worklist", "This week's jobs, most urgent first. Download the list for the shift team.")
preds = load_predictions()
if preds is None:
    st.info("No results yet. Run the pipeline.", icon=":material/info:")
    st.stop()
if is_mock(preds):
    st.warning("Mock data", icon=":material/warning:")

cols = st.columns(3, gap="medium")
for col, action in zip(cols, ["Inspect now", "Schedule in window", "Monitor"]):
    kpi(col, action, f"{int((preds['action'] == action).sum())}", ACTION_MEANING[action], ACTION_COLORS[action])

section("Jobs")
actions = st.segmented_control("Show", ["Inspect now", "Schedule in window", "Monitor"],
                               default=["Inspect now", "Schedule in window"], selection_mode="multi")
work = preds[preds["action"].isin(actions or [])].sort_values(["risk_prob", "pred_rul"], ascending=[False, True])
out = work.assign(Check=work["top_reasons"].map(reasons_short))[
    ["unit_id", "dataset", "action", "maintenance_window", "pred_rul", "risk_prob", "Check"]].rename(columns={
        "unit_id": "Engine", "dataset": "Fleet", "action": "Action", "maintenance_window": "When",
        "pred_rul": "Cycles left", "risk_prob": "Risk", "Check": "Check first"})
st.dataframe(style_actions(out).format({"Cycles left": "{:.0f}", "Risk": "{:.0%}"}), hide_index=True,
             width="stretch", height=460)
st.download_button("Download worklist (CSV)", out.round({"Cycles left": 0, "Risk": 2}).to_csv(index=False),
                   "worklist.csv", "text/csv", icon=":material/download:", type="primary")
note("Every job is a model recommendation. An engineer confirms it before work is scheduled.")
