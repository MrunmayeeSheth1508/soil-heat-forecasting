# SoilSens: verified framework results

Generated UTC: 2026-12-17T18:18:52.353981+00:00. Population still running: 41/45 complete, 32 successful, 9 refused.

The production solver/service passes **223 tests**. Numerical execution, measured forecasting, experimental cable reconstruction and model-reference ampacity are different evidence levels. This report is assembled from complete saved trajectories; no partial prefix is scored. Historical sources and results remain preserved.

## What changed in this continuation

- Fixed-waveform service calls now apply absolute-ampere waveforms and event times, reject ambiguous constant-plus-waveform requests, and bind the waveform to checkpoint identity.
- Native initial moisture now uses the declared warm-up start. An unused older-buffer test previously shifted peak temperature by0.643429C; the corrected discrepancy is0.0C. The earlier exact-window population remains source-pinned and unchanged.
- Completed studies skip without overwriting executed-source/protocol receipts. Completion writes are durable; Windows status-file locks are retried. Source-verified accepted journals, per-job OS locks, complete-only scoring and branch-only checkpoint automation remain active.
- Full840h surface controls, equal-RMS loading cases, the two-circuit rating, representative numerical engineering controls and matched surface-enabled rainfall experiments were executed. Runtime surface extensions retain separate source snapshots.

## Environmental forecasting

The retained model is **GRUr_V4**, selected on2016–2017internal validation after training on2012–2015. Twelve primary GRUV1–V4/three-seed fits, blocked temporal studies, excluded-six-station transfer and the separate original-mask/age study are preserved. The mask/age alternative was not promoted after poorer development scores. Static site descriptors and capped-run convergence remain limitations.

The following errors pool valid depth/hour targets across17999retrospective issues and all supported leads; they are not the original716-event mean-error statistic.

| model | variable | issues | MAE | RMSE | bias |
|---|---|---|---|---|---|
| persistence | T | 17999 | 1.0761 | 1.9407 | -0.6547 |
| persistence | M | 17999 | 0.0104 | 0.0234 | -0.0002 |
| LGBMp_V3 | T | 17999 | 0.7170 | 1.2746 | -0.0547 |
| LGBMp_V3 | M | 17999 | 0.0120 | 0.0243 | -0.0004 |
| GRUr_V4 | T | 17999 | 0.6330 | 1.0812 | 0.0378 |
| GRUr_V4 | M | 17999 | 0.0123 | 0.0249 | -0.0034 |
| GRUr_V4+PM | T | 17999 | 0.6330 | 1.0812 | 0.0378 |
| GRUr_V4+PM | M | 17999 | 0.0104 | 0.0234 | -0.0002 |
| GRUr_V4+VM | T | 17999 | 0.6330 | 1.0812 | 0.0378 |
| GRUr_V4+VM | M | 17999 | 0.0100 | 0.0230 | -0.0018 |

Temperature errors are in C; moisture errors are volumetric fractions(m3/m3). They use their own common valid masks. Learned moisture does not consistently beat persistence. PM uses persistence moisture; VM uses a development-fitted blend. Temperature results are identical across those moisture products by design.

The original716-event comparison uses its fixed observations/masks and99date clusters. These are mean eventMAEs at72h; the2000date-cluster bootstrap intervals describe paired baseline-minus-learner errors. They are familiar retrospective outcomes, not fresh confirmation.

| depth_cm | baseline | events | clusters | model_mean_event_MAE | baseline_mean_event_MAE | difference_baseline_minus_model | ci95_low | ci95_high |
|---|---|---|---|---|---|---|---|---|
| 20 | C2 | 716 | 99 | 0.5855 | 0.9412 | 0.3557 | 0.2868 | 0.4354 |
| 50 | B1 | 716 | 99 | 0.2966 | 0.3951 | 0.0984 | 0.0708 | 0.1258 |

C2is an operational environmental conduction forecast; RECON uses observed future boundaries and remains a separate diagnostic. These comparisons do not claim to outperform physical laws or the coupled local cable solver.

## Darmstadt reconstruction and numerical controls

The completed1mm/64sector sand closed-water reconstruction retains5.78C sheathMAE and76.5% drying recovery under original initialization. Issue-water-conditioned comparisons remain separate. The following rain/Ra25 variants share the24–840h observation masks and original initialization; the local stress correction and mesh/timestep changes are named separately.

| case | temperature_n | temperature_MAE | temperature_RMSE | temperature_bias | moisture_MAE | drying_recovery_pct |
|---|---|---|---|---|---|---|
| 20mm row-mean stress | 4865 | 7.4308 | 8.3485 | -7.1978 | 0.0320 | 79.5730 |
| 20mm cellwise stress | 4865 | 7.3907 | 8.3048 | -7.1424 | 0.0320 | 80.0222 |
| 10mm cellwise stress | 4865 | 7.1893 | 8.0917 | -6.9353 | 0.0334 | 75.8545 |
| 20mm cellwise15min | 4865 | 7.3894 | 8.3035 | -7.1415 | 0.0320 | 80.0462 |

The20→10mm surface refinement changes sheath temperature by at most0.657C and probe moisture by0.01589m3/m3. The30→15minute control changes full-period global sheath/conductor peaks by0.017/0.054C, but brief conductor differences reach1.518C at common output times. Different exact-RMS current bins and output interpolation also contribute; uniform transient convergence is not established. See Surface_Timestep_Endpoint_Check.csv and Surface_Timestep_Load_Events.csv.

MFIV integral-reference results retain all12material/loading combinations. They were not chosen by minimum MAE. Harmonic alternatives, failed/partial controls and all source versions remain available in MFIV_All_Material_Results.csv.

| bed | loading | conductor_n | conductor_MAE | conductor_RMSE | conductor_bias |
|---|---|---|---|---|---|
| fbf | CL | 5454 | 1.2746 | 1.5115 | -1.0622 |
| loam | CL | 5454 | 33.1152 | 33.1446 | -33.1152 |
| sand | CL | 5454 | 11.2221 | 12.8285 | -10.6630 |
| silt | CL | 5454 | 8.9346 | 9.0350 | -8.9346 |
| sand | EVU | 574 | 1.4925 | 1.8322 | -0.4350 |
| silt | EVU | 574 | 2.9316 | 3.1329 | -2.9316 |
| fbf | EVU | 574 | 1.2249 | 1.6033 | -0.8094 |
| loam | EVU | 574 | 26.9724 | 27.9173 | -26.9724 |
| sand | PV | 574 | 3.0919 | 3.4227 | -2.5596 |
| silt | PV | 574 | 3.6961 | 3.8461 | -3.6961 |
| fbf | PV | 574 | 2.3989 | 2.6556 | -1.8751 |
| loam | PV | 574 | 14.4127 | 17.0149 | -14.4127 |

Constant-load sand and silt still have significant negative bias; loam remains inaccurate across load types. The sand-specific Cass/gain7profile is not applied indiscriminately to other materials.

SF V/VI8sector results score conductor and pipe separately. Full thermal reconstructions specify cross-run moisture; internal conditional runs supply future measured pipe temperature and are not predictive electrical validation.

| configuration | conditioning | observable | n | MAE | RMSE | bias |
|---|---|---|---|---|---|---|
| VI | full | conductor | 11882 | 6.6501 | 8.0534 | -6.6404 |
| VI | full | pipe | 11882 | 2.3221 | 3.0535 | -1.6838 |
| V | full | conductor | 11882 | 8.4943 | 9.1167 | -8.4943 |
| V | full | pipe | 11882 | 3.9115 | 4.8573 | -3.6243 |
| VI | internal | conductor | 11882 | 4.4793 | 5.0065 | -4.4793 |
| V | internal | conductor | 11882 | 9.5085 | 9.6064 | -9.5085 |

## Integrated forecast-to-temperature comparison

All126fixed750A assessments are processed:108successes and18wet-property-support refusals. The original20stratified cases become14common input-admissible cases and12complete supported nine-mode comparisons. Every comparison retains the same96h250Aobserved-history initialization and full72h horizon.

| mode | cases | trajectory_MAE_C | trajectory_RMSE_C | peak_MAE_C | peak_bias_C | exceeding_cases |
|---|---|---|---|---|---|---|
| COND_GLOBAL | 12 | 0.0897 | 0.1338 | 0.3287 | 0.2130 | 4 |
| GRUr_V4 | 12 | 0.0474 | 0.0743 | 0.2003 | 0.0900 | 4 |
| GRUr_V4+PM | 12 | 0.0474 | 0.0743 | 0.2003 | 0.0900 | 4 |
| GRUr_V4+VM | 12 | 0.0474 | 0.0743 | 0.2003 | 0.0900 | 4 |
| LGBMp_V3 | 12 | 0.0938 | 0.1371 | 0.3549 | -0.1467 | 4 |
| STAT_DIURNAL | 12 | 0.0897 | 0.1337 | 0.3287 | 0.2129 | 4 |
| fixed_reference | 12 | 0.4032 | 0.5193 | 1.0176 | -1.0176 | 4 |
| observed_future | 12 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 4 |
| persistence | 12 | 0.3009 | 0.3847 | 0.7280 | -0.7185 | 4 |

These are conductor differences against a subsequently observed-environment model under the same specified installation. They are not measured cable-temperature errors.750Ais a diagnostic proposed current; exceeding90Cdoes not make it a permissible rating.

## Whole-horizon ampacity and retrospective replays

41/45requests have parsed completed records: 32successful and 9refused. The selected subset was fixed before physical outcomes. The wet Montrose case is outside the measured sand conductivity support; observations/porosity were not clipped. Current summaries below include only complete successful nine-mode groups (2cases at generation).

| mode | cases | current_MAE_A | current_RMSE_A | current_bias_A | maximum_positive_difference_A |
|---|---|---|---|---|---|
| COND_GLOBAL | 2 | 0.9808 | 0.9861 | -0.1027 | 0.8780 |
| GRUr_V4 | 2 | 0.7316 | 0.7461 | 0.1465 | 0.8780 |
| GRUr_V4+PM | 2 | 0.7316 | 0.7461 | 0.1465 | 0.8780 |
| GRUr_V4+VM | 2 | 0.7316 | 0.7461 | 0.1465 | 0.8780 |
| LGBMp_V3 | 2 | 0.5418 | 0.6376 | 0.3363 | 0.8780 |
| STAT_DIURNAL | 2 | 0.9808 | 0.9861 | -0.1027 | 0.8780 |
| fixed_reference | 2 | 1.3169 | 1.3882 | 1.3169 | 1.7561 |
| observed_future | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| persistence | 2 | 1.6096 | 1.9080 | 1.6096 | 2.6341 |

Errors are forecast rating minus observed-environment model-reference rating. The search resolves thermal upper bounds at coarse/refined timesteps and performs+1Achecks; constant-current brackets are at most0.5A. Small numerical differences should not be advertised as capacity gains.

Full observed-environment replays are matched only on cases with all eight forecast-derived ratings replayed successfully (2complete replay groups). Exceedances below are model-reference outcomes under subsequently observed boundaries, not operational safety certification.

| mode | cases | mean_peak_C | worst_peak_C | exceedance_cases |
|---|---|---|---|---|
| COND_GLOBAL | 2 | 89.8815 | 90.2920 | 1 |
| GRUr_V4 | 2 | 89.9816 | 90.2920 | 1 |
| GRUr_V4+PM | 2 | 89.9816 | 90.2920 | 1 |
| GRUr_V4+VM | 2 | 89.9816 | 90.2920 | 1 |
| LGBMp_V3 | 2 | 90.0577 | 90.2920 | 1 |
| STAT_DIURNAL | 2 | 89.8815 | 90.2920 | 1 |
| fixed_reference | 2 | 90.4728 | 90.6805 | 2 |
| persistence | 2 | 90.6261 | 91.1077 | 2 |

The selected engineering population uses a declared sand installation and hydraulic proxy. It does not identify actual station soil or utility loading. Four valid stratified cases, when complete, are descriptive examples rather than a population-wide ampacity validation.

## Loading, installation, rain and uncertainty controls

| case | current_RMS_A | peak_C | time_above90_linear_h | max_mass_relative | max_energy_defect_J_m |
|---|---|---|---|---|---|
| constant750 | 750.0000 | 80.5301 | 0.0000 | 0.0000 | 0.0000 |
| daily_12h650 | 750.0000 | 101.5489 | 14.1664 | 0.0000 | 0.0000 |
| daily_18h700 | 750.0000 | 110.1994 | 14.1983 | 0.0000 | 0.0000 |

Equal integralI²dt does not imply equal Joule heat with temperature-dependent resistance. Exceedance durations use linearly interpolated crossings between accepted records. The published proposed waveforms are not permissible ratings.

The daily650–838Ashape has a verified15minute permissible multiplier0.962017: RMS721.513A, peak current806.317A, conductor peak89.7950C.

The full7.5minute postcheck is **passes_finer_timestep**, with conductor peak89.8709C. Original and finer-check records remain separate.

The two-circuit search returns523.548Aper conductor and89.9808Cpeak, with refined bracket[523.548,523.804]Aand+1Apeak90.4903C. Eleven additional installation/size/depth/domain scenarios are preserved. At fixed trench/domain, gap0.3→0.6mlowers the450Apeak by4.149C.

At750A,16sector4→2mmrefinement changes peak81.1886→80.2860C; at2mm,16→32sectors changes80.2860→80.5195C.32sectors on4mmis explicitly refused by the boundary-resolution guard. The similar8sector4mm/32sector2mmpeak can include error cancellation; it does not alone establish convergence.

The32sector2mmfull ampacity control isok; its current difference from8sector4mmis0.0000A. Interpret this against0.5Asearch resolution and the separate angular/mesh controls.

Matched surface-enabled rainfall comparisons use the same2cmvertical grid and observed history. Future rain is unavailable in GRUmode and not described as a dry forecast; potential evaporation is explicitly0. These scenarios are separate from the primary closed-surface population.

| comparison | observable | reference_minus_comparison_peak | max_abs_difference | final_difference |
|---|---|---|---|---|
| observed_without_future_rain | T_conductor_max_C | -0.0637 | 0.0637 | -0.0637 |
| observed_without_future_rain | theta_near_cable_mean | 0.0000 | 0.0000 | 0.0000 |
| GRU_unavailable_future_rain | T_conductor_max_C | 0.2834 | 0.2834 | 0.2834 |
| GRU_unavailable_future_rain | theta_near_cable_mean | 0.0000 | 0.0000 | -0.0000 |

All12paired development-residual trajectories complete at750A, with peak range79.947–80.829C. This empirical forecast-path spread is separate from initialization, material, geometry and model discrepancy; it is not an ampacity confidence interval.

## Remaining work and defensible scope

- Finish any remaining primary/replay records before presenting full-population metrics. The live registers name partial and failed cases.
- Silt/loam and some constant-load/duct temperature biases remain unresolved. Native proxy properties, experimental prehistory, contact/geometry and conductivity measurement convention remain uncertainties; no arbitrary heat or conductivity fit is adopted.
- Pierre requires defensible station-specific hydraulic/thermal/density evidence. Refusal is not a completed material assignment. Broader material/installation matrices and probabilistic physical uncertainty remain unfinished.
- The five-depth/daily-issue forecasting family is an extension; it does not reproduce every original static-feature/architecture/sample-allowance detail. General geographic transfer and prospective confirmation remain open.
- These results demonstrate a working, numerically checked research framework and quantified model/reference comparisons. They do not establish universally validated soil physics, experimentally measured ampacity or safety certification.

Reproduce using REPRODUCE_CURRENT.md, CURRENT_VERIFICATION.json and the checked V4_Current_Requirement_Register.csv. Historical inverse-soil studies, identifiability failures and negative rain/moisture findings remain preserved. Main is unchanged; commits target codex/physics-audit-corrections only.