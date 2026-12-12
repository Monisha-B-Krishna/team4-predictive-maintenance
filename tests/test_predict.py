"""Unit tests for predict helpers. Owner: Monisha."""
import pandas as pd

from src.models.predict import maintenance_window, top_reasons


def test_maintenance_window_buffer():
    assert maintenance_window(10.0, 15) == "now"            # predicted failure inside the safety buffer
    assert maintenance_window(40.7, 15) == "within 25 cycles"


def test_top_reasons_picks_most_abnormal_trend():
    stats = {"s2": (0.0, 1.0), "s3": (0.0, 1.0), "s4": (0.0, 1.0)}
    row = pd.Series({"s2_mean_w10": 0.5, "s3_mean_w10": -4.0, "s4_mean_w10": 2.0})
    out = top_reasons(row, stats, 10, k=2)
    assert out.startswith("s3 low (4.0 sd)") and "s4 high" in out
