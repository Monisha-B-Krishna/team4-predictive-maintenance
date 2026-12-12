# Dataset card: NASA C-MAPSS turbofan engine degradation

**Owner:** Navaneeth

## Source and licence
- **Name:** Turbofan Engine Degradation Simulation Data Set (C-MAPSS), NASA Ames Prognostics Center of Excellence.
- **Citation:** A. Saxena, K. Goebel, D. Simon, N. Eklund, "Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation", Proc. 1st Int. Conf. on Prognostics and Health Management (PHM08), Denver CO, 2008. The paper is in the download (`Damage Propagation Modeling.pdf`).
- **How we got it:** the Kaggle copy "NASA Turbofan Jet Engine Data Set" (same files as NASA's release), downloaded as a zip and checked with `scripts/download_data.py` (line counts match the official release).
- **Terms:** public NASA research data, free to use for research and teaching with the citation above. It contains **no personal data**.

## What it is
Simulated sensor readings from a fleet of turbofan engines, produced with NASA's C-MAPSS engine simulator. Each engine starts with unknown initial wear and manufacturing variation (normal), develops a fault, and the fault grows until failure. Sensor readings include noise.

| Subset | Train engines | Test engines | Operating conditions | Fault modes | Used here |
| --- | --- | --- | --- | --- | --- |
| FD001 | 100 | 100 | 1 (sea level) | HPC degradation | **Yes** |
| FD002 | 260 | 259 | 6 | HPC degradation | No (roadmap) |
| FD003 | 100 | 100 | 1 (sea level) | HPC + fan degradation | **Yes** |
| FD004 | 248 | 249 | 6 | HPC + fan degradation | No (roadmap) |

- **Train files** run every engine **to failure**, so RUL is known at every cycle.
- **Test files** stop each engine **before failure**. `RUL_FD00x.txt` gives the true remaining cycles after the last reading. We treat these test engines as the **fleet in service**.

## Size
| File | Rows (FD001 / FD003) |
| --- | --- |
| train | 20,631 / 24,720 |
| test | 13,096 / 16,596 |
| RUL | 100 / 100 |

Total used: **75,043 readings from 400 engines**. All four subsets: about 45 MB of text.

## Fields
26 space-separated numbers per row: engine (unit) number, cycle, 3 operational settings and 21 sensors. See `docs/data_dictionary.md`.

## Time coverage
Time is measured in **operating cycles** (flights), not calendar dates. Training engines last **128 to 362 cycles** in FD001 (average 206).

## Quality checks (our pipeline)
`src/quality/validate.py` checks field count, missing keys, missing values, duplicate (engine, cycle) rows, values outside `config/sensor_ranges.yaml`, and gaps in the cycle sequence. Bad rows go to `data/quarantine/` with a reason. Results: `outputs/validation_report.json` and `outputs/data_quality_report.json`, also shown on the app's Data Status page. On the released files we expect zero quarantined rows. The checks exist for corrupted or edited files and future data.

Seven sensors barely change in FD001/FD003 (s1, s5, s6, s10, s16, s18, s19). They carry no wear information and are left out of the features (`kept_sensors` in `config/config.yaml`). `profile.py` recomputes this list on every run.

## Bias and limitations
- **Simulated, not real engines.** Real fleets have maintenance actions, sensor drift, missing data and changing missions that the simulator does not model. Results show the method works, not that it is ready for a real fleet.
- **Clean data.** No missing values or duplicates, unlike real sensor feeds. Our validation layer is there for that reality.
- **One engine type, two fault modes.** The model should not be used for other engines or faults.
- **Failure is defined by the simulator** (a health index reaching a threshold), not by an observed breakdown.
- **`RUL_FD004.txt` has 248 lines for 249 test engines.** This quirk in the official release is one more reason FD004 is out of scope for now.
- Sensor units are as published (°R, psia, rpm). The RUL cap of 125 cycles is a modelling choice, not part of the data.
