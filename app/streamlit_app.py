"""Entry point: top navigation + home page. Owner: Monisha.
Run from the repo root (so .streamlit/config.toml applies):  streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Engine Health Monitor", page_icon=":material/flight:", layout="wide",
                   initial_sidebar_state="collapsed")

from pathlib import Path  # noqa: E402

from components.ui import inject_css  # noqa: E402

inject_css()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")


def home():
    from components.labels import ACTION_MEANING, reasons_short
    from components.loaders import is_mock, load_json, load_predictions
    from components.ui import ACTION_COLORS, NAVY, hero, kpi, note, page_header, section, style_actions

    preds, metrics, dq = load_predictions(), load_json("metrics"), load_json("data_quality_report")
    if preds is None:
        page_header("Predictive maintenance", "Engine Health Monitor", "Which engines should we inspect this week, and why?")
        st.info("No results yet. In the terminal run `python -m src.pipeline.run_pipeline`, then refresh.",
                icon=":material/info:")
        return
    if is_mock(preds):
        st.warning("Showing mock data for development, not real predictions.", icon=":material/warning:")

    n_now = int((preds["action"] == "Inspect now").sum())
    n_sched = int((preds["action"] == "Schedule in window").sum())
    chips = [f"<b>{len(preds)}</b> engines in service"]
    if metrics:
        m = metrics["validation"]["model"]
        chips += [f"typical error <b>± {m['rul_mae']:.0f} cycles</b>", f"<b>{m['recall']:.0%}</b> of failures warned in time"]
    if dq:
        checks = dq.get("checks", {})
        chips.append(f"data checks <b>{sum(v == 'pass' for v in checks.values())}/{len(checks)}</b> passed")
    hero("This week", f'<span class="num">{n_now}</span> engines need inspection now',
         f"{n_sched} more should be scheduled soon. The rest are healthy for now. Start with the highest-risk engines below.",
         chips)
    l1, l2, l3, _ = st.columns([1, 1.1, 1.2, 3.2], gap="small")
    l1.page_link("pages/3_Worklist.py", label="Open worklist", icon=":material/build:")
    l2.page_link("pages/2_Asset_Detail.py", label="Inspect an engine", icon=":material/search:")
    l3.page_link("pages/1_Fleet_Overview.py", label="See the whole fleet", icon=":material/dashboard:")
    st.write("")

    counts = preds["action"].value_counts()
    cols = st.columns(3, gap="medium")
    for col, action in zip(cols, ["Inspect now", "Schedule in window", "Monitor"]):
        kpi(col, action, f"{int(counts.get(action, 0))}", ACTION_MEANING[action], ACTION_COLORS[action])

    section("Inspect first")
    top = preds.sort_values(["risk_prob", "pred_rul"], ascending=[False, True]).head(5)
    view = top.assign(Action=top["action"], Why=top["top_reasons"].map(reasons_short))[
        ["unit_id", "Action", "pred_rul", "risk_prob", "Why"]].rename(columns={
            "unit_id": "Engine", "pred_rul": "Cycles left", "risk_prob": "Risk", "Why": "Abnormal sensors"})
    st.dataframe(style_actions(view).format({"Cycles left": "{:.0f}", "Risk": "{:.0%}"}),
                 hide_index=True, width="stretch")
    note("Open <b>Engine detail</b> in the top menu to see the evidence for each engine.")

    section("Can we trust these results?")
    c1, c2, c3 = st.columns(3, gap="medium")
    if dq:
        checks = dq.get("checks", {})
        kpi(c1, "Data checks passed", f"{sum(v == 'pass' for v in checks.values())} / {len(checks)}",
            f"{dq.get('rows_validated', 0):,} readings checked, {dq.get('rows_quarantined', 0)} rejected", NAVY)
    if metrics:
        m, b = metrics["validation"]["model"], metrics["validation"]["baselines"]
        kpi(c2, "Typical error, cycles left", f"± {m['rul_mae']:.0f}",
            f"On unseen engines. Guessing the average: ± {b['mean_rul']['rul_mae']:.0f}", NAVY)
        kpi(c3, "Failures warned in time", f"{m['recall']:.0%}",
            f"{m['missed_failures']} of {m['engines']} test engines missed · median warning "
            f"{m['median_lead_time_cycles']:.0f} cycles ahead", NAVY)

    section("How to use this app")
    a, b2 = st.columns(2, gap="large")
    a.markdown("""
:material/dashboard: **Fleet overview**: all engines ranked by risk, with filters.

:material/search: **Engine detail**: one engine's evidence and sensor history.

:material/build: **Worklist**: this week's jobs, downloadable for the shift team.
""")
    b2.markdown("""
:material/payments: **Cost scenarios**: compare maintenance strategies under your own assumptions.

:material/verified: **Data & model status**: data checks, accuracy and limitations.
""")
    with st.expander("Glossary", icon=":material/menu_book:"):
        st.markdown("""
- **Cycle**: one flight. Engine age is counted in cycles.
- **Cycles left**: predicted flights before failure (remaining useful life). Shown up to 125, which means healthy.
- **Risk**: the model's estimated chance that the engine fails within the next 30 cycles.
- **Observed** = measured sensor data · **Predicted** = model output · **Simulated** = what-if cost scenarios.
- **Fleet FD001 / FD003**: two groups of simulated engines from NASA's C-MAPSS dataset.
""")
    note("Decision support only: an engineer confirms every action. This tool never replaces mandated inspections.")


pages = [
    st.Page(home, title="Home", icon=":material/home:", default=True),
    st.Page("pages/1_Fleet_Overview.py", title="Fleet overview", icon=":material/dashboard:"),
    st.Page("pages/2_Asset_Detail.py", title="Engine detail", icon=":material/search:"),
    st.Page("pages/3_Worklist.py", title="Worklist", icon=":material/build:"),
    st.Page("pages/4_Cost_Scenarios.py", title="Cost scenarios", icon=":material/payments:"),
    st.Page("pages/5_Data_Status.py", title="Data & model status", icon=":material/verified:"),
]
st.navigation(pages, position="top").run()
