"""Baselines the main model must beat. Owner: Christina.

1. mean_rul      : always predict the average training RUL (the "do nothing clever" floor)
2. linear        : linear regression on the same features (a simple, explainable model)
3. threshold_rule: alert when one sensor's 10-cycle average drifts 3 std devs above its healthy level
                   (roughly what a maintenance engineer would set up by hand)
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def mean_rul_baseline(train: pd.DataFrame, n: int) -> np.ndarray:
    return np.full(n, float(train["rul"].mean()))


def linear_baseline(train: pd.DataFrame, test: pd.DataFrame, cols: list[str]) -> np.ndarray:
    model = LinearRegression().fit(train[cols], train["rul"])
    return np.clip(model.predict(test[cols]), 0, None)


def threshold_rule_fit(train: pd.DataFrame, sensor: str = "s11", k: float = 3.0) -> float:
    """Threshold = healthy mean + k * healthy std, using rows where engines are still healthy (RUL at cap)."""
    healthy = train[train["rul"] == train["rul"].max()][sensor]
    return float(healthy.mean() + k * healthy.std())


def threshold_rule_alert(df: pd.DataFrame, threshold: float, sensor: str = "s11", window: int = 10) -> np.ndarray:
    return (df[f"{sensor}_mean_w{window}"] > threshold).astype(int).to_numpy()
