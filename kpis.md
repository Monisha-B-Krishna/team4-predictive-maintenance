# KPIs and business questions

**Owner:** Shamritha. Values come from `outputs/metrics.json` and `outputs/predictions.parquet`.

## KPIs
| # | KPI | Formula | Where shown |
| --- | --- | --- | --- |
| 1 | Failure recall | failures flagged within 30 cycles ÷ all rows truly within 30 cycles | Data Status |
| 2 | Failure precision | correct alerts ÷ all alerts | Data Status |
| 3 | Median warning lead time | median over engines of true RUL at the first alert | Data Status |
| 4 | Missed failures | engines that failed with no alert | Data Status |
| 5 | RUL MAE | mean of abs(predicted − true RUL), cycles | Data Status |
| 6 | RUL RMSE | √mean((predicted − true)²), cycles; plus vs baselines | Data Status |
| 7 | Alert rate | engines (or engine-cycles) flagged Inspect now ÷ total | Fleet Overview, Data Status |
| 8 | Engines at high risk / to inspect now | count of risk_band = High / action = Inspect now | Fleet Overview, Worklist |
| 9 | Simulated downtime avoided | reactive downtime − predictive downtime under stated assumptions | Cost Scenarios |
| 10 | Data quality pass rate | validated rows ÷ rows read; checks passed | Data Status |

## Business questions and where they are answered
| # | Question | Answer in |
| --- | --- | --- |
| 1 | Which engines should be inspected first, and why? | Fleet Overview ranking + Asset Detail reasons + Worklist |
| 2 | How early can the model identify risk? | Median warning lead time, % warned ≥ 10 cycles ahead (Data Status) |
| 3 | What is the trade-off between missed failures and unnecessary maintenance? | Threshold trade-off chart (Data Status), model card |
| 4 | Does the model beat simple rules a team could set up today? | Model vs mean-RUL, linear and threshold-rule baselines (Data Status) |
| 5 | Which sensors signal degradation, and is the data trustworthy? | Top reasons per engine, feature importance, data-quality checks |
| 6 | What would predictive maintenance change in cost and downtime? | Cost Scenarios (simulated) |
