"""Train the main RUL regressor + failure classifier. Owner: Monisha (core v1, Days 6-8).

Plan:
  - read data/curated/features.parquet, train split only
  - inputs: rolling feature columns (*_mean_w*, *_std_w*, *_slope_w*) + op settings.
    NEVER cycle_norm, rul, rul_uncapped, max_cycle (they leak the answer)
  - split by unit_id (GroupShuffleSplit / GroupKFold) so no engine is in both train and validation
  - RandomForestRegressor -> rul ; RandomForestClassifier -> fail_within_h
  - save to models/ with a version string, e.g. models/rf_v1.joblib
"""


def run(spark, cfg, logger=None) -> dict:
    raise NotImplementedError("train.py: Monisha, core v1")
