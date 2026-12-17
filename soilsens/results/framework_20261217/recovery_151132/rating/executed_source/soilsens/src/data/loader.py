"""
loader.py - canonical USCRN data access for SoilSens.

Canonical source: the 39-station phase3 archive (data/phase3_processed_hourly/<station>_<year>.npy,
2012-2021, local standard time). Column layout (22 cols), verified against src/forecastlib.load_station:
   0 date YYYYMMDD, 1 hour (LST), 3 Tair, 4 Tmax, 5 Tmin, 6 precipitation mm, 7 solar, 9 RH,
   10-14 soil moisture at 5/10/20/50/100 cm (m3/m3), 15-19 soil temperature at 5/10/20/50/100 cm (C).
Missing-value codes are already decoded to NaN in these files (data/README.md). Gaps stay NaN here:
nothing is filled, clipped or interpolated by the loader.

(The early data/multistation_npz files cover 131 stations for 2019-2021, but 18 have no soil probes and
 they are NOT the forecast archive; they are not used.)
"""
from __future__ import annotations

import glob
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]          # soil-heat-forecasting/
PHASE3_DIR = ROOT / "data" / "phase3_processed_hourly"
RESULTS_DIR = ROOT / "results"
DATASET_DIR = ROOT / "SoilSens_Ampacity_Dataset"

DEPTHS_CM = [5, 10, 20, 50, 100]
DEPTH_M = [d / 100 for d in DEPTHS_CM]
AIR_COLS = {3: "Tair_C", 4: "Tmax_C", 5: "Tmin_C", 7: "solar_Wm2", 9: "RH_pct"}
DEV_YEARS = (2012, 2017)
EVAL_YEARS = (2018, 2021)


def available_stations(data_dir: Path = PHASE3_DIR) -> List[str]:
    files = sorted(glob.glob(str(data_dir / "*_*.npy")))
    return sorted({Path(f).stem.rsplit("_", 1)[0] for f in files})


def station_years(station: str, data_dir: Path = PHASE3_DIR) -> List[int]:
    return sorted(int(Path(f).stem.rsplit("_", 1)[1])
                  for f in glob.glob(str(data_dir / f"{station}_*.npy")))


def load_station_all_years(station: str, data_dir: Path = PHASE3_DIR) -> pd.DataFrame:
    """Hourly frame on a complete hourly index (local standard time). Columns:
    P_mm, Tair_C, Tmax_C, Tmin_C, solar_Wm2, RH_pct, SM_{d}cm, ST_{d}cm, station."""
    files = sorted(glob.glob(str(data_dir / f"{station}_*.npy")))
    if not files:
        raise FileNotFoundError(f"No data for station '{station}' in {data_dir}")
    a = np.vstack([np.load(f) for f in files])
    t = (pd.to_datetime(a[:, 0].astype(int).astype(str), format="%Y%m%d", errors="coerce")
         + pd.to_timedelta(a[:, 1], unit="h"))
    df = pd.DataFrame(index=t)
    df["P_mm"] = a[:, 6]
    for c, name in AIR_COLS.items():
        df[name] = a[:, c]
    for i, d in enumerate(DEPTHS_CM):
        df[f"SM_{d}cm"] = a[:, 10 + i]
        df[f"ST_{d}cm"] = a[:, 15 + i]
    df = df[~df.index.isna()]
    df = df[~df.index.duplicated()].sort_index()
    df = df.reindex(pd.date_range(df.index.min(), df.index.max(), freq="h"))
    df["station"] = station
    return df


def load_event_inventory(results_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    path = results_dir / "03_phase3_events_and_pilotA" / "event_inventory.csv"
    if not path.exists():
        raise FileNotFoundError(f"Event inventory not found: {path}")
    df = pd.read_csv(path)
    for col in ("start", "end"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def load_issue_inventory(results_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    path = results_dir / "06_forecast_benchmark" / "issue_inventory.csv"
    if not path.exists():
        raise FileNotFoundError(f"Issue inventory not found: {path}")
    df = pd.read_csv(path)
    df["issue"] = pd.to_datetime(df["issue"], errors="coerce")
    df["third_hot_day"] = pd.to_datetime(df["third_hot_day"], errors="coerce")
    return df


def load_forecast_scores(results_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    path = results_dir / "06_forecast_benchmark" / "forecast_scores.csv"
    if not path.exists():
        raise FileNotFoundError(f"Forecast scores not found: {path}")
    return pd.read_csv(path)


def load_station_metadata() -> pd.DataFrame:
    """Station list with whatever metadata exists (stations_phase3.csv)."""
    p = RESULTS_DIR / "03_phase3_events_and_pilotA" / "stations_phase3.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame({"station": available_stations()})


def slice_window(df: pd.DataFrame, centre: pd.Timestamp, hours_before: int = 168,
                 hours_after: int = 72) -> pd.DataFrame:
    return df.loc[centre - pd.Timedelta(hours=hours_before): centre + pd.Timedelta(hours=hours_after)].copy()
