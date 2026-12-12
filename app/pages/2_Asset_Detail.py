"""Engine detail: one engine's state, the evidence, and its sensor history. Owner: Jerish."""
import streamlit as st

from components.charts import sensor_panel
from components.labels import ACTION_MEANING, parse_reasons, reasons_sentences, sensor_label
from components.loaders import CFG, is_mock, load_engine_history, load_healthy_levels, load_json, load_predictions
from components.ui import ACTION_COLORS, NAVY, kpi, note, page_header, pill, section

page_header("Engine", "Engine detail", "The evidence behind one engine's recommendation.")
preds = load_predictions()
if preds is None or is_mock(preds):
    st.info("Needs real results: run `python -m src.pipeline.run_pipeline` first.", icon=":material/info:")
    st.stop()

ranked = preds.sort_values(["risk_prob", "pred_rul"], ascending=[False, True])
labels = {u: f"{u}  —  {a}, risk {r:.0%}" for u, a, r in zip(ranked["unit_id"], ranked["action"], ranked["risk_prob"])}
unit = st.selectbox("Engine (highest risk first)", ranked["unit_id"].tolist(), format_func=labels.get)
row = ranked.set_index("unit_id").loc[unit]
mae = (load_json("metrics") or {}).get("validation", {}).get("model", {}).get("rul_mae")

st.markdown(
    f'<div class="summary" style="--c:{ACTION_COLORS.get(row["action"], NAVY)}">{pill(row["action"])}&nbsp;&nbsp;Engine <b>{unit}</b> has flown <b>{int(row["cycle"])} cycles</b>. '
    f'The model expects about <b>{row["pred_rul"]:.0f} more cycles</b> before failure'
    + (f" (typically within ± {mae:.0f})" if mae else "")
    + f', with a <b>{row["risk_prob"]:.0%} chance</b> of failing in the next 30 cycles.<br>'
    f'<b>Recommendation:</b> {ACTION_MEANING.get(row["action"], "")} Timing: <b>{row["maintenance_window"]}</b>.</div>',
    unsafe_allow_html=True)

st.write("")
c1, c2, c3 = st.columns(3, gap="medium")
kpi(c1, "Cycles flown", f"{int(row['cycle'])}", "Observed", NAVY)
kpi(c2, "Cycles left", f"{row['pred_rul']:.0f}", "Predicted", ACTION_COLORS.get(row["action"], NAVY))
kpi(c3, "Risk within 30 cycles", f"{row['risk_prob']:.0%}", "Predicted", ACTION_COLORS.get(row["action"], NAVY))

section("Why it was flagged")
for s in reasons_sentences(row["top_reasons"]):
    st.markdown(f":material/arrow_right: {s}")
note("Normal spread = standard deviation of that sensor in healthy engines. Beyond about 3× is clearly unusual.")

section("Sensor history")
kept = CFG["features"]["kept_sensors"]
default = [c for c, _, _ in parse_reasons(row["top_reasons"]) if c in kept][:3]
chosen = st.multiselect("Sensors", kept, default=default, format_func=sensor_label)
if chosen:
    history = load_engine_history(unit, tuple(chosen) + tuple(f"{s}_mean_w10" for s in chosen))
    healthy = load_healthy_levels()
    cols = st.columns(2, gap="large")
    for i, s in enumerate(chosen):
        cols[i % 2].plotly_chart(sensor_panel(history, s, healthy.get(s)), width="stretch")
note("The green band is where a healthy engine's reading normally sits. When the bold 10-cycle average leaves the band, "
     f"the engine is wearing. Readings are observed; cycles left, risk and recommendation are predicted ({row['model_version']}).")
