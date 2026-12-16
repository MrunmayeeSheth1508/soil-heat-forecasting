# SoilSens Autonomous Research Progress (`soilsens/PROGRESS.md`)

Last updated: 2026-12-16 23:55 IST. Repo `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`, branch `main`. **The agent never pushes; the user runs `git push origin main`.**

## Status

| Task | State |
|---|---|
| P0.1 Tests | DONE. 79/79 passed before the table change; after it, hydro + tables + coupled = 30 passed (`soilsens/tests/test_hydro_tables.py` is new). Re-run the full suite before release. |
| P0.2 Darmstadt MF_III config II | DONE: base 9/9, final-table base2 9/9, sensitivity 15 variants (`soilsens/results/darmstadt/mf_iii_sensitivity.csv`) |
| P0.3 Matched coupled pilot | DONE: 24/24 ok on the final physics (`soilsens/results/coupled/pilot.jsonl`, `pilot_table.csv`). Superseded runs are kept as `pilot_v0_*`, `pilot_v1_*`, `pilot_failed_history.jsonl`. |
| Hydraulic boundary convergence | FIXED (root cause below) |
| P0.4 Initial sensitivity / uncertainty | DONE: 107/108 ok (`sens.jsonl`, `sens_table.csv`); 1 failure retained (below). Mesh study: `mesh.jsonl`. |
| P1.5 Split leakage | Code ready (`train_purged.py`); build/retrain NOT yet run |
| P1.6 Inference | DONE (25 saved models via `forecast_issue`) |
| P1.7 Common-mask evaluation, P1.8 ablation to ampacity | PENDING |
| P2 Expanded, climate, installation, uncertainty | PENDING |
| P3 Consolidation | PENDING |

## Root cause of the hydraulic convergence failures (resolved)
The measured retention curves are only monotone as an envelope. Sand and the fluidised backfill had plateaus, i.e. equal suction over a range of theta, giving dtheta/dpsi up to 5e6 and 1e8 1/m. The Newton line search then stalled. This was NOT a boundary-condition problem (the earlier "boundary cell" hypothesis in this file was wrong). Fix in `soilsens/src/physics/hydro.py`: isotonic regression so that log10-suction falls at least 0.05 per unit theta (max departure from the measured envelope < 5e-4 in log10 suction), C1 PCHIP tables, a Newton-polished exact inverse, and a singular Jacobian converted to sub-step halving. After the fix, capacity C is bounded (sand 16.5, fbf 304 1/m).

## Results so far

### Darmstadt MF_III config II (sheath MAE, deg C; scored 24-648 h, n=3716). V4's figures (silt 11.86, sand 21.48, loam 30.23) are quoted, NOT reproduced.
| bed | thermal_only | liquid | liquid_vapour | measured drying drop | modelled drop (liq+vap) |
|---|---:|---:|---:|---:|---:|
| silt | 9.70 | 9.70 | 9.85 | 0.031 | 0.0003 |
| sand | 20.16 | 20.17 | 21.12 | 0.106 | 0.0004 |
| loam | 28.68 | 28.68 | 29.06 | 0.008 | 0.0014 |

Controlled one-at-a-time changes (thermal-only MAE, sand/silt/loam): trefoil clear gap 0.03 m gives 18.6/8.4/26.9 and 0.15 m gives 22.4/11.5/31.2; axis depth 0.55 m gives 21.2/10.4/29.6 and 0.70 m gives 19.4/9.2/28.1; warm-up 24 h gives 20.8/10.3/29.6 and 288 h gives 19.5/9.1/27.5; section width 2 m gives 18.8/8.8/27.7; initial moisture from the near-cable sensor gives 19.3/10.2/28.6 (sand/silt/loam); mesh and dt change MAE by <= 0.2 C. **No single declared assumption closes the gap (largest effect about 3 C); it is systematic and the model is too cold.** Strong sand drying is still not reproduced (0.0004 vs 0.106). Loam is hot (72 C measured) with almost no moisture change, so the missing term is likely near-cable thermal resistance (contact or gap, cable internal losses, curve interpretation) rather than moisture transport. These remain open hypotheses; none has been tested.

### Matched coupled ampacity pilot (3 cases, 90 C limit, 250 A prior load, 72 h; reference = observed-future MODEL run, not a measured ampacity)
Signed error of I* (A), mean over the 3 cases: thermal-only fixed climatology +1.80, persistence +1.61, GRUens_V3 +0.70; coupled (liquid+vapour) fixed +2.47, persistence +2.31, GRUens_V3 +0.90. Coupled local moisture lowers I* by 3.2-4.0 A relative to thermal-only in every case. n=3 only; no significance claim.

### Sensitivity of I* (change in A relative to the matching baseline; bounded ranges, not distributions)
Background temperature +-2 C: -7.8 to +7.9 (1.4%). Hydraulic K x0.1/x10 (coupled): -10.3 to +3.5. Initial moisture x0.8/x1.2: thermal-only -0.8 to +0.6, coupled -5.8 to +2.2. Thermal conductivity x0.85/x1.15: -3.8 to +2.9. Six development forecast-error trajectories: thermal-only -1.0 to +1.3, coupled -1.3 to +2.6. Previous load 150/350 A: -1.1 to +0.8. Time step 1 h to 0.5 h: 0.0. **Mesh refine 1 to 1.5: +5.5 to +6.1 A (about 1%).**

### Mesh convergence of I* (A)
The response is not monotone: Goodwell thermal-only gives 559.3 (refine 0.75), 548.4 (1.0), 553.9 (1.5), 551.6 (2.0), 549.5 (3.0). The production mesh (1.0) is within about 1-1.5 A of refine 3, but a +-5 A (about 1%) discretisation uncertainty must be reported. It is **larger than the forecast-error effect**, so environment-mode differences are only meaningful in matched comparisons on one mesh.

### Failed experiments (retained)
- `sens|OK_Goodwell_2_SE|2018-05-29 08:00:00|Kscale_10|liquid_vapour`: singular Newton Jacobian at warm-up step 91 even with sub-step halving. UNRESOLVED; the K x10 corner for Goodwell is excluded from the sensitivity ranges.
- Unresolved search candidates (n_unresolved = 2 in most rows) are the upper-bracket currents 715 and 880 A, i.e. 1.3-1.6 times I*. The thermal Picard iteration does not converge there (residual 2e-8 to 6e-6). I* is bracketed by resolved evaluations (I* feasible, I*+1 A exceeds the limit), so they do not affect the result. The residual reporting bug is fixed.

## Commands
- Tests: `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q`
- MF_III: `python soilsens/experiments/darmstadt/mf_iii_coupled.py --tag base --beds sand,silt,loam`; the sensitivity driver is `mf_iii_sensitivity.py`.
- Matched runs: `python soilsens/experiments/coupled/run_matched.py --specs <specs.json> --out <prefix> --workers 6 [--retry-failed]`; summaries via `summarize_matched.py`, `summarize_sens.py`.
- Purged forecasting: `python soilsens/scripts/train_purged.py build|audit|gru|lgbm`

## Next steps
1. P1.5: `train_purged.py build`, then `audit`, `gru`, `lgbm`; compare with the original models.
2. P1.7: common-mask forecast tables (T and moisture) with the RECON diagnostic separated.
3. P1.8: V1-V4 forecast variants through matched ampacity runs.
4. P2: expanded case population, climate, installation, and uncertainty.
5. P3: report and figures.
