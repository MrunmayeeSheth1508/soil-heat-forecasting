"""Experiment registry loader.

Usage
-----
from soilsens.experiments import registry as R

exps = R.all_experiments()          # list of dicts
e    = R.get("C05")                 # single experiment dict
soil = R.by_category("soil")        # S01-S10
cable = R.by_category("cable")      # C01-C12
"""
import json
from pathlib import Path

_REG_PATH = Path(__file__).resolve().parent / "registry.json"


def _load() -> list[dict]:
    return json.loads(_REG_PATH.read_text(encoding="utf-8"))["experiments"]


def all_experiments() -> list[dict]:
    return _load()


def get(exp_id: str) -> dict | None:
    for e in _load():
        if e["id"] == exp_id:
            return e
    return None


def by_category(category: str) -> list[dict]:
    """Return 'soil' (S*) or 'cable' (C*) experiments."""
    prefix = "S" if category.lower() == "soil" else "C"
    return [e for e in _load() if e["id"].startswith(prefix)]


STATUS_EMOJI = {
    "complete":                   "✅",
    "complete_with_discrepancies": "⚠️",
    "integrated":                 "✅",
    "implemented":                "🔵",
    "planned":                    "🔲",
    "historical_evidence":        "📁",
}
