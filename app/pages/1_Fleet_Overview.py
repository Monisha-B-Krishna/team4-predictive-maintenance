"""Fleet Overview: KPI cards + risk-ranked engines. Owner: Monisha."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.loaders import is_mock, load_predictions  # noqa: E402

st.set_page_config(page_title="Fleet Overview", layout="wide")
st.title("Fleet Overview")
st.caption("In-service engines ranked by predicted failure risk. Which ones should be inspected first?")
preds = load_predictions()
if preds is None:
    st.warning("No predictions yet. Run `python -m src.pipeline.run_pipeline`.")
    st.stop()
if is_mock(preds):
    st.error("MOCK data: fake numbers for building the app, not real predictions.")

f1, f2 = st.columns(2)
datasets = f1.multiselect("Fleet (dataset)", sorted(preds["dataset"].unique()), default=sorted(preds["dataset"].unique()))
bands = f2.multiselect("Risk band", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
view = preds[preds["dataset"].isin(datasets) & preds["risk_band"].isin(bands)]
view = view.sort_values(["risk_prob", "pred_rul"], ascending=[False, True])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Engines in view", len(view))
c2.metric("High risk (predicted)", int((view["risk_band"] == "High").sum()))
c3.metric("Alert rate (predicted)", f"{(view['action'] == 'Inspect now').mean():.0%}" if len(view) else "-")
c4.metric("Median predicted RUL (cycles)", f"{view['pred_rul'].median():.0f}" if len(view) else "-")

st.dataframe(
    view[["unit_id", "dataset", "cycle", "risk_band", "risk_prob", "pred_rul", "action", "maintenance_window",
          "top_reasons"]],
    use_container_width=True, hide_index=True,
    column_config={"risk_prob": st.column_config.ProgressColumn("Risk (prob. fail ≤30 cycles)", min_value=0, max_value=1),
                   "pred_rul": st.column_config.NumberColumn("Predicted RUL (cycles)", format="%.0f"),
                   "cycle": "Cycles flown (observed)"},
)
st.caption("Cycles flown are observed. Risk, RUL, action and window are model predictions (model "
           f"{preds['model_version'].iloc[0]}, run {preds['run_ts'].iloc[0]}). Predictions support a human "
           "decision; they never replace mandated inspections.")
