"""Cost scenarios: reactive vs fixed-interval vs predictive maintenance. Owner: Jerish.
Formulas and default assumptions: docs/cost_scenarios.md (Shamritha). Everything here is SIMULATED."""
import pandas as pd
import streamlit as st

from components.charts import cost_bars
from components.loaders import load_json
from components.ui import JADE, MAUVE, NAVY, kpi, note, page_header, section

page_header("Simulated", "Cost scenarios", "What would predictive maintenance change over a year? Compare three "
            "strategies under assumptions you control. Illustrative figures, not real airline costs.")

model = (load_json("metrics") or {}).get("validation", {}).get("model", {})
with st.expander("Assumptions", icon=":material/tune:", expanded=True):
    a, b, c = st.columns(3, gap="large")
    engines = a.slider("Engines reaching end of life per year", 10, 500, 100, 10)
    c_fail = a.slider("Unplanned failure cost ($k)", 100, 3000, 1000, 50)
    c_plan = a.slider("Planned shop visit cost ($k)", 50, 1500, 350, 25)
    c_insp = b.slider("Inspection cost ($k)", 1, 50, 10, 1)
    d_fail = b.slider("Downtime per failure (days)", 1, 60, 20)
    d_plan = b.slider("Downtime per planned visit (days)", 1, 30, 5)
    recall = c.slider("Failures caught early (model recall)", 0.5, 1.0, round(float(model.get("recall", 0.9)), 2), 0.01,
                      help="Default comes from the model's validation results")
    false_alarms = c.slider("Extra inspections per engine (false alarms)", 0.0, 5.0, 1.0, 0.1)
    wasted = c.slider("Fixed-interval: useful life thrown away", 0.0, 0.5, 0.2, 0.05, format="%.2f")

reactive = (engines * c_fail, engines * d_fail)
fixed = (engines * c_plan / (1 - wasted), engines * d_plan / (1 - wasted))
caught, missed = engines * recall, engines * (1 - recall)
predictive = (caught * c_plan + missed * c_fail + engines * false_alarms * c_insp, caught * d_plan + missed * d_fail)
table = pd.DataFrame({"Strategy": ["Run to failure", "Fixed interval", "Predictive"],
                      "Cost ($k)": [reactive[0], fixed[0], predictive[0]],
                      "Downtime (days)": [reactive[1], fixed[1], predictive[1]]}).round(0)

c1, c2, c3 = st.columns(3, gap="medium")
kpi(c1, "Predictive yearly cost", f"${predictive[0]:,.0f}k", "Simulated", NAVY)
kpi(c2, "Saving vs run to failure", f"${reactive[0] - predictive[0]:,.0f}k",
    f"{(reactive[0] - predictive[0]) / reactive[0]:.0%} lower", JADE)
kpi(c3, "Downtime avoided", f"{reactive[1] - predictive[1]:,.0f} days", "vs run to failure, simulated", MAUVE)

left, right = st.columns([3, 2], gap="large")
with left:
    section("Yearly cost by strategy")
    st.plotly_chart(cost_bars(table), width="stretch")
with right:
    section("Comparison")
    st.dataframe(table.style.format({"Cost ($k)": "{:,.0f}", "Downtime (days)": "{:,.0f}"}), hide_index=True,
                 width="stretch")
    st.markdown("""
**Run to failure**: fix only after failure; every failure is unplanned.

**Fixed interval**: service at a set age; few failures, but useful life is discarded.

**Predictive**: service when the model warns; missed failures stay unplanned and false alarms add inspections.
""")
note("Formulas: run to failure = engines × failure cost · fixed interval = engines × planned cost ÷ (1 − life thrown away) · "
     "predictive = caught × planned + missed × failure + engines × false alarms × inspection. "
     "These are scenarios under stated assumptions, not a return-on-investment claim.")
