# Cost scenarios (illustrative)

**Owner:** Shamritha. Implemented by Jerish in `app/pages/4_Cost_Scenarios.py`.

**These are assumptions for comparing strategies, not real airline costs.** All values can be changed with sliders in the app. We make no ROI claim.

## Default assumptions
| Symbol | Meaning | Default |
| --- | --- | --- |
| N | Engines reaching end of life in the year | 100 |
| C_f | Cost of an unplanned failure (removal, secondary damage, disruption) | $1,000k |
| C_p | Cost of a planned shop visit | $350k |
| C_i | Cost of one inspection | $10k |
| D_f | Downtime per unplanned failure | 20 days |
| D_p | Downtime per planned visit | 5 days |
| r | Model recall (share of failures caught early) | from `metrics.json` (about 0.9) |
| a | Extra inspections per engine from false alarms | 1.0 |
| w | Fixed-interval: share of useful life thrown away | 20% |

## Formulas
- **Reactive (run to failure):** cost = N × C_f; downtime = N × D_f
- **Fixed-interval preventive:** cost = N × C_p ÷ (1 − w); downtime = N × D_p ÷ (1 − w). Servicing early means more visits for the same flying.
- **Predictive (our model):** cost = rN × C_p + (1 − r)N × C_f + aN × C_i; downtime = rN × D_p + (1 − r)N × D_f
- **Simulated downtime avoided** = reactive downtime − predictive downtime.

## Worked example (defaults, r = 0.9)
| Strategy | Cost ($k) | Downtime (days) |
| --- | --- | --- |
| Reactive | 100,000 | 2,000 |
| Fixed-interval | 43,750 | 625 |
| Predictive | 42,500 | 650 |

Reading: under these assumptions predictive is about as cheap as fixed-interval and far cheaper than reactive. It gets there by catching failures *without* throwing away 20% of engine life. The result depends heavily on recall and C_f: with recall 0.7, predictive cost rises to $55,500k. That sensitivity is why the inputs are sliders, not fixed numbers.
