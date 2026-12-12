"""Evaluation + leakage tests. Owner: Christina."""
import numpy as np
import pandas as pd
import pytest

from src.models.evaluate import (classification_metrics, lead_time_summary, nasa_score, rul_mae, rul_rmse,
                                 threshold_curve, warning_lead_time)
from src.models.train import LEAKY, feature_columns


def test_mae_rmse_known_values():
    assert rul_mae([10, 20, 30], [12, 18, 30]) == pytest.approx(4 / 3)
    assert rul_rmse([10, 20], [13, 16]) == pytest.approx(np.sqrt((9 + 16) / 2))


def test_nasa_score_punishes_late_more_than_early():
    late, early = nasa_score([50], [60]), nasa_score([50], [40])   # 10 cycles late vs 10 early
    assert late > early > 0


def test_classification_metrics_hand_counted():
    m = classification_metrics([1, 1, 0, 0, 1], [1, 0, 1, 0, 1])   # tp=2, fp=1, fn=1
    assert m["precision"] == pytest.approx(0.667, abs=1e-3) and m["recall"] == pytest.approx(0.667, abs=1e-3)
    assert m["alert_rate"] == 0.6


def test_lead_time_first_alert_and_missed_engine():
    df = pd.DataFrame({"unit_id": ["A"] * 4 + ["B"] * 2, "cycle": [1, 2, 3, 4, 1, 2],
                       "rul_uncapped": [3, 2, 1, 0, 1, 0], "alert": [0, 1, 1, 1, 0, 0]})
    lead = warning_lead_time(df).set_index("unit_id")["lead_time"]
    assert lead["A"] == 2 and np.isnan(lead["B"])
    assert lead_time_summary(warning_lead_time(df))["missed_failures"] == 1


def test_higher_threshold_never_raises_alert_rate():
    rng = np.random.default_rng(0)
    curve = threshold_curve(rng.integers(0, 2, 200), rng.random(200))
    assert curve["alert_rate"].is_monotonic_decreasing


def test_no_leaky_column_can_be_a_feature():
    df = pd.DataFrame(columns=["s2", "s2_mean_w5", "s2_slope_w5", "rul", "cycle_norm", "max_cycle", "unit_id"])
    cols = feature_columns(df, ["s2"])
    assert not set(cols) & LEAKY and "unit_id" not in cols


def test_split_keeps_engines_apart():
    from sklearn.model_selection import GroupShuffleSplit
    df = pd.DataFrame({"unit_id": np.repeat([f"E{i}" for i in range(10)], 5)})
    tr, va = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(df, groups=df["unit_id"]))
    assert not set(df.iloc[tr]["unit_id"]) & set(df.iloc[va]["unit_id"])
