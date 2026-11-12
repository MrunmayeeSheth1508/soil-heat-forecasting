# SoilSens Dataset Dictionary

> Generated for: `soilsens/` Phase 2 research prototype  
> Archive format: NumPy `.npy`, shape `(N_hours, 22)` per station  
> Time basis: hourly UTC, contiguous 2012–2021

---

## Phase 3 Station Archive (`data/processed/phase3_all_stations/*.npy`)

Each file is named `<STATION_ID>.npy` and contains a 2D array of shape
`(N_hours, 22)`. The 39 stations are a subset of USCRN with continuous
multi-depth records.

| Column index | Field name | Unit | Sentinel | Notes |
|---|---|---|---|---|
| 0 | WBAN | — | — | Station WBAN number |
| 1 | UTC_DATE | YYYYMMDD | — | UTC calendar date integer |
| 2 | UTC_TIME | HHMM | — | UTC hour and minute |
| 3 | LST_DATE | YYYYMMDD | — | Local standard date |
| 4 | LST_TIME | HHMM | — | Local standard time |
| 5 | CRX_VN | — | — | Data logger version |
| 6 | P_CALC | mm/h | -9999 | Calculated precipitation (hourly) |
| 7 | T_HR_AVG | °C | -9999 | Hourly mean air temperature at 1.5 m |
| 8 | T_MAX | °C | -9999 | Maximum air temperature (hour) |
| 9 | T_MIN | °C | -9999 | Minimum air temperature (hour) |
| 10 | SM_5 | m³/m³ | -99 | Soil moisture at 5 cm depth |
| 11 | SM_10 | m³/m³ | -99 | Soil moisture at 10 cm depth |
| 12 | SM_20 | m³/m³ | -99 | Soil moisture at 20 cm depth |
| 13 | SM_50 | m³/m³ | -99 | Soil moisture at 50 cm depth |
| 14 | SM_100 | m³/m³ | -99 | Soil moisture at 100 cm depth |
| 15 | ST_5 | °C | -9999 | Soil temperature at 5 cm depth |
| 16 | ST_10 | °C | -9999 | Soil temperature at 10 cm depth |
| 17 | ST_20 | °C | -9999 | Soil temperature at 20 cm depth |
| 18 | ST_50 | °C | -9999 | Soil temperature at 50 cm depth |
| 19 | ST_100 | °C | -9999 | Soil temperature at 100 cm depth |
| 20 | SOLAR | W/m² | -9999 | Hourly solar radiation (average) |
| 21 | RH | % | -9999 | Relative humidity at 1.5 m |

> [!NOTE]
> Sentinel values (-9999 for temperature/radiation/humidity, -99 for soil moisture)
> indicate missing or failed sensor readings. These are **not** replaced by NaN in the
> raw archive; the loader (`soilsens/src/data/loader.py`) applies the masks.

---

## Forecast Evaluation Archive (`soilsens/models/cache/`)

| File | Contents | Notes |
|---|---|---|
| `train.npz` | Training windows (2012–2017) | `X` shape `(N_issues, 168, n_features)`, `y` shape `(N_issues, 72, 10)` |
| `val.npz` | Validation windows (2017–2018) | Same format |
| `eval_all.npz` | Full evaluation set (2018–2021) | Daily 08:00 issues, stride 3 |
| `eval_spell.npz` | Heat-spell evaluation issues | Subset of `eval_all` at heat-spell times |
| `scaler.pkl` | StandardScaler for features | Fitted on training set only |
| `build_info.json` | Archive construction metadata | Stations, date ranges, feature list |

### Feature ordering (n_features = 11 per time step)

`[ST_5, ST_10, ST_20, ST_50, ST_100, SM_5, SM_10, SM_20, SM_50, SM_100, P_CALC]`

> GRU V1 uses `[ST_5..ST_100, T_HR_AVG, SOLAR, RH, sin_doy, cos_doy]` (temperature +
> calendar + met). V2 adds `P_CALC`. V3 adds current 24-hour moisture. V4 adds full
> moisture history. The exact feature vectors are defined in `soilsens/src/forecasting/data.py`.

### Target ordering (10 targets per horizon step)

`[ST_5, ST_10, ST_20, ST_50, ST_100, SM_5, SM_10, SM_20, SM_50, SM_100]`

---

## Assessment Run Archive (`soilsens/results/runs/<run_id>/`)

Each assessment run produces four files:

| File | Contents |
|---|---|
| `config.json` | Full run configuration (station, issue, mode, model, installation, loading) |
| `result.json` | Scalar results: `I_star_A`, `T_limit_C`, `proposed_A`, `run_id`, `status`, `search`, `verification`, `scope` |
| `background_series.csv` | Hourly background temperature at cable burial depth: `t_h`, `T_background_C` |
| `trajectory_at_limit.csv` | Conductor and regional temperatures at `I_star_A`: `t_h`, `T_conductor_C`, `T_background_C`, ... |
| `trajectory_proposed.csv` | Same at proposed constant load |

---

## Darmstadt Validation Archive (`proposal/results/darmstadt_validation_v2_rev1/`)

| File | Scenario | Notes |
|---|---|---|
| `mf_iii_loam.csv` | MF_III, loam | Measured vs calculated sheath/conductor T |
| `mf_iii_sand.csv` | MF_III, sand | Sand near-cable drying is not reproduced |
| `mf_iii_silt.csv` | MF_III, silt | |
| `mf_iv_sand.csv` | MF_IV, sand | Conductor error 22-36 °C unexplained |
| `mf_iv_loam.csv` | MF_IV, loam | |
| `mf_iv_silt.csv` | MF_IV, silt | |
| `mf_iv_fluidized_backfill.csv` | MF_IV, fluidised | |
| `sf_V.csv` | SF_V | Single-circuit trefoil |
| `sf_VI.csv` | SF_VI | Single-circuit trefoil |
| `validation_v2_summary.csv` | All scenarios | MAE, bias per scenario |
| `sensors_used.csv` | — | Lists which measured sensors are targets |

---

## Key Limitations

> [!WARNING]
> - **GRU V2–V4** hit the 18-epoch training cap and may not be fully converged.
> - **Local moisture** is a prescribed scenario (`theta_bf`, `theta_ns`), not a transport result.
> - **MF_IV sand** conductor errors (22–36 °C) and strong near-cable drying are not reproduced.
> - **R_far = 2×L** is a steady-resistance approximation for the radial model's outer boundary.
> - **Ampacity figures** are for the specific scenario described; do not generalise without re-running.
