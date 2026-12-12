# Project proposal (approval gate)

**Team 4:** Shamritha NA, Monisha B K (lead), Navaneeth Kishor C H, Christina Biju, Jerish J P. **Project 4:** Predictive Maintenance and Industrial Equipment Health Monitor.

| Gate item | Our answer |
| --- | --- |
| Business user and decision | Maintenance planning manager; "which engines to inspect or schedule this week, and why" (`business_case.md`) |
| Dataset | NASA C-MAPSS (Saxena & Goebel 2008), Kaggle copy; public research data; FD001+FD003 = 75,043 rows, 400 engines, 26 columns (`dataset_card.md`) |
| Five business questions, eight KPIs | `kpis.md` (6 questions, 10 KPIs) |
| Pipeline | Text → Spark ingest → Spark validation/quarantine → Spark profiling → Spark window features + SQL → Parquet layers |
| Spark workload | Rolling mean/std/slope over 5/10/20-cycle windows partitioned by engine (126 features); Spark SQL degradation summary |
| Storage | Local Parquet, partitioned by dataset; JSON/CSV reports |
| ML approach | Random forest RUL regressor + 30-cycle failure classifier; baselines: mean RUL, linear regression, sensor threshold rule |
| Frontend | Streamlit: Fleet Overview, Asset Detail, Worklist, Cost Scenarios, Data Status |
| Evaluation and leakage | Engine-level GroupShuffleSplit; official NASA test set; leaky columns blocked by code and tests |
| Privacy | No personal data; local only |
| Simulated data labelling | Dataset itself is simulated (stated everywhere); cost page labelled SIMULATED |
| Roles | Monisha: data engineering + model; Navaneeth: data quality; Christina: evaluation; Jerish: frontend + ops; Shamritha: business, requirements, report |
| Risks / mitigations | Spark setup on Windows → WSL + check script; model leakage → engine split + tests; late integration → file contracts + mock outputs |
