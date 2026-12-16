# SoilSens Autonomous Research Progress (`soilsens/PROGRESS.md`)

Last updated: 2026-12-17 00:02 IST
Repository: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting` (branch `main`)
**Rule:** Never push from the agent; the user pushes manually (`git push origin main`).

---

## Status by Priority

| Task | State | Summary |
|---|---|---|
| **P0.1** Test suite verification | **DONE (100%)** | **91 / 91 tests passed** (`0 failed, 0 skipped`, `22.6 s`), including 12 new hydraulic table/inverse/derivative regression tests in `soilsens/tests/test_hydro_tables.py`. |
| **P0.2** Darmstadt `MF_III` Config II & sensitivity | **DONE (100%)** | Base 9/9 (`mf_iii_summary_base.csv`), final-table `base2` 9/9, and **15 one-at-a-time sensitivity variants** across sand, silt, loam (**57/57 runs `ok`**, `soilsens/results/darmstadt/mf_iii_sensitivity.csv`). |
| **P0.3** Matched coupled ampacity pilot | **DONE (100%)** | **24 / 24 runs `ok`** on final physics (`soilsens/results/coupled/pilot.jsonl`, `pilot_table.csv`). Zero solver failures after fixing retention-plateau capacity spikes. Unresolved upper-bracket candidates (`715 A`, `880 A`) audited and verified harmless (`I*` and `I*+1 A` resolved). |
| **P0.4** Initial sensitivity, uncertainty & mesh convergence | **DONE (100%)** | **107 / 108** one-at-a-time parameter + 6 dev forecast-residual trajectory runs `ok` (`sens.jsonl`, `sens_table.csv`; 1 corner `OK_Goodwell_2_SE Kscale_10` retained as `solver_failure` after retry). **24 / 24** mesh convergence runs `ok` (`mesh.jsonl`, `mesh_table.csv`, `0.75x–3.0x` thermal-only, `1.0x–2.0x` coupled). |
| **P1.5** Chronological split leakage | **IN PROGRESS (Dataset built & audited; retrain next)** | Purged dataset cache built (`soilsens/models/cache_purged/`, `.npz` gitignored and regenerable via `python soilsens/scripts/train_purged.py build`) and audited (`soilsens/results/forecast/purged/purged_audit.json`): **0 targets crossing split boundaries** (`train`: 14,030 issues, 39 removed; `val`: 6,674 issues, 37 removed; `eval_all`: 17,999; `eval_spell`: 779). Next: `train_purged.py gru` and `train_purged.py lgbm`. |
| **P1.6** Forecast inference integration | **DONE (100%)** | `soilsens/src/forecasting/inference.py` serves 25 saved models (`persistence`, `GRU_V1..V4`, `GRUs_V1..V4_s20260001..3`, `GRUens_V1..V4`, `LGBM_V1..V4`). *(Will add `GRUpurged_V*` / `LGBMpurged_V*` once P1.5 training finishes.)* |
| **P1.7** Complete forecasting evaluation | **PARTIAL** | 716-event identical benchmark vs `B1`/`C2` refreshed (`identical_event_vs_baselines.csv`). Common-mask moisture tables + RECON diagnostic separation + purged vs unpurged comparison next. |
| **P1.8** Forecast ablation (`V1..V4`) -> ampacity | **PENDING** | Ready to run via `run_matched.py`. |
| **P2.9–P2.12** Expanded matched, climate, installation & uncertainty | **PENDING** | Infrastructure ready (`build_cfg2d`, `apply_scenario`, `with_residual`, `k_scale`, `K_scale`, `run_matched.py`). |
| **P3** Consolidated research report & figures | **PENDING** | Scheduled after P1–P2 batch runs. |

---

## Key Scientific Findings (Priority 0 Complete)

1. **Root cause of hydraulic Newton stalls (resolved in `soilsens/src/physics/hydro.py`):**
   - The measured Darmstadt retention curves are monotone only as an envelope and contained flat suction plateaus ($\mathrm{d}\theta/\mathrm{d}\psi$ spikes up to $5.4\times 10^6\text{ m}^{-1}$ in sand and $1.0\times 10^8\text{ m}^{-1}$ in FBF), causing Newton line-search stalling.
   - Enforcing strict log-suction monotonicity via isotonic regression ($\kappa = 0.05$ log10-suction per unit $\theta$; max departure from measured envelope $< 5\times 10^{-4}$ log10 units) combined with $C^1$ PCHIP splines, Newton-polished exact `psi_of(theta)`, and singular-Jacobian substep halving reduced maximum capacity $C$ to $16.5\text{ m}^{-1}$ (sand) and $304\text{ m}^{-1}$ (FBF), yielding **24/24 pilot convergence** and **24/24 mesh convergence**.

2. **Darmstadt `MF_III` Configuration II & 15-Variant Sensitivity (`mf_iii_sensitivity.csv`, scored 24–648 h, `n = 3,716`):**
   - Base `liquid_vapour` sheath MAEs: **Silt 9.85 °C** (`thermal_only` 9.70 °C), **Sand 21.12 °C** (`thermal_only` 20.16 °C), **Loam 29.06 °C** (`thermal_only` 28.68 °C).
   - Across 15 one-at-a-time perturbations (trefoil clear gap `0.03–0.15 m`, axis depth `0.55–0.70 m`, warm-up `24–288 h`, domain depth `4.5 m`, section width `2.0–6.0 m`, bedding height `1.5 m`, mesh `3–12 mm`, $\Delta t = 0.125–0.5\text{ h}$, near-cable initial $\theta$), no single declared assumption shifts MAE by more than **~2.5–3.0 °C**; mesh and $\Delta t$ change MAE by $\le 0.2\text{ °C}$.
   - Strong near-cable sand drying (`0.106` measured drop vs `0.0004–0.005` modelled) is still not reproduced, and loam underpredicts sheath temperature by ~29 °C despite minimal measured moisture drop (`0.008`), pointing to unmodelled near-cable thermal contact resistance / dry-crust formation or internal cable loss factors rather than bulk moisture transport alone.

3. **Matched Coupled Ampacity Pilot (`pilot_table.csv`, 24/24 `ok`, 90 °C limit, 250 A prior load, 72 h horizon):**
   - Mean absolute ampacity error vs observed-future model reference ($n=3$ stations):
     - `liquid_vapour`: **`GRUens_V3` 0.90 A** (max `1.29 A`) vs **Persistence 2.31 A** (max `2.90 A`) vs **Fixed climatology 3.12 A** (max `5.16 A`).
     - `thermal_only`: **`GRUens_V3` 0.70 A** (max `0.97 A`) vs **Persistence 1.61 A** (max `2.26 A`) vs **Fixed climatology 2.60 A** (max `4.19 A`).
   - Local hydrothermal coupling (`liquid_vapour` vs `thermal_only`) consistently reduces permissible current $I^*$ by **3.22 to 4.03 A** across all 3 stations.

4. **Initial Parameter, Forecast-Residual & Discretisation Sensitivity (`sens_table.csv`, 107/108 `ok`; `mesh_table.csv`, 24/24 `ok`):**
   - Background temperature $\pm 2\text{ °C}$: **$-7.8$ to $+7.9\text{ A}$** ($\sim 1.4\%$).
   - Unsaturated hydraulic conductivity $K \times 0.1 / \times 10$ (coupled): **$-10.3$ to $+3.5\text{ A}$** (`OK_Goodwell_2_SE Kscale_10` failed with singular Jacobian at warm-up step 91 and is retained in `sens.jsonl`).
   - Initial moisture $\times 0.8 / \times 1.2$: **$-5.8$ to $+2.2\text{ A}$** (coupled) vs **$-0.8$ to $+0.6\text{ A}$** (`thermal_only`).
   - Ground thermal conductivity $\times 0.85 / \times 1.15$: **$-3.8$ to $+2.9\text{ A}$**.
   - 6 development forecast-error trajectories: **$-1.3$ to $+2.6\text{ A}$** (coupled), **$-1.0$ to $+1.3\text{ A}$** (`thermal_only`).
   - Time step $1.0\text{ h} \to 0.5\text{ h}$: **$0.00\text{ A}$** across all cases.
   - Mesh refinement (`0.75x` to `3.0x`): non-monotone jump at `1.5x` ($+5.5$ to $+6.1\text{ A}$) due to discrete cable-footprint cell snapping, converging back within **$+0.7$ to $+1.3\text{ A}$** at `3.0x` (`thermal_only`) and **`+3.5 A`** at `2.0x` (`liquid_vapour`). Matched comparisons must therefore always share an identical mesh.

---

## Exact Continuation Instructions

1. **Train purged models (P1.5):**
   ```powershell
   cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting
   # If cache_purged/*.npz is absent on a fresh clone, run: python soilsens/scripts/train_purged.py build
   python -W ignore soilsens/scripts/train_purged.py lgbm
   python -W ignore soilsens/scripts/train_purged.py gru
   ```
2. **Complete P1.7 & P1.8:** Generate common-mask moisture & temperature evaluation tables (comparing purged vs unpurged models, LightGBM, persistence, `B1`/`C2`, and separating RECON diagnostic), then propagate `V1..V4` through `run_matched.py`.
3. **Execute P2 (`9–12`) & P3:** Run expanded multi-station event set, climate scenarios (`+1/+2/+4 °C`, dry, hot+dry, surface rain/evap), installation sensitivity (depth, size, direct vs ducted, backfill, trefoil, two-circuit mutual heating), expanded uncertainty, and compile consolidated results report + figures.
