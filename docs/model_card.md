# Model card: engine RUL + failure-risk model (rf_v1)

**Owner:** Christina (evaluation), with Monisha (training code). Final numbers come from `outputs/metrics.json` of the submitted run.

## Purpose
Help a maintenance planning manager decide **which engines to inspect first**. For each in-service engine the model gives:
- **Predicted RUL**: cycles left before failure (regression)
- **Risk**: probability of failing within 30 cycles (classification)

These feed an action rule (`src/models/policy.py`): Inspect now / Schedule in window / Monitor. A person makes the final decision.

## Data and split
- NASA C-MAPSS FD001 + FD003: 200 training engines run to failure; 200 test engines stop early (the "fleet").
- **Split by engine, never by row.** `GroupShuffleSplit` on `unit_id` keeps 80% of training engines for fitting (160) and holds out 20% (40) for validation. Rows from one engine are strongly correlated, so a row-level split would leak and inflate scores. A unit test checks no engine is in both sets.
- **Official test:** each NASA test engine is scored at its last cycle against `RUL_FD00x.txt`, using the model trained on the 160 engines only.
- The final saved model is then refit on all 200 training engines.

## Inputs (140 features)
Current values of 14 informative sensors, plus rolling mean, standard deviation and slope over the last 5, 10 and 20 cycles (computed in Spark, per engine). **Excluded on purpose** (they leak the answer): `rul`, `rul_uncapped`, `fail_within_h`, `max_cycle`, `cycle_norm`. `feature_columns()` asserts this.

## Models
| Role | Model | Why |
| --- | --- | --- |
| RUL | Random forest regressor (150 trees, depth 12, min leaf 5, 30% features per split) | Handles non-linear degradation, needs no scaling, robust to noise, feature importance for explanation |
| Risk | Random forest classifier (same settings, balanced class weights) | Only about 15% of rows are "within 30 cycles", so classes are balanced by weighting |
| Target | RUL capped at 125 | Early in life, "200 left" and "150 left" both mean healthy; the cap stops the model chasing noise |

## Baselines (same held-out engines)
| Baseline | What it does |
| --- | --- |
| Mean RUL | Always predicts the average training RUL |
| Linear regression | Same 140 features, straight-line model |
| Threshold rule (s11) | Alert when s11 (HPC static pressure) 10-cycle average is 3 std devs above its healthy level |

## Results (run of 12 Dec 2026; refreshed by `evaluate.py`)
| Metric | Random forest | Mean-RUL baseline |
| --- | --- | --- |
| Validation RUL RMSE (cycles) | **13.8** | 41.7 |
| Validation RUL MAE (cycles) | **9.9** | – |
| Official test RUL RMSE, 200 engines (cycles) | **15.4** | see metrics.json |
| Official test RUL MAE (cycles) | **10.8** | – |
| Failure precision / recall at 0.5 | 0.86 / 0.95 | – |

Linear-regression and threshold-rule results, warning lead time, missed failures and the NASA asymmetric score are in `outputs/metrics.json`. The full trade-off curve is in `outputs/threshold_curve.csv` and `outputs/figures/threshold_tradeoff.png`.

## Choosing the alert threshold (missed failures vs unnecessary maintenance)
A **missed failure** (false negative) risks an in-flight shutdown and unplanned downtime. A **false alarm** costs one unnecessary inspection. Because a miss is far more costly, we pick a threshold that keeps recall high (about 0.9 or more) and accept some extra inspections. The default in `config.yaml` is 0.6 for "Inspect now" and 0.3 for "Schedule". The safety rule overrides both: predicted RUL under 15 cycles always means **Inspect now**.

## Error analysis
`outputs/error_analysis.csv` breaks MAE down by dataset and true-RUL band. Expected pattern:
- **Largest errors at high RUL (91–125).** Early in life there is little degradation signal, so the model is unsure. This matters least, because no action is needed then.
- **Smallest errors near failure (0–30).** That is where decisions are made.
- **FD003 is slightly harder than FD001.** It has two fault modes (HPC + fan), so degradation patterns vary more.

## Explainability
- Global: random-forest feature importance (saved in the model bundle).
- Per engine: `top_reasons` lists the 3 sensors whose 10-cycle average is furthest from healthy levels (in std devs), e.g. "s11 high (3.8 sd)".

## Limitations and responsible use
- Trained on **simulated** engines of one type and two fault modes. Do not use it for other engines or real fleets without retraining and validation.
- Operating-condition mixing (FD002/FD004) is not handled yet.
- Probabilities are not calibrated. Treat them as a ranking, not exact odds.
- **The model supports, never replaces, mandated inspections and engineering judgement.**
