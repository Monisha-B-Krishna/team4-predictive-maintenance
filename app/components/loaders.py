"""Read pipeline outputs for the app. Owner: Monisha. Pages import from here, never read files directly."""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common.config import load_config  # noqa: E402

CFG = load_config()
P = CFG["paths"]


def _missing(path) -> None:
    st.warning(f"`{Path(path).relative_to(Path.cwd()) if Path(path).is_relative_to(Path.cwd()) else path}` "
               "not found. Run the pipeline, or `python scripts/make_mock_outputs.py` for fake data.")


@st.cache_data
def load_predictions() -> pd.DataFrame | None:
    return pd.read_parquet(P["predictions"]) if Path(P["predictions"]).exists() else None


@st.cache_data
def load_asset_summary() -> pd.DataFrame | None:
    return pd.read_parquet(P["asset_summary"]) if Path(P["asset_summary"]).exists() else None


@st.cache_data
def load_json(key: str) -> dict | None:
    path = Path(P[key])
    return json.loads(path.read_text()) if path.exists() else None


def is_mock(df: pd.DataFrame | None) -> bool:
    return df is not None and "model_version" in df and (df["model_version"] == "MOCK").any()


@st.cache_data
def load_engine_history(unit_id: str, columns: tuple[str, ...]) -> pd.DataFrame:
    """One engine's full cycle history (selected columns only) from the curated features."""
    cols = list(dict.fromkeys(("unit_id", "cycle") + tuple(columns)))
    df = pd.read_parquet(P["features"], columns=cols, filters=[("unit_id", "==", unit_id)])
    return df.sort_values("cycle")


@st.cache_data
def load_output_csv(name: str) -> pd.DataFrame | None:
    """A CSV written next to metrics.json, e.g. threshold_curve.csv or error_analysis.csv."""
    path = Path(P["metrics"]).parent / name
    return pd.read_csv(path) if path.exists() else None


@st.cache_data
def load_healthy_levels() -> dict:
    """Mean and std of each kept sensor while engines are still healthy (training engines, RUL at the cap).
    Used to draw the 'normal range' band on sensor charts."""
    sensors = CFG["features"]["kept_sensors"]
    df = pd.read_parquet(P["features"], columns=["split", "rul"] + sensors, filters=[("split", "==", "train")])
    healthy = df[df["rul"] == df["rul"].max()]
    return {s: (float(healthy[s].mean()), float(healthy[s].std())) for s in sensors}
