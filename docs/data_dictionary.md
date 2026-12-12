# Data dictionary

**Owner:** Navaneeth. Sensor names and units are from Table 2 of Saxena et al. (2008).

## Raw columns (26, in file order)
| Column | Meaning | Unit | Kept as feature? |
| --- | --- | --- | --- |
| unit | Engine number within a file (restarts at 1 per file) | – | key |
| cycle | Operating cycle (flight) number | cycles | key |
| op_setting_1 | Operational setting 1 (altitude-related) | – | no |
| op_setting_2 | Operational setting 2 (Mach-related) | – | no |
| op_setting_3 | Operational setting 3 (throttle resolver angle) | – | no (constant 100 in FD001/FD003) |
| s1 | T2: total temperature at fan inlet | °R | no (near-constant) |
| s2 | T24: total temperature at LPC outlet | °R | yes |
| s3 | T30: total temperature at HPC outlet | °R | yes |
| s4 | T50: total temperature at LPT outlet | °R | yes |
| s5 | P2: pressure at fan inlet | psia | no (near-constant) |
| s6 | P15: total pressure in bypass duct | psia | no (near-constant) |
| s7 | P30: total pressure at HPC outlet | psia | yes |
| s8 | Nf: physical fan speed | rpm | yes |
| s9 | Nc: physical core speed | rpm | yes |
| s10 | epr: engine pressure ratio (P50/P2) | – | no (near-constant) |
| s11 | Ps30: static pressure at HPC outlet | psia | yes |
| s12 | phi: ratio of fuel flow to Ps30 | pps/psi | yes |
| s13 | NRf: corrected fan speed | rpm | yes |
| s14 | NRc: corrected core speed | rpm | yes |
| s15 | BPR: bypass ratio | – | yes |
| s16 | farB: burner fuel-air ratio | – | no (near-constant) |
| s17 | htBleed: bleed enthalpy | – | yes |
| s18 | Nf_dmd: demanded fan speed | rpm | no (constant) |
| s19 | PCNfR_dmd: demanded corrected fan speed | rpm | no (constant) |
| s20 | W31: HPT coolant bleed | lbm/s | yes |
| s21 | W32: LPT coolant bleed | lbm/s | yes |

## Columns our pipeline adds
| Column | Where | Meaning |
| --- | --- | --- |
| dataset | raw onwards | FD001 / FD003 |
| split | raw onwards | `train` (run to failure) or `test` (stops early = fleet in service) |
| unit_id | raw onwards | `<dataset>_<split>_<unit>`, e.g. `FD001_train_7`: unique engine ID |
| n_fields | raw only | numbers found on the line (should be 26) |
| reason | quarantine only | why a row failed validation |
| max_cycle | features | engine's last observed cycle |
| rul_uncapped | features | true remaining cycles (train: max_cycle − cycle; test: from RUL file) |
| rul | features | `rul_uncapped` capped at 125 (model target) |
| fail_within_h | features | 1 if `rul_uncapped` ≤ 30 cycles (classification target) |
| cycle_norm | features | cycle ÷ max_cycle. **Leaks the answer: analysis only, never a model input** |
| s{k}_mean_w{N} | features | average of sensor k over the last N cycles (N = 5, 10, 20) |
| s{k}_std_w{N} | features | standard deviation over the last N cycles (0 when only 1 reading) |
| s{k}_slope_w{N} | features | least-squares trend per cycle over the last N cycles |
| pred_rul, risk_prob, risk_band, action, maintenance_window, top_reasons | predictions | see `docs/contracts.md` |
