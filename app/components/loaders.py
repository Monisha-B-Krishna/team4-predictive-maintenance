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
