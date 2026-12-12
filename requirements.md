# Requirements

**Owner:** Shamritha

## Functional requirements
| ID | Requirement | Acceptance criterion (measurable) |
| --- | --- | --- |
| FR1 | Ingest all C-MAPSS train/test/RUL files for the configured datasets | `ingest` logs 75,043 rows and 200 test-RUL rows for FD001+FD003 |
| FR2 | Validate every row and quarantine bad rows with a reason | Validation report shows rows_in = validated + quarantined; 5 checks reported; unit tests for each check pass |
| FR3 | Compute rolling mean, std and slope per engine with Spark | `features.parquet` has 3 stats × 14 sensors × 3 windows = 126 rolling columns; window test shows no mixing between engines |
| FR4 | Predict RUL and 30-cycle failure risk for every in-service engine | `predictions.parquet` has one row per test engine (200) with pred_rul and risk_prob ∈ [0, 1] |
| FR5 | Recommend an action per engine with a safety override | Every engine gets Inspect now / Schedule in window / Monitor; any pred_rul < 15 is Inspect now (unit test) |
| FR6 | Rank engines and filter by dataset and risk band | Fleet Overview filters change the table and KPI cards |
| FR7 | Show an engine's sensor history and the reasons for its score | Asset Detail plots selected sensors and lists top 3 reasons |
| FR8 | Export the maintenance worklist | Worklist page downloads a CSV of the filtered actions |
| FR9 | Compare cost and downtime of reactive, fixed-interval and predictive strategies | Cost page recalculates when any assumption slider moves; all values labelled simulated |
| FR10 | Show data quality, model quality vs baselines and limitations | Data Status page shows the check table, model vs baseline table and limitations |

## Non-functional requirements
| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| NFR1 | Runs on a student laptop | Full pipeline finishes in < 10 min with 8 GB RAM, no GPU, no cloud |
| NFR2 | Reproducible | Fresh clone + README commands reproduce the same metrics (fixed random seed 42); pinned requirements |
| NFR3 | Reliable and repeatable | Rerunning overwrites each layer (idempotent); a failed step stops the run with a non-zero exit and a logged error |
| NFR4 | No personal or secret data | No credentials or personal data in Git (`.gitignore`); dataset contains none |
| NFR5 | Transparent outputs | Every number in the UI is labelled observed, predicted or simulated |
| NFR6 | Tested | `pytest` passes: unit, data-quality and integration tests |

## User stories
1. *As a maintenance planning manager,* I want the engines ranked by failure risk, *so that* I give inspection slots to the riskiest engines first.
2. *As a manager,* I want a recommended action and window per engine, *so that* I can plan hangar time.
3. *As a maintenance engineer,* I want to see which sensors are abnormal for an engine, *so that* I know where to look during the inspection.
4. *As a manager,* I want to download this week's worklist, *so that* I can share it with the shift team.
5. *As a reliability engineer,* I want to see data quality and model accuracy against baselines, *so that* I know whether to trust today's predictions.
6. *As a finance partner,* I want to compare maintenance strategies under my own cost assumptions, *so that* I can judge the value without trusting a single ROI number.

## Acceptance scenarios
See `docs/uat_scenarios.md`.
