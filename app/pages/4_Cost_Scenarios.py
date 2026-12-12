"""Cost scenarios: reactive vs fixed-interval vs predictive maintenance. Owner: Jerish.
Formulas and default assumptions: docs/cost_scenarios.md (Shamritha). Everything here is SIMULATED."""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components.loaders import load_json  # noqa: E402

st.set_page_config(page_title="Cost Scenarios", layout="wide")
st.title("Cost scenarios (SIMULATED)")
st.warning("Illustrative assumptions, not real airline costs. Change the sliders to test your own.")

metrics = load_json("metrics") or {}
model = metrics.get("validation", {}).get("model", {})
default_recall = float(model.get("recall", 0.9))

with st.sidebar:
    st.header("Assumptions")
    engines = st.slider("Engines reaching end of life this year", 10, 500, 100, 10)
    c_fail = st.slider("Cost of an unplanned failure ($k)", 100, 3000, 1000, 50)
    c_plan = st.slider("Cost of a planned shop visit ($k)", 50, 1500, 350, 25)
    c_insp = st.slider("Cost of one inspection ($k)", 1, 50, 10, 1)
    d_fail = st.slider("Downtime per unplanned failure (days)", 1, 60, 20)
    d_plan = st.slider("Downtime per planned visit (days)", 1, 30, 5)
    recall = st.slider("Model recall (share of failures caught early)", 0.5, 1.0, round(default_recall, 2), 0.01,
                       help="Default comes from outputs/metrics.json (validation).")
    false_alarms = st.slider("Extra inspections per engine from false alarms", 0.0, 5.0, 1.0, 0.1)
    wasted_life = st.slider("Fixed-interval: share of useful life thrown away", 0.0, 0.5, 0.2, 0.05)

reactive = {"cost": engines * c_fail, "downtime": engines * d_fail}
fixed = {"cost": engines * c_plan / (1 - wasted_life), "downtime": engines * d_plan / (1 - wasted_life)}
caught, missed = engines * recall, engines * (1 - recall)
predictive = {"cost": caught * c_plan + missed * c_fail + engines * false_alarms * c_insp,
              "downtime": caught * d_plan + missed * d_fail}

table = pd.DataFrame([
    {"Strategy": "Reactive (run to failure)", "Cost ($k)": reactive["cost"], "Downtime (days)": reactive["downtime"]},
    {"Strategy": "Fixed-interval preventive", "Cost ($k)": fixed["cost"], "Downtime (days)": fixed["downtime"]},
    {"Strategy": "Predictive (this model)", "Cost ($k)": predictive["cost"], "Downtime (days)": predictive["downtime"]},
]).round(0)

c1, c2 = st.columns(2)
c1.metric("Simulated saving vs reactive ($k)", f"{reactive['cost'] - predictive['cost']:,.0f}")
c2.metric("Simulated downtime avoided vs reactive (days)", f"{reactive['downtime'] - predictive['downtime']:,.0f}")
st.dataframe(table, hide_index=True, use_container_width=True)
st.plotly_chart(px.bar(table, x="Strategy", y="Cost ($k)", title="Simulated yearly cost by strategy"),
                use_container_width=True)
st.caption("Formulas: reactive = engines × failure cost. Fixed-interval = engines × planned cost ÷ (1 − wasted life). "
           "Predictive = caught × planned + missed × failure + engines × false alarms × inspection. "
           "No ROI claim is made: these are scenarios under stated assumptions.")
