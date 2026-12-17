"""
soil_analysis.py â€” Heat-spell metrics, anomalies and depth-response summaries.

Wraps the existing event_inventory results so the frontend can query them
directly without re-running the archive scripts.

The heat-spell definitions used here match the existing Phase-3 event inventory:
  - A heat spell begins on the third consecutive day where T_max > 32Â°C (or
    station-specific threshold) and the near-surface soil temperature anomaly
    exceeds 2 Â°C above the rolling-7-day reference.
  - Depths: 5, 10, 20, 50, 100 cm.
  - Anomaly = ST - rolling_ref where rolling_ref is the centred-30-day mean of
    the same hour-of-day over the reference period.

All metrics are drawn from the saved CSVs; no raw re-computation is done here
(heavy archive scripts stay in scripts/08_forecast_benchmark/).
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ..data.loader import (
    load_event_inventory, load_station_all_years, slice_window,
    DEPTHS_CM, RESULTS_DIR
)

# â”€â”€ Anomaly computation (rolling reference, online) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
WINDOW_H = 24 * 30   # 30-day window (hours) for rolling reference

def compute_anomaly(df: pd.DataFrame, depth_cm: int,
                    window_h: int = WINDOW_H) -> pd.Series:
    """
    Temperature anomaly at `depth_cm` relative to a trailing rolling mean.

    Uses a trailing (causal) window so the reference never uses future data.
    Returns NaN where the soil temperature column is missing.
    """
    col = f"ST_{depth_cm}cm"
    if col not in df.columns:
        raise KeyError(f"Column {col} not found")
    series = df[col].copy()
    rolling_ref = series.rolling(window=window_h, min_periods=window_h // 4).mean()
    return series - rolling_ref


def anomaly_df(df: pd.DataFrame,
               depths: List[int] = DEPTHS_CM,
               window_h: int = WINDOW_H) -> pd.DataFrame:
    """Return a DataFrame of anomalies at all depths."""
    out = {}
    for d in depths:
        try:
            out[f"anom_ST_{d}cm"] = compute_anomaly(df, d, window_h)
        except KeyError:
            pass
    return pd.DataFrame(out, index=df.index)


# â”€â”€ Event-level metrics from the saved inventory â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def events_for_station(station: str,
                        results_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    """Return event inventory rows for one station."""
    inv = load_event_inventory(results_dir)
    return inv[inv["station"] == station].copy().reset_index(drop=True)


def peak_metrics(events: pd.DataFrame) -> pd.DataFrame:
    """
    Extract depth-specific peak warming and timing from the event inventory.

    Returns a tidy long-form DataFrame with columns:
      station, event_idx, depth_cm, peak_anom_C, peak_day, therm_day
    """
    rows = []
    for idx, row in events.iterrows():
        for d in DEPTHS_CM:
            pa_col  = f"peakanom{d}"
            td_col  = f"therm{d}_day"
            if pa_col in row.index:
                rows.append({
                    "event_idx": idx,
                    "station":   row.get("station", ""),
                    "start":     row.get("start"),
                    "end":       row.get("end"),
                    "depth_cm":  d,
                    "peak_anom_C": row[pa_col],
                    "therm_day": row.get(td_col, np.nan),
                    "n_days":    row.get("n_days", np.nan),
                    "Tmax_anom": row.get("Tmax_anom", np.nan),
                })
    return pd.DataFrame(rows)


def depth_response_summary(events: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate peak anomaly and thermal-lag (therm_day) by depth, across events.

    Returns a summary with mean, median, std per depth.
    """
    pm = peak_metrics(events)
    pm = pm.dropna(subset=["peak_anom_C", "depth_cm"])
    summary = (pm.groupby("depth_cm")
               .agg(
                   mean_peak_anom_C=("peak_anom_C", "mean"),
                   median_peak_anom_C=("peak_anom_C", "median"),
                   std_peak_anom_C=("peak_anom_C", "std"),
                   mean_therm_day=("therm_day", "mean"),
                   n_events=("peak_anom_C", "count"),
               )
               .reset_index())
    return summary


# â”€â”€ Window data for a specific heat spell â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def heatspell_window(station: str, event_row: pd.Series,
                     hours_before: int = 168,
                     hours_after: int  = 72) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Return (obs_df, anom_df) for a time window around a single heat-spell event.

    obs_df  : raw ST/SM/P observations
    anom_df : temperature anomalies at each depth (trailing-mean reference)

    If the NPZ data is not available, returns empty DataFrames.
    """
    start = pd.Timestamp(event_row["start"]) if pd.notna(event_row.get("start")) else None
    if start is None:
        return pd.DataFrame(), pd.DataFrame()

    try:
        full_df = load_station_all_years(station)
    except FileNotFoundError:
        return pd.DataFrame(), pd.DataFrame()

    # Compute anomalies over full series first (needs context)
    anoms = anomaly_df(full_df)

    obs   = slice_window(full_df,  start, hours_before, hours_after)
    anoms = slice_window(anoms, start, hours_before, hours_after)
    return obs, anoms


# â”€â”€ Canonical research findings â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
RESEARCH_FINDINGS = [
    {"id": "depth_attenuation",
     "title": "Heat anomalies become smaller with depth",
     "text": ("Across the 1,802 primary-definition heat-spell events at 39 stations, the mean peak soil-temperature "
              "anomaly falls from about 3.7 C at 5 cm to 3.2, 2.7, 1.9 and 1.2 C at 10, 20, 50 and 100 cm. "
              "Mean timing of the thermal response is later at 50 cm (about 6.0 days) than at 5 cm (about 4.5 days), "
              "but the 100 cm mean (about 4.9 days) is not later: it only counts events where a response was observed "
              "before the event was interrupted, so the lag at depth is censored and is not claimed to increase monotonically."),
     "source": "results/03_phase3_events_and_pilotA/event_inventory.csv (variant = primary); recomputed by depth_response_summary()"},
    {"id": "moisture_diffusivity",
     "title": "A shared simple moisture-diffusivity relationship did not transfer consistently between stations",
     "text": ("Station-level diffusivity estimates from the observed temperature waves did not follow one common "
              "moisture relationship across stations (see the layered and identifiability diagnostics)."),
     "source": "results/04_layered_diagnostic, results/05_identifiability_diagnostic"},
    {"id": "forecast_motivation",
     "title": "Environmental forecasting and local cable disturbance are modelled separately",
     "text": ("These findings motivated forecasting the observed background conditions (USCRN depths) separately "
              "from modelling the local heating and moisture disturbance around the cable."),
     "source": "project synthesis V4"},
    {"id": "sand_drying",
     "title": "Strong near-cable sand drying is not reproduced",
     "text": ("In the Darmstadt MF_III experiment the near-cable sand moisture falls from about 11 % toward 0 % over "
              "840 h. The current reduced transport model does not reproduce this, and the dry-range hydraulic "
              "conductivity it uses is an extrapolated fit, not a measurement. The cause has not been isolated."),
     "source": "Darmstadt MF_III reconstruction; local_moisture_transport.py"},
]


if __name__ == "__main__":
    stations_ev = load_event_inventory()["station"].unique()
    s = stations_ev[0]
    ev = events_for_station(s)
    print(f"\n{s}: {len(ev)} events")
    pm = peak_metrics(ev)
    print(pm.head())
    summary = depth_response_summary(ev)
    print(summary)


