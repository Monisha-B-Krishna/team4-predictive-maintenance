# data/sample

**Real NASA C-MAPSS data, a small slice** (committed so tests and `--sample` runs work without the full download):

| File | Contents |
| --- | --- |
| `train_FD001.txt` | engines 1–5 of `train_FD001.txt` (run to failure) |
| `test_FD001.txt` | engines 1–3 of `test_FD001.txt` (stop before failure) |
| `RUL_FD001.txt` | the first 3 lines of `RUL_FD001.txt` (true RUL of those 3 test engines) |

Source: NASA Turbofan Engine Degradation Simulation Data Set (Saxena & Goebel, 2008), via the Kaggle copy.
Made by Navaneeth from the full download; see `docs/dataset_card.md`.
