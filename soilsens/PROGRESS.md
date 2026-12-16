# SoilSens Autonomous Research Progress (`soilsens/PROGRESS.md`)

Last updated: 2026-12-16 22:42 IST
Repository: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting` (branch `main`)
**Rule:** Never push from the agent; the user pushes manually (`git push origin main`).

---

## Overall Progress Summary

| Priority & Task | Status | Key Outcome / Result |
|---|---|---|
| **P0.1** Test suite verification | **DONE** | **79 / 79 tests passed**, 0 failed, 0 skipped (21.2–26.5 s total across `soilsens/tests` + `proposal/code/07_local_ground_model`). Re-verified after PCHIP smooth retention/conductivity update (`18 passed` in `test_hydro.py` + `test_coupled.py`). |
| **P0.2** Darmstadt `MF_III` Config II evaluator | **DONE (base 9/9)** | Implemented `soilsens/experiments/darmstadt/mf_iii_coupled.py` using strictly same-run `MF_III_CL_LOAD_II`, `MF_III_CL` weather, sheath targets, and same-run moisture (`t = 0..648 h`, scored `24..648 h`, 96 h warm-up). All 9 runs (`sand`, `silt`, `loam` × `thermal_only`, `liquid`, `liquid_vapour`) completed (`mf_iii_summary_base.csv`). Controlled discrepancy-sensitivity sweeps pending. |
| **P0.3** Matched coupled ampacity pilot | **PARTIAL (18/24 converged)** | Built parallel resumable runner `soilsens/experiments/coupled/run_matched.py` + `specs_pilot.json` (3 stations × 4 env modes × 2 physics modes). All 12 `thermal_only` runs converged (`ok`); 6/12 `liquid_vapour` runs converged (`ND_Northgate_5_ESE` 4/4, `AR_Batesville_8_WNW` 2/4 after C1 PCHIP retention smoothing); 6/12 hit `HydroConvergenceError` at far-field boundary cells (`OK_Goodwell_2_SE` 4/4, `AR_Batesville_8_WNW` 2/4). |
| **P0.4** Initial uncertainty & sensitivity runs | **PENDING** | Waiting on boundary-cell Newton damping fix so coupled runs converge reliably across stations. |
| **P1.5** Chronological split leakage audit & check | **AUDITED (fix pending)** | `protocol_audit.json` verified: 39/14,069 train issues (0.28%) cross into 2016 val; 37/6,711 val issues (0.55%) cross <=72 h into Jan 2018; causal perturbation test passed (`max_abs_diff = 0.0` across 36 issues). Strict purge-gap check/retrain pending. |
| **P1.6** Forecasting inference integration | **DONE** | `soilsens/src/forecasting/inference.py` now serves 25 explicit saved models: `persistence`, `GRU_V1..V4` (original 18-ep), `GRUs_V1..V4_s20260001..3` (<=60-ep multiseed), `GRUens_V1..V4` (3-seed ensemble mean), and `LGBM_V1..V4` (persisted LightGBM). Tested and verified. |
| **P1.7** Complete forecasting evaluation | **PARTIAL** | 716-event identical benchmark vs `B1`/`C2` refreshed with all 3 GRU seeds + LightGBM (`identical_event_vs_baselines.csv`). Common-mask moisture evaluation table & RECON diagnostic separation table pending. |
| **P1.8** Forecast ablation (`V1..V4`) -> ampacity | **PENDING** | Ready to run via `run_matched.py` once coupled boundary convergence fix is applied. |
| **P2.9–P2.12** Expanded matched, climate, installation & uncertainty | **PENDING** | Infrastructure (`build_cfg2d`, `apply_scenario`, `with_residual`, `run_matched.py`) is built; batch execution pending. |
| **P3** Consolidated research report & figures | **PENDING** | Scheduled after P1–P2 batch runs. |

---

## Actual Experimental Results Obtained So Far

### 1. Darmstadt `MF_III` Configuration II (Same-Run Evaluation, Scored Hours 24–648, `n = 3,716` steps)
Saved in `soilsens/results/darmstadt/mf_iii_summary_base.csv` (3,290 cells, `dt = 0.25 h`, `h_fine = 6 mm`, two energised MV trefoils = 6 cables, sheath target):

| Bedding | Physics Mode | Sheath MAE (°C) | Sheath Bias (°C) | Sheath RMSE (°C) | Moisture MAE (m³/m³) | Measured Drying Drop | Model Drying Drop | Runtime (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Silt** | `thermal_only` | 9.70 | -9.70 | 9.86 | 0.017 | 0.031 | 0.000 | 5.6 |
| **Silt** | `liquid` | 9.70 | -9.70 | 9.86 | 0.017 | 0.031 | 0.000 | 54.9 |
| **Silt** | `liquid_vapour` | 9.85 | -9.85 | 10.01 | 0.018 | 0.031 | 0.0003 | 62.9 |
| **Sand** | `thermal_only` | 20.16 | -20.16 | 21.67 | 0.089 | 0.106 | 0.000 | 5.8 |
| **Sand** | `liquid` | 20.17 | -20.17 | 21.69 | 0.089 | 0.106 | 0.000 | 47.3 |
| **Sand** | `liquid_vapour` | 21.12 | -21.12 | 22.57 | 0.086 | 0.106 | 0.0004 | 69.7 |
| **Loam** | `thermal_only` | 28.68 | -28.68 | 28.73 | 0.005 | 0.008 | 0.000 | 5.9 |
| **Loam** | `liquid` | 28.68 | -28.68 | 28.73 | 0.005 | 0.008 | 0.000 | 48.0 |
| **Loam** | `liquid_vapour` | 29.06 | -29.06 | 29.11 | 0.004 | 0.008 | 0.0014 | 69.0 |

**Key scientific observations:**
- Consistent with V4's reported qualitative pattern (V4 quoted MAEs: silt 11.86 °C, sand 21.48 °C, loam 30.23 °C), the new solver exhibits systematic negative sheath-temperature bias (~9.7–9.9 °C in silt, ~20.2–21.1 °C in sand, ~28.7–29.1 °C in loam) and does **not** reproduce the strong near-cable sand drying (`measured_drying_drop = 0.106` vs `model_drying_drop = 0.0004`).
- Adding vapour transport slightly cools the cable sheath by ~0.15–0.95 °C via latent phase-change heat export without triggering runaway dry-out at the inter-trefoil probe.

### 2. Matched Coupled Ampacity Pilot (`soilsens/results/coupled/pilot.jsonl`)
- **`ND_Northgate_5_ESE` (`2018-05-25 08:00`)** — All 8 runs converged (`ok`):
  - `thermal_only` $I^*$: Fixed `584.5 A`, Persistence `582.5 A`, `GRUens_V3` `581.3 A`, Observed-future reference `580.3 A` (`GRUens_V3` error `+1.0 A` vs Persistence `+2.3 A` and Fixed `+4.2 A`).
  - `liquid_vapour` $I^*$: Fixed `581.3 A`, Persistence `579.0 A`, `GRUens_V3` `577.4 A`, Observed-future reference `576.1 A` (`GRUens_V3` error `+1.3 A` vs Persistence `+2.9 A` and Fixed `+5.2 A`; local hydrothermal coupling lowers $I^*$ by **~3.9–4.2 A** consistently across all modes).
- **`AR_Batesville_8_WNW` (`2018-05-09 08:00`)** — 4/4 `thermal_only` converged (`I* = 555.9–558.1 A`, Observed `557.1 A`, `GRUens_V3` `557.4 A` [error `+0.3 A`]); 2/4 `liquid_vapour` converged after switching `HydraulicMaterial` from piecewise-linear tables to smooth $C^1$ PCHIP splines with exact Newton-polished inverse (`Persistence 555.5 A`, `GRUens_V3 554.2 A`, ~2.6–3.2 A below `thermal_only`).
- **Newton boundary kink diagnosis (`hydro.py`)**: Piecewise-linear retention/K tables caused Newton line-search cycling across table segment kinks. Replacing them with $C^1$ monotone PCHIP interpolants + Newton-polished `psi_of(theta)` resolved initial-step failures, but time-varying Dirichlet head boundaries (`far_head(y, t)`) on the outer column (`j=0, 46`) still stall line-search in `OK_Goodwell_2_SE` and 2 `AR_Batesville_8_WNW` runs when `dGb/du` is stiff at boundary cells. Next fix: evaluate boundary conductance `Gb` semi-implicitly (or damp boundary head updates / relax line-search to non-monotone Armijo / L2 residual norm).

---

## Exact Commands to Resume Execution

1. **Verify full test suite:**
   ```powershell
   cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting
   python -m pytest soilsens/tests proposal/code/07_local_ground_model -q
   ```
2. **Fix boundary Newton line-search in `soilsens/src/physics/hydro.py`** (use L2 residual norm in backtracking line-search instead of L-infinity max-cell norm, or lag `dGb_` at Dirichlet head boundary faces, then test with `python soilsens/scripts/_scratch/debug_fail_case2.py OK_Goodwell_2_SE "2018-05-29 08:00:00"` and re-run the remaining 6 specs in `pilot.jsonl`).
3. **Complete P0.2 sensitivity checks on `MF_III` & P0.4 initial sensitivity runs**, commit P0, then proceed through P1.5 (strict purge-gap split check), P1.7 (common-mask moisture tables), P1.8 (`V1..V4` ampacity ablation), P2, and P3.
