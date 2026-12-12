"""Load config/config.yaml and resolve paths from the repo root. Owner: Monisha."""
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path | None = None) -> dict:
    """Return the config as a dict. Paths under cfg['paths'] become absolute Path objects."""
    path = Path(path) if path else REPO_ROOT / "config" / "config.yaml"
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg["paths"] = {k: REPO_ROOT / v for k, v in cfg["paths"].items()}
    return cfg
