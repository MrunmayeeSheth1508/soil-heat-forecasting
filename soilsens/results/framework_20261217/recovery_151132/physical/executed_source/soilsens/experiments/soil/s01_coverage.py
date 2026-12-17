"""S01 — Data Coverage and Quality Audit.

Returns a coverage DataFrame (stations × depths, fractional availability)
derived from the phase3 NPY archive.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
_ARCHIVE_DIR = ROOT / "data" / "processed" / "phase3_all_stations"

# depth labels in the NPY files (cols 10-14 = SM, 15-19 = ST)
DEPTHS_CM = [5, 10, 20, 50, 100]
_SM_COLS = list(range(10, 15))
_ST_COLS = list(range(15, 20))


def coverage_dataframe() -> pd.DataFrame:
    """Return a DataFrame of fractional data availability per station/depth.

    Columns: station, depth_cm, variable, available_fraction, n_total, n_valid
    """
    rows = []
    for f in sorted(_ARCHIVE_DIR.glob("*.npy")):
        stn = f.stem
        try:
            arr = np.load(f)
        except Exception:
            continue
        for i, d in enumerate(DEPTHS_CM):
            for var, col in [("SM", _SM_COLS[i]), ("ST", _ST_COLS[i])]:
                col_data = arr[:, col].astype(float)
                n_total = len(col_data)
                n_valid = int(np.sum(np.isfinite(col_data) & (col_data > -99)))
                rows.append({
                    "station": stn,
                    "depth_cm": d,
                    "variable": var,
                    "n_total": n_total,
                    "n_valid": n_valid,
                    "available_fraction": n_valid / n_total if n_total > 0 else 0.0,
                })
    return pd.DataFrame(rows)


def coverage_pivot(variable: str = "ST") -> pd.DataFrame:
    """Station × depth pivot of available_fraction for one variable."""
    df = coverage_dataframe()
    df = df[df.variable == variable]
    return df.pivot(index="station", columns="depth_cm", values="available_fraction").round(3)


def station_year_coverage(station: str) -> pd.DataFrame:
    """Return year-by-year ST coverage for a single station."""
    f = _ARCHIVE_DIR / f"{station}.npy"
    if not f.exists():
        return pd.DataFrame()
    arr = np.load(f)
    # col 0 = year (assumed), col 1 = doy, col 2 = hour
    # Actually USCRN columns: col 0=WBAN, 1=UTC_DATE(YYYYMMDD), 2=UTC_TIME, 3=LST_DATE,
    # 4=LST_TIME, 5=CRX_VN, 6=P_CALC(rain), 7-9=air T, 10-14=SM, 15-19=ST
    # Year is encoded in col 1 as YYYYMMDD integer
    years = []
    for col in [1]:
        dates = arr[:, col].astype(float)
        years = np.where(np.isfinite(dates), (dates // 10000).astype(int), -1)
    rows = []
    for yr in sorted(set(years[years > 0])):
        mask = years == yr
        for i, d in enumerate(DEPTHS_CM):
            st_col = _ST_COLS[i]
            vals = arr[mask, st_col].astype(float)
            n = len(vals); nv = int(np.sum(np.isfinite(vals) & (vals > -99)))
            rows.append({"year": yr, "depth_cm": d, "fraction": nv/n if n else 0.0})
    return pd.DataFrame(rows)
