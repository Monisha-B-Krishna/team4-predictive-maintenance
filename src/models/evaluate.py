"""Evaluation metrics, as plain functions (no Spark needed). Owner: Christina.

TODO (Christina): implement and test each on tiny hand-made examples (tests/test_models.py):
  - rul_mae(y_true, y_pred), rul_rmse(y_true, y_pred)
  - classification_report(y_true, y_pred) -> precision, recall, f1
  - warning_lead_time(df): per engine, cycles between the first alert and failure
  - alert_rate(df): share of engine-cycles with an alert
  - write_metrics(dict, path): save to outputs/metrics.json
"""
