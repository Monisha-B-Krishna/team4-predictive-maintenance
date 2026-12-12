# Demo video script (5–8 minutes)

**Owner:** Shamritha. Record with OBS or Windows Game Bar (Win + G) after a full pipeline run. Each person records their own part, or one person shares the screen while others speak.

| Time | Speaker | Show on screen | Say (key points) |
| --- | --- | --- | --- |
| 0:00–0:45 | Shamritha | Title slide or the report's first page | The problem: unplanned engine failures vs wasteful fixed-interval maintenance. User: maintenance planning manager. Decision: which engines to inspect this week. |
| 0:45–1:45 | Navaneeth | `data/raw/CMAPSSData`, `docs/dataset_card.md`, Data Status data-quality table | NASA C-MAPSS, simulated, 400 engines, 75k readings. Five validation checks, quarantine with reasons, 7 near-constant sensors removed. Limitations. |
| 1:45–3:15 | Monisha | Terminal: `python -m src.pipeline.run_pipeline --steps ingest,validate,profile,features` running; `build_features.py` window code; GitHub repo | One-command Spark pipeline, raw → validated → curated. Window functions partitioned by engine (no leakage between engines). 126 features. Logs and failure handling. |
| 3:15–4:45 | Christina | `outputs/metrics.json`, `figures/pred_vs_true.png`, `threshold_tradeoff.png` | Engine-level split. Random forest vs 3 baselines: RMSE 13.8 vs 41.7 (average) and 18.1 (linear). Recall 0.90, precision 0.93, 0 missed failures, median 30.5 cycles of warning. Trade-off between missed failures and extra inspections; why we chose high recall. Error analysis. |
| 4:45–6:45 | Jerish | Streamlit app: Fleet Overview → Asset Detail (top engine) → Worklist download → Data Status | Walk through as the manager: ranked fleet, why this engine, what to do, download worklist, can we trust it. Observed / predicted / simulated labels. |
| 6:45–7:30 | Shamritha | Cost Scenarios page: move the recall slider | Simulated cost and downtime; sensitivity; no ROI claim. Safety: decision support, human decides. Roadmap. Thank you. |

**Before recording:** close other apps, zoom the browser to 110%, run `streamlit run app/streamlit_app.py`, and keep a terminal ready. Upload to Google Drive or YouTube (unlisted) and paste the link in the report and README.
