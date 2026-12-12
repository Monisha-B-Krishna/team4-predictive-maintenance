# User acceptance scenarios

**Owner:** Shamritha (with Jerish). Tester runs `streamlit run app/streamlit_app.py` after a full pipeline run.

| # | Given | When | Then | Result |
| --- | --- | --- | --- | --- |
| 1 | The manager opens Fleet Overview | they look at the top of the table | engines are sorted by risk (highest first) and each has an action and a window | ☐ Pass |
| 2 | Fleet Overview is open | they untick FD003 and keep only "High" | the table and the 4 KPI cards update to FD001 high-risk engines only | ☐ Pass |
| 3 | The manager picks the top engine in Asset Detail | the page loads | cycles flown, predicted RUL, risk and action are shown, the 3 reason sensors are plotted, observed vs predicted is labelled | ☐ Pass |
| 4 | Worklist is open | they click "Download worklist (CSV)" | a CSV with only Inspect now / Schedule rows downloads and opens in Excel | ☐ Pass |
| 5 | Cost Scenarios is open | they move "Model recall" from 0.9 to 0.7 | predictive cost and downtime rise; the page still says SIMULATED | ☐ Pass |
| 6 | Data Status is open | they read the model table | our model's RMSE is lower than every baseline; recall, lead time and missed failures are shown with limitations | ☐ Pass |
| 7 | The pipeline has never been run (fresh clone) | the app is opened | pages show "No predictions yet. Run the pipeline" instead of crashing | ☐ Pass |
