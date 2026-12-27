"""Load the assumptions file.

PSEUDOCODE
    read config/assumptions.yaml into a nested dictionary
    check the forecast lists have 11 entries (10 forecast years + terminal year)
    return the dictionary
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "assumptions.yaml"


def load_assumptions(path: Path | str = DEFAULT_CONFIG) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    fc = cfg["forecast"]
    for key in ("revenue_growth", "operating_margin"):
        if len(fc[key]) != 11:
            raise ValueError(f"forecast.{key} needs 11 values (years 1-10 + terminal), got {len(fc[key])}")
    return cfg
