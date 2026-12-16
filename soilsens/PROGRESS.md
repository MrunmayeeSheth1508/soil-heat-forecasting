# SoilSens progress and handoff (`soilsens/PROGRESS.md`)

Last updated 2026-12-17 01:51 IST. Repo: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`, branch `main`. **Never push from an agent; the user runs `git push origin main`.**
Governing spec: `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf`. Requirement-by-requirement status: [V4_TRACEABILITY.md](V4_TRACEABILITY.md). This file is written so another agent can resume without the chat.

## 0. Environment
- Windows, PowerShell (no heredocs, `;` not `&&`). Python 3.12 system install (torch, lightgbm, scikit-learn, scipy, pandas, pytest).
- Large generated arrays are gitignored where noted (`soilsens/models/cache_purged/*.npz`; rebuild with `train_purged.py build`). `soilsens/models/cache/*.npz` and `data/phase3_processed_hourly/*.npy` (390 arrays) ARE tracked.

## 1. Dependencies for any experiment
- USCRN hourly arrays `data/phase3_processed_hourly/<STATION>_<YEAR>.npy` (22 cols).
- Cached forecast sets `soilsens/models/cache/{train,val,eval_all,eval_spell}.npz`, `scaler.pkl`; purged sets `soilsens/models/cache_purged/`.
- Checkpoints: `soilsens/models/gru_V1..V4.pt` (original), `models/multiseed/gru_V*_s2026000{1,2,3}.pt` (unpurged historical 3-seed), `models/lgbm/lgbm_V*.pkl`, `models/purged/` (`gru_V1..V4.pt` + `lgbm_V1..V4.pkl`, **1 seed `20260001` only**; plus `gru_V3_geoholdout33.pt` + `lgbm_V3_geoholdout33.pkl`).
- Inference ids (`soilsens/src/forecasting/inference.py`): `GRUp_V1..V4`, `LGBMp_V1..V4` (`purged_corrected`, single seed), `GRU_V1..V4`, `GRUens_V1..V4`, `LGBM_V1..V4` (`unpurged_historical`), plus `+PM` suffix on any learned model (e.g., `GRUp_V3+PM`) for learned T + causal persistence moisture.
- Darmstadt data: `SoilSens_Ampacity_Dataset/` (beside `proposal/`), solver code `proposal/code/07_local_ground_model/`.
- Case lists: `soilsens/results/coupled/case_admissibility.csv`, `case_features.csv`, `case_strata.csv`.

## 2. Completed work and where its results are
| Item | Result files | Headline |
|---|---|---|
| Tests | `soilsens/tests`, `proposal/code/07_local_ground_model` | **104 passed in 40.86 s** (`python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider`). Includes 13 tests in `test_forecast_data.py` verifying zero V1/V2 leakage, V3/V4 prefix parity, purged split boundary audit, empty-target exclusion, and `+PM` parity. |
| Purged GRU & LGBM retraining | `models/purged/{gru_V1..V4.pt, lgbm_V1..V4.pkl}`, `results/forecast/purged/purged_gru_summary.csv` | All 4 purged GRUs (`1 seed = 20260001` each) finished early-stopping cleanly before the 60-epoch cap (`V1` ep37/45 val 1.217; `V2` ep41/49 val 1.184; `V3` ep41/49 val 0.791; `V4` ep36/44 val 0.792) and all 4 purged LGBMs finished. **Single-seed limitation:** historical 3-seed spread is NOT a substitute for purged multi-seed replication. |
| 6-station held-out geographic transfer | `models/purged/{gru,lgbm}_V3_geoholdout33.pt|pkl`, `results/forecast/geographic_transfer/geo_transfer_*.csv` | Trained on 33 stations only (purged) and tested on 6 excluded stations (`eval_all` 2,672 issues, `eval_spell` 120 issues): held-out `GRU_V3` T MAE `0.8381 °C` (`+0.0749 °C` vs `0.7632 °C` in-network 39-station `GRU_V3`), beating `persistence` (`1.4345 °C`) and held-out `LGBM_V3` (`1.0215 °C`); moisture persistence (`0.0085`) beats held-out `GRU_V3` (`0.0137`) and `LGBM_V3` (`0.0105`). |
| Population attrition & coverage | `results/forecast/population_attrition.csv`, `population_coverage_by_depth.csv` | Explicitly documents 39 stations -> 1,907 spells -> 973 dev / 716 val (38 stn, 99 clusters) -> 536 5-depth moisture-admissible spells (534 in 716 intersection) -> 20 stratified cases; and unpurged vs purged 5-depth counts. |
| Common-mask forecast eval (33 models) | `results/forecast/common_mask/eval_{all,spell}_*.csv` | Includes purged GRUs/LGBMs, station-level CSVs (`eval_*_by_station.csv`), and stepwise V1->V2->V3->V4 contrasts (`_paired_differences.csv`). |
| Original 716-event benchmark hierarchy | `results/forecast/identical_event_{vs_baselines,cumulative_24_48_72,stepwise_ablations,strata,by_station}.csv` | Compares purged `GRUp`/`LGBMp` and historical GRUs/LGBMs against `B1, B2, C1, C2, C3`, and diagnostic oracle `RECON` on identical 716 events (99 date clusters). `55_forecast_verification.py` re-executed: `ALL VERIFICATION CHECKS PASSED`. |
| Empirical forecast interval coverage | `results/forecast/uncertainty/interval_coverage_{overall,by_depth,by_lead_window}.csv` | 50/80/90% residual quantiles calibrated on purged 2017 `val` and evaluated out-of-sample on `eval_all` and `eval_spell`. |
| Expanded matched coupled runs (partial preserved) | `results/coupled/expanded.jsonl` (**203/360**), `expanded2.jsonl` (**181/320**), `expanded_*.csv` | See Section 4. `SD_Pierre_24_S` liquid-vapour runs hit severe nested sub-stepping delays (`wet20=0.399 > sand theta_s=0.391`) and `expanded`/`expanded2` were stopped cleanly after preserving `203` + `181` rows. |
| Phase 4–5 suite (`specs_phase45.json`) | `results/coupled/phase45.jsonl` (running: 100/332), `results/coupled/phase45/{domain_independence,physics_feedback_comparison,pure_temp_ablation_pm}.csv` | `domain_independence` (`12/12`), `physics_feedback` (`40/40`), and `pure_temp_ablation_pm` (`20/20`) complete; engineering installations, SDG 13 climate stress, surface exchange, and residual uncertainty running. |
| Darmstadt consolidation (MF_III, MF_IV, SF V/VI) | `results/darmstadt/darmstadt_all_configs_master.csv` (+ `mf_iii_*.csv`, `hypothesis_*.csv`) | Strictly separates MF_III Config II (6 cables, sheath+VWC), MF_IV (single trefoil, conductor), and SF V/VI (air/grout duct, conductor+pipe) without mixing runs. Prescribing measured near-cable VWC (`<10 cm`) halves MF_III sand sheath MAE (`20.19 -> 9.69 °C`); silt (`9.82 °C`) and loam (`28.69 °C`) unchanged. |
| Analytical steady-state reference | `results/coupled/iec_steady_reference_comparison.csv` | 130 analytical Kennelly steady-state rows across sizes, depths, backfills, direct vs ducted (**benchmark reference only; NOT certified IEC 60287 compliance**). |

## 3. Latest Priority 1 Forecasting Results (`purged_corrected`, single seed vs historical & baselines)
- **Common-mask `eval_all` (17,999 issues, pooled 5 depths, leads 1–72 h):**
  - *Temperature MAE (°C):* persistence `1.0761`; `LGBMp V1..V4` `0.7106–0.7175`; `GRUp V1..V4` (1 seed) `0.6451, 0.6339, 0.6330, 0.6443` (vs historical 3-seed ens `0.6401, 0.6295, 0.6293, 0.6318`).
  - *Moisture MAE ($\text{m}^3/\text{m}^3$, common persistence mask):* **persistence `0.0104` beats all learned models overall**: `LGBMp_V4 0.0110`, `GRUp_V4 0.0126`, `LGBMp_V3 0.0120`, `GRUp_V3 0.0132`, while V1/V2 (`~0.074–0.078`) cannot track un-conditioned moisture.
- **Identical 716-event benchmark (T20 / T50, mean & [median] MAE °C from `identical_event_vs_baselines.csv`):**
  - *20 cm:* `C1 0.963 [0.704]`, `C3 0.963 [0.704]`, `C2 0.941 [0.673]`, `B2 0.865 [0.708]`, `B1 0.860 [0.740]`, `LGBMp_V3 0.632 [0.525]`, `GRUp_V1 0.606 [0.496]`, `GRUp_V2 0.611 [0.510]`, `GRUp_V3 0.579 [0.456]`, `GRUp_V4 0.587 [0.467]`; non-operational oracle `RECON 0.389 [0.262]`. `GRUp_V3` beats `C2` by `+0.362 °C` (`95% CI [0.295, 0.439]`).
  - *50 cm:* `B2 0.457 [0.352]`, `C3 0.450 [0.334]`, `C1 0.445 [0.333]`, `C2 0.433 [0.316]`, `B1 0.395 [0.274]`, `LGBMp_V3 0.303 [0.219]`, `GRUp_V3 0.295 [0.186]` (`+0.100 °C` over B1, `95% CI [0.071, 0.130]`; matches oracle `RECON 0.295 [0.198]`).
  - *Stepwise ablations (purged GRU on 716 events):* at 20 cm, `V1->V2` (`-0.005 °C`, NS), `V2->V3` (`+0.032 °C`, `[0.011, 0.049]`), `V3->V4` (`-0.008 °C`, NS). On `eval_all` all-depths, rainfall `V1->V2` improves T at 10–100 cm while moisture history (`V4 vs V3`) slightly hurts shallow 5/10 cm T (`-0.033 / -0.019 °C`).
- **Out-of-sample Empirical Coverage (calibrated on purged 2017 `val`):**
  - `GRUp_V3+PM` temperature coverage (50/80/90% nominal): `49.1% / 78.5% / 88.4%` on `eval_all` (90% width `2.65 °C` vs `3.83 °C` persistence) and `47.7% / 78.5% / 88.7%` on `eval_spell` (90% width `2.64 °C`). Persistence moisture component coverage: `55.9% / 82.4% / 91.1%` on `eval_all` and `62.7% / 86.6% / 93.1%` on `eval_spell`.

## 4. Coupled Assessment & Numerical Verification Findings (Observed)
- **Matched expanded runs (`expanded.jsonl` 203/360 + `expanded2.jsonl` 181/320, `n=9` completed `liquid_vapour` cases across `dry`/`hot`/`moist`):**
  - Mean `|I* - I*_obs_ref|`: `fixed_reference 2.89 A` (`100%` overestimate), `persistence 2.74 A`, `LGBMp_V3 1.45 A`, `LGBMp_V4 1.43 A`, **`GRUp_V3 1.031 A`**, **`GRUp_V3+PM 1.031 A`** (difference `-0.000 A`, proving forecast ampacity benefit comes from **temperature prediction** while learned vs persistence moisture makes negligible difference in the reduced local model).
  - Uninformed `GRUp_V1/V2` and `fixed_reference` experience occasional `HydroConvergenceError` in `liquid_vapour` on near-saturated winters (`MO_Chillicothe`, `NE_Lincoln`, `TX_Port_Aransas`) because discontinuously jumping boundary moisture across `theta_s` stresses the sequential coupling.
- **Phase 4–5 initial completed groups (`results/coupled/phase45/`):**
  - `domain_independence.csv` (`12/12`): `2.5x2.5`, `3.5x3.0`, `5.0x4.5`, and `6.5x5.5 m` domains agree within `±1.88 A` across 3 USCRN cases (with `2.5x2.5` and `6.5x5.5` matching identically to `0.000 A`; minor `1–1.9 A` shifts reflect outer coarse mesh grid snapping rather than boundary truncation). Still limited to 3 reference cases.
  - `physics_feedback_comparison.csv` (`40/40`): `thermal_only` vs `liquid_only` vs `liquid_vapour` vs `liquid_vapour+thermalliq` across 5 strata: `liquid_only` vs `liquid_vapour` differ by `<= 0.30 A`, `thermal_liquid` shifts by `<= 0.53 A`, whereas `liquid_vapour - thermal_only` spans `+1.34 A` (dry `RI_Kingston`) to `-11.28 A` (moist `CO_Montrose`).
  - `pure_temp_ablation_pm.csv` (`20/20`): isolating temperature forecasts with identical persistence moisture keeps `|I* - I*_obs_ref| <= 1.29 A` across `V1..V4+PM`.

## 5. RUNNING / PENDING
- **Currently running (`task-6911`):** `python -W ignore soilsens/experiments/coupled/run_matched.py --specs soilsens/results/coupled/specs_phase45.json --out soilsens/results/coupled/phase45 --workers 6` (`100/332` done at 01:50 IST; in `install_depth` / `install_cable_size`; `loading_and_warmup`, `install_*`, `climate_stress`, `surface_rain_evap`, `uncertainty_residuals`, `ranking_stability` queued in the same process).
- **Pending after `task-6911` completes:**
  1. Note: existing `summarize_phase45.py` has a `KeyError: 'multiplier'` on `loading_and_warmup` if `shape` runs return `no_upper_bracket` without a `multiplier` column, unless `phase45.jsonl` finishes or `loading_and_warmup` populates it (or inspect CSV outputs directly).
  2. Run `generate_figures_and_tables.py` (without editing code unless user requests, or inspect any missing keys) and write final `soilsens/RESULTS_REPORT.md` + final `V4_TRACEABILITY.md` commit.

## 6. Key Deviations from V4 & Limitations (Explicitly Maintained)
1. **Single-seed purged GRUs:** `models/purged/gru_V1..V4.pt` each use one seed (`20260001`). Historical three-seed runs (`models/multiseed/`) use the unpurged split and cannot substitute for corrected-protocol multi-seed replication.
2. **Fixed validation split vs. blocked CV:** Training/early-stopping uses fixed chronological purged `2012–2015` train / `2016–2017` val (or `2017` val in original cache) rather than V4 blocked-fold CV (`run_geographic_transfer.py` adds a 6-station spatial holdout).
3. **Anchor-lead LightGBM:** 80 regressors/variant linearly interpolated over lead instead of 720 direct models.
4. **2D solver electrical loss scope:** Screen loss factor (`lambda1`) and dielectric loss (`W_d`) remain **unsupported** in `cross_section_thermal_solver.py` (only `radial_thermal_solver.py` and analytical `iec_steady_reference.py` include them).
5. **Analytical Kennelly steady-state reference:** `iec_steady_reference_comparison.csv` is an analytical benchmark reference only, **NOT** certified IEC 60287/60853 compliance or operational rating.
6. **Domain-size independence scope:** Checked across 3 USCRN reference installations (`domain_independence.csv`), showing `±1.88 A` outer grid-step variation; full domain-size sensitivity across deeper/longer durations or different soil proxies remains limited.
7. **Other maintained boundaries:** V4 continuation bundle (`55` tests) is not in repo; native USCRN hydraulics are a Darmstadt proxy; closed surface unless `use_surface=True`; no experimental validation claimed (`MF_III` sand drying not reproduced without prescribed moisture); observed-future runs are model references, not measured ampacities; ~26% candidate heat-spell attrition due to missing moisture; no operational/utility-certification or guaranteed ampacity-gain claim.
