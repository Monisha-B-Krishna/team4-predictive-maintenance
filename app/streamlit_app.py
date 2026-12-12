"""Home page. Owner: Monisha.   Run:  streamlit run app/streamlit_app.py"""
import streamlit as st

from components.loaders import is_mock, load_json, load_predictions

st.set_page_config(page_title="Engine Health Monitor", layout="wide")
st.title("Engine Health Monitor")
st.caption("For the maintenance planning manager: which engines to inspect first, and why.")

preds = load_predictions()
dq = load_json("data_quality_report")

if preds is None:
    st.info("No predictions yet. Run the pipeline, or `python scripts/make_mock_outputs.py` for fake data.")
else:
    if is_mock(preds):
        st.error("Showing MOCK data: fake numbers for building the app, not real predictions.")
    st.write(f"Last model run: **{preds['run_ts'].iloc[0]}**, model `{preds['model_version'].iloc[0]}`")
if dq:
    st.write(f"Data: {dq.get('rows_validated', '?')} rows validated, {dq.get('rows_quarantined', '?')} quarantined.")

st.markdown("Use the pages in the sidebar: **Fleet Overview**, **Asset Detail**, **Worklist**, "
            "**Cost Scenarios**, **Data Status**.")
st.caption("Predictions support a human decision; they never replace mandated inspections.")
