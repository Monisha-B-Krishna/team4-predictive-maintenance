"""Fleet overview: every in-service engine ranked by risk. Owner: Monisha."""
import streamlit as st

from components.charts import risk_bar, rul_histogram
from components.labels import reasons_short
from components.loaders import is_mock, load_predictions
from components.ui import ACTION_COLORS, NAVY, kpi, note, page_header, section, style_actions

page_header("Fleet", "Fleet overview", "Every engine in service, most at-risk first. Filter to focus, then open "
            "Engine detail for the evidence.")
preds = load_predictions()
if preds is None:
    st.info("No results yet. Run `python -m src.pipeline.run_pipeline`.", icon=":material/info:")
    st.stop()
if is_mock(preds):
    st.warning("Mock data", icon=":material/warning:")

f1, f2, _ = st.columns([1, 1, 1])
fleets = sorted(preds["dataset"].unique())
chosen = f1.multiselect("Fleet", fleets, default=fleets)
bands = f2.multiselect("Risk level", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
view = preds[preds["dataset"].isin(chosen) & preds["risk_band"].isin(bands)].sort_values(
    ["risk_prob", "pred_rul"], ascending=[False, True])

c1, c2, c3, c4 = st.columns(4, gap="medium")
kpi(c1, "Engines shown", f"{len(view)}", "In service, latest reading", NAVY)
kpi(c2, "Inspect now", f"{int((view['action'] == 'Inspect now').sum())}", "Risk ≥ 60% or < 15 cycles left",
    ACTION_COLORS["Inspect now"])
kpi(c3, "Schedule", f"{int((view['action'] == 'Schedule in window').sum())}", "Risk 30–60%",
    ACTION_COLORS["Schedule in window"])
kpi(c4, "Median cycles left", f"{view['pred_rul'].median():.0f}" if len(view) else "–", "Predicted", NAVY)

section("Engines by risk")
table = view.assign(Why=view["top_reasons"].map(reasons_short))[
    ["unit_id", "dataset", "action", "risk_prob", "pred_rul", "maintenance_window", "cycle", "Why"]].rename(columns={
        "unit_id": "Engine", "dataset": "Fleet", "action": "Action", "risk_prob": "Risk", "pred_rul": "Cycles left",
        "maintenance_window": "Maintenance", "cycle": "Cycles flown", "Why": "Abnormal sensors"})
st.dataframe(style_actions(table).format({"Risk": "{:.0%}", "Cycles left": "{:.0f}"}), hide_index=True,
             width="stretch", height=420)
note("Risk = predicted chance of failure within 30 cycles. Cycles left = predicted flights before failure (125 = healthy). "
     "Cycles flown is observed; all other columns are predicted.")

left, right = st.columns(2, gap="large")
with left:
    section("Highest risk")
    st.plotly_chart(risk_bar(view), width="stretch")
with right:
    section("Remaining life across the fleet")
    st.plotly_chart(rul_histogram(view), width="stretch")
    note("Engines on the left have the fewest cycles left and need attention soonest.")
