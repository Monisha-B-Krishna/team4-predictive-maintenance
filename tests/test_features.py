"""Unit tests for the Spark feature engineering. Owner: Monisha."""
import pytest

from src.features.build_features import add_rolling_features, add_rul_labels


def _engine(spark, rows):
    return spark.createDataFrame(rows, ["unit_id", "split", "cycle", "s2"])


def test_rolling_mean_std_slope_hand_computed(spark):
    # one engine, s2 rises by exactly 2 per cycle
    df = _engine(spark, [("A", "train", c, 10.0 + 2 * c) for c in range(1, 6)])
    out = {r["cycle"]: r for r in add_rolling_features(df, ["s2"], [3]).collect()}

    assert out[1]["s2_mean_w3"] == pytest.approx(12.0)     # only itself
    assert out[1]["s2_std_w3"] == 0.0                      # undefined -> 0
    assert out[3]["s2_mean_w3"] == pytest.approx((12 + 14 + 16) / 3)
    assert out[5]["s2_mean_w3"] == pytest.approx((16 + 18 + 20) / 3)
    assert out[5]["s2_std_w3"] == pytest.approx(2.0)
    assert out[5]["s2_slope_w3"] == pytest.approx(2.0)     # linear rise of 2 per cycle


def test_window_never_mixes_engines(spark):
    df = _engine(spark, [("A", "train", 1, 100.0), ("A", "train", 2, 100.0),
                         ("B", "train", 1, 0.0), ("B", "train", 2, 0.0)])
    out = {(r["unit_id"], r["cycle"]): r for r in add_rolling_features(df, ["s2"], [5]).collect()}
    assert out[("B", 1)]["s2_mean_w5"] == 0.0               # would be 50+ if A leaked into B
    assert out[("A", 2)]["s2_mean_w5"] == 100.0


def test_rul_train_and_test(spark):
    train = [("A", "train", c, 0.0) for c in range(1, 201)]   # fails at cycle 200
    test = [("T", "test", c, 0.0) for c in range(1, 51)]      # stopped at 50, true RUL then = 20
    df = _engine(spark, train + test)
    test_rul = spark.createDataFrame([("T", 20)], ["unit_id", "rul_at_last_cycle"])
    out = {(r["unit_id"], r["cycle"]): r for r in add_rul_labels(df, 125, 30, test_rul).collect()}

    assert out[("A", 200)]["rul"] == 0 and out[("A", 200)]["fail_within_h"] == 1
    assert out[("A", 170)]["rul"] == 30 and out[("A", 170)]["fail_within_h"] == 1
    assert out[("A", 169)]["fail_within_h"] == 0
    assert out[("A", 1)]["rul"] == 125                       # capped (uncapped would be 199)
    assert out[("T", 50)]["rul"] == 20 and out[("T", 1)]["rul"] == 69
