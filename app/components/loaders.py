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
DEMO = Path(__file__).resolve().parents[2] / "demo_data"   # committed snapshot, used when outputs/ is empty (cloud)


def _pick(path) -> Path | None:
    """The real output file if the pipeline has been run here, else the committed demo snapshot."""
    path = Path(path)
    if path.exists():
        return path
    demo = DEMO / path.name
    return demo if demo.exists() else None


def using_snapshot() -> bool:
    return not Path(P["predictions"]).exists() and (DEMO / Path(P["predictions"]).name).exists()


def _missing(path) -> None:
    st.warning(f"`{Path(path).relative_to(Path.cwd()) if Path(path).is_relative_to(Path.cwd()) else path}` "
               "not found. Run the pipeline, or `python scripts/make_mock_outputs.py` for fake data.")


@st.cache_data
def load_predictions() -> pd.DataFrame | None:
    f = _pick(P["predictions"])
    return pd.read_parquet(f) if f else None


@st.cache_data
def load_asset_summary() -> pd.DataFrame | None:
    f = _pick(P["asset_summary"])
    return pd.read_parquet(f) if f else None


@st.cache_data
def load_json(key: str) -> dict | None:
    f = _pick(P[key])
    return json.loads(f.read_text()) if f else None


def is_mock(df: pd.DataFrame | None) -> bool:
    return df is not None and "model_version" in df and (df["model_version"] == "MOCK").any()


@st.cache_data
def load_engine_history(unit_id: str, columns: tuple[str, ...]) -> pd.DataFrame:
    """One engine's full cycle history (selected columns only) from the curated features."""
    cols = list(dict.fromkeys(("unit_id", "cycle") + tuple(columns)))
    src = P["features"] if Path(P["features"]).exists() else DEMO / "engine_history.parquet"
    df = pd.read_parquet(src, columns=cols, filters=[("unit_id", "==", unit_id)])
    return df.sort_values("cycle")


@st.cache_data
def load_output_csv(name: str) -> pd.DataFrame | None:
    """A CSV written next to metrics.json, e.g. threshold_curve.csv or error_analysis.csv."""
    f = _pick(Path(P["metrics"]).parent / name)
    return pd.read_csv(f) if f else None


@st.cache_data
def load_healthy_levels() -> dict:
    """Mean and std of each kept sensor while engines are still healthy (training engines, RUL at the cap).
    Used to draw the 'normal range' band on sensor charts."""
    sensors = CFG["features"]["kept_sensors"]
    if not Path(P["features"]).exists():
        demo = DEMO / "healthy_levels.json"
        return {k: tuple(v) for k, v in json.loads(demo.read_text()).items()} if demo.exists() else {}
    df = pd.read_parquet(P["features"], columns=["split", "rul"] + sensors, filters=[("split", "==", "train")])
    healthy = df[df["rul"] == df["rul"].max()]
    return {s: (float(healthy[s].mean()), float(healthy[s].std())) for s in sensors}
