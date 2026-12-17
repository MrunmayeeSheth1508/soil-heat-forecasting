"""C01/C05 — Darmstadt reconstruction wrappers."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
_DAR2D = ROOT / "proposal" / "results" / "darmstadt_reconstruction_2d"
_DARV2 = ROOT / "proposal" / "results" / "darmstadt_validation_v2_rev1"


def reconstruction_summary() -> pd.DataFrame:
    """Load the 2D reconstruction summary CSV (C01/C05)."""
    p = _DAR2D / "reconstruction_summary.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def validation_summary() -> pd.DataFrame:
    """Load the v2-rev1 per-scenario validation summary (C05)."""
    p = _DARV2 / "validation_v2_summary.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def scenario_timeseries(scenario: str) -> pd.DataFrame:
    """Load a per-scenario time-series CSV from the v2-rev1 folder.

    Parameters
    ----------
    scenario : str
        One of: mf_iii_sand, mf_iii_loam, mf_iii_silt, mf_iv_sand, etc.
    """
    p = _DARV2 / f"{scenario}.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def available_scenarios() -> list[str]:
    return [p.stem for p in sorted(_DARV2.glob("*.csv")) if p.stem != "validation_v2_summary" and p.stem != "sensors_used"]


def timeseries_pngs() -> list[Path]:
    return sorted(_DAR2D.glob("*.png"))
