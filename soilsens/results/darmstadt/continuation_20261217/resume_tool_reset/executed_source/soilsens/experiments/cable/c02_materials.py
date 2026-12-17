"""C02 — Material thermal property curves.

Wraps johansen.py and wilson_lookup.py to generate interactive conductivity
and heat capacity curves for the app's Materials & Installation page.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_CODE = ROOT / "proposal" / "code" / "02_soil_thermal_properties"
sys.path.insert(0, str(_CODE))

import numpy as np
import pandas as pd

try:
    from johansen import johansen_lambda
    _JOHANSEN_OK = True
except ImportError:
    _JOHANSEN_OK = False


# Standard soil texture presets (quartz fraction, is_coarse, theta_sat, rho_dry)
SOIL_PRESETS = {
    "Sandy loam (Darmstadt MF_III)": dict(quartz=0.60, is_coarse=True, theta_sat=0.38, rho_dry=1650),
    "Loam (Darmstadt MF_III)":        dict(quartz=0.35, is_coarse=False, theta_sat=0.44, rho_dry=1500),
    "Silt (Darmstadt MF_III)":        dict(quartz=0.10, is_coarse=False, theta_sat=0.46, rho_dry=1450),
    "Fine sand (Darmstadt MF_IV)":    dict(quartz=0.75, is_coarse=True, theta_sat=0.36, rho_dry=1700),
    "Fluidised backfill (MF_IV)":     dict(quartz=0.30, is_coarse=False, theta_sat=0.42, rho_dry=1500),
    "Generic concrete backfill":      dict(quartz=0.60, is_coarse=True, theta_sat=0.20, rho_dry=2000),
}


def conductivity_curve(preset_name: str, n_points: int = 50) -> pd.DataFrame:
    """Return (theta, lambda_W_mK) pairs for a soil preset.

    Returns empty DataFrame if johansen module not available.
    """
    if not _JOHANSEN_OK:
        return pd.DataFrame()
    p = SOIL_PRESETS[preset_name]
    thetas = np.linspace(0.0, p["theta_sat"], n_points)
    lambdas = [
        johansen_lambda(theta=th, theta_sat=p["theta_sat"],
                        rho_dry=p["rho_dry"], quartz=p["quartz"],
                        is_coarse=p["is_coarse"])
        for th in thetas
    ]
    return pd.DataFrame({"theta_m3m3": thetas, "lambda_W_mK": lambdas, "preset": preset_name})


def all_conductivity_curves() -> pd.DataFrame:
    """Conductivity curves for all presets stacked."""
    frames = [conductivity_curve(name) for name in SOIL_PRESETS]
    if not frames or all(f.empty for f in frames):
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def wilson_table() -> pd.DataFrame:
    """Load Wilson T1 soil texture lookup if available."""
    p = ROOT / "data" / "wilson_T1.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def johansen_available() -> bool:
    return _JOHANSEN_OK
