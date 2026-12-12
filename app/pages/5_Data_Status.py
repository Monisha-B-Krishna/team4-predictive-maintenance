"""Data & model status: can we trust today's results? Owner: Jerish."""
import pandas as pd
import streamlit as st

from components.charts import threshold_tradeoff
from components.labels import sensor_name
from components.loaders import CFG, load_json, load_output_csv, load_predictions
from components.ui import CRIMSON, JADE, NAVY, kpi, note, page_header, section

page_header("Trust", "Data & model status", "Did the input data pass its checks, and how accurate was the model on "
            "engines it had never seen?")
dq, metrics, preds = load_json("data_quality_report"), load_json("metrics"), load_predictions()

section("Data quality")
if dq:
    c1, c2, c3 = st.columns(3, gap="medium")
    kpi(c1, "Readings received", f"{dq.get('rows_in', 0):,}", "Observed sensor rows", NAVY)
    kpi(c2, "Passed all checks", f"{dq.get('rows_validated', 0):,}", "Used by the model", JADE)
    q = dq.get("rows_quarantined", 0)
    kpi(c3, "Rejected", f"{q:,}", "Kept aside with a reason, never deleted", CRIMSON if q else JADE)
    st.write("")
    label = {"pass": "Passed", "fail": "Failed", "flagged": "Flagged", "skipped": "Skipped"}
    checks = pd.DataFrame([(k[0].upper() + k[1:], label.get(v, v)) for k, v in dq.get("checks", {}).items()],
                          columns=["Check", "Result"])
    st.dataframe(checks.style.map(lambda v: f"color: {JADE if v == 'Passed' else CRIMSON}; font-weight: 600",
                                  subset=["Result"]), hide_index=True, width="stretch")
    nc = dq.get("near_constant_sensors", [])
    if nc:
        note(f"{len(nc)} sensors barely change, so they carry no wear information and are not used: "
             + ", ".join(sensor_name(s) if sensor_name(s) != s else s for s in nc) + ".")
else:
    st.info("No data-quality report yet. Run the pipeline.", icon=":material/info:")

section("Model accuracy on unseen engines")
if metrics:
    v, m = metrics["validation"], metrics["validation"]["model"]
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    kpi(c1, "Failures caught", f"{m['recall']:.0%}", "Recall", NAVY)
    kpi(c2, "Alerts that were right", f"{m['precision']:.0%}", "Precision", NAVY)
    kpi(c3, "Median warning", f"{m['median_lead_time_cycles']:.0f} cycles", "Before failure", NAVY)
    kpi(c4, "Missed failures", f"{m['missed_failures']} / {m['engines']}", "Engines never warned", JADE if not m["missed_failures"] else CRIMSON)
    st.write("")
    names = {"linear_regression": "Straight-line model", "mean_rul": "Always guess the average"}
    rows = [{"Method": "Our model (random forest)", "Typical error (MAE, cycles)": m["rul_mae"],
             "Error incl. big misses (RMSE, cycles)": m["rul_rmse"]}]
    rows += [{"Method": names.get(k, k), "Typical error (MAE, cycles)": b["rul_mae"],
              "Error incl. big misses (RMSE, cycles)": b["rul_rmse"]} for k, b in v["baselines"].items() if "rul_rmse" in b]
    st.dataframe(pd.DataFrame(rows).style.format(precision=1), hide_index=True, width="stretch")
    rule = v["baselines"].get("threshold_rule_s11")
    extra = (f" A hand-set rule on one sensor caught {rule['recall']:.0%}, with a median warning of "
             f"{rule['median_lead_time_cycles']:.0f} cycles." if rule else "")
    t = metrics.get("official_test_last_cycle")
    test = (f" On NASA's official test set ({t['engines']} engines) the typical error was ± {t['model']['rul_mae']:.0f} cycles."
            if t else "")
    note(f"Tested on {metrics.get('validation_engines', 40)} engines never used in training. Lower error is better." + extra + test)

    curve = load_output_csv("threshold_curve.csv")
    if curve is not None:
        section("Missed failures vs unnecessary inspections")
        st.plotly_chart(threshold_tradeoff(curve, metrics.get("alert_threshold")), width="stretch")
        note("A lower threshold catches more failures but raises more false alarms. A missed failure is far worse than "
             "an extra inspection, so the setting favours catching about 9 in 10.")
else:
    st.info("No model metrics yet. Run the pipeline.", icon=":material/info:")

section("Limitations")
st.markdown(f"""
- Engines are **simulated** by NASA ({', '.join(CFG['datasets'])}): one engine type, two fault types, one flight condition.
- Cycles left above {CFG['labels']['rul_cap']} are shown as {CFG['labels']['rul_cap']} (healthy), so long-range estimates are rough.
- Least accurate in mid-life (about 60–90 cycles left), where it tends to be optimistic; the safety rule and cautious threshold cover this.
- Risk percentages rank engines; treat them as a ranking, not exact odds.
- Decision support only: it never replaces mandated inspections.
""")
if preds is not None:
    note(f"Predictions: {len(preds)} engines · model {preds['model_version'].iloc[0]} · run {preds['run_ts'].iloc[0]} UTC")
