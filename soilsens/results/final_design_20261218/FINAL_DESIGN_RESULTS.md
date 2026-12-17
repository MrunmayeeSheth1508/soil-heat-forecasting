# SoilSens consolidated design and verified results

Generated UTC: 2026-12-17T21:50:30.226228+00:00. **Targeted adoption/revalidation is still running.** The full original V4 scope and field validation remain incomplete; see FINAL_V4_SCOPE.json. This report distinguishes experimental cable reconstruction, environmental forecasting, scenario studies and retrospective model-reference ampacity.

## Implemented final design

The production implementation retains conservative water/phase enthalpy accounting, transaction rollback, bounded nested work, temperature-dependent electrical losses, bulk cable/material storage, angular cable spreading and actual conductor-hotspot limits. Kirchhoff integral liquid mobility and the published thermal-liquid/vapour mechanisms are retained within their declared material scope. No artificial electrical heating factor, arbitrary porosity, evaluation-fitted conductivity or static contact resistance is introduced.

The existing moisture-limited evaporation law now uses the accepted moisture **at each actual top cell**, instead of the row mean. This prevents a moist neighbour from imposing evaporation on a locally dry cell. Local liquid/vapour boundary fluxes and their separate enthalpy remain local; scalar water counters integrate physical surface-face areas. The correction is production code, not a runtime patch. Manufactured dry/wet, unequal-area, mixed-material, conservation and regression checks passed. This reduced boundary is not an atmospheric energy-balance model.

Native moisture and the local thermal reference initialize at the declared warm-up start rather than the earliest unused environment buffer. The expanded full72hcheck diagnosed a further0.208961Cthermal offset after the moisture-only correction; the earlier two runs remain diagnostic controls. Temperature-varying and fractional-start regression tests and new complete72hcorrected cases distinguish the final fix from that historical result. Absolute-amperes fixed waveforms and exact events reach the solver; a waveform search returns a dimensionless multiplier. Ambiguous loading is refused. Whole-horizon current searches retain refined thermal brackets, a+1Acheck and numerical-failure refusal. Default operational-hour normalization is verified through the registered forecaster and environment factory.

The exact options are in RECOMMENDED_CONFIGURATIONS.json and DEFAULT_INSTALLATION_GEOMETRY.json. Four named profiles distinguish closed/surface and screening/reference:4mm/8sectors versus2mm/32sectors; surface vertical caps20mm versus10mm. Sand-specific Cass/Saito clay0.01, published gain7, conductive-reference20C, labelled curve gaps and dry continuation are explicit study assumptions. They are not assigned to silt/loam or inferred from station location. The measurement convention and native hydraulic proxy remain uncertain. The explicit gain7cross term is distinct from the disabled legacy head-scaling flag.

Constant-current reference search uses1h/.25h verification; waveform verification uses.125h. Prior250A/96h is a declared comparable initialization scenario, not identified site history or guaranteed thermal equilibrium. Supported installations retain their actual cable construction and depth convention. The main engineering benchmark explicitly uses single_direct; omission of arrangement retains the builder's single_ducted default, documented in DEFAULT_INSTALLATION_GEOMETRY.json. Surface forcing requires explicit evaporation demand/source; future rain is unavailable in deployable forecast modes. Closed and weather-forced results are never combined as one configuration.

## Adoption, evidence and numerical verification

DESIGN_ADOPTION_REGISTER.csv contains 34 decisions with separate diagnosed/implemented/verified/integrated/enabled/rejected/unresolved fields. EVIDENCE_IMPACT_REGISTER.csv distinguishes retained, superseded, invalidated, diagnostic and unresolved evidence. CURRENT_VERIFICATION.json binds the **233 passing tests** to exact source bytes; the 223-, 230- and 231-test checkpoints remain archived. VERIFIED_SOURCE_ARCHIVE.json preserves byte-exact sources for strict replay, including line endings. No convergence or conservation guard was relaxed.

EVIDENCE_REUSE_VERIFICATION.json establishes unchanged closed operators, identical hydraulic AST outside the top-flux branch, exact96h input windows, unchanged selected model/scaler, and full72h output equivalence. Thus the old closed matched campaign is final-compatible **screening** evidence, not newly executed fine-reference/field validation. Old row-mean evaporation results are controls; affected unused-buffer, ignored-waveform and shared-GRU-mode results are not final predictions. Contact/temperature/dry-zone interventions remain conditional or rejected defaults.

The following complete-run differences use identical output times and0–72h windows. Temperature and moisture equality do not by themselves prove general physical accuracy.

| comparison | observable | n | max_abs_difference | RMSE | bias |
| --- | --- | --- | --- | --- | --- |
| closed screening new API | T_conductor_max_C | 289 | 0 | 0 | 0 |
| closed screening new API | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| closed screening new API | theta_backfill_mean | 289 | 0 | 0 | 0 |
| closed screening new API | theta_native_mean | 289 | 0 | 0 | 0 |
| operational forecast through final API | T_conductor_max_C | 289 | 0 | 0 | 0 |
| operational forecast through final API | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| operational forecast through final API | theta_backfill_mean | 289 | 0 | 0 | 0 |
| operational forecast through final API | theta_native_mean | 289 | 0 | 0 | 0 |
| closed reference new API | T_conductor_max_C | 289 | 0 | 0 | 0 |
| closed reference new API | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| closed reference new API | theta_backfill_mean | 289 | 0 | 0 | 0 |
| closed reference new API | theta_native_mean | 289 | 0 | 0 | 0 |
| surface production observed_with_rain | T_conductor_max_C | 289 | 0 | 0 | 0 |
| surface production observed_with_rain | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| surface production observed_with_rain | theta_backfill_mean | 289 | 0 | 0 | 0 |
| surface production observed_with_rain | theta_native_mean | 289 | 0 | 0 | 0 |
| surface production observed_without_future_rain | T_conductor_max_C | 289 | 0 | 0 | 0 |
| surface production observed_without_future_rain | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| surface production observed_without_future_rain | theta_backfill_mean | 289 | 0 | 0 | 0 |
| surface production observed_without_future_rain | theta_native_mean | 289 | 0 | 0 | 0 |
| surface production GRU_unavailable_future_rain | T_conductor_max_C | 289 | 0 | 0 | 0 |
| surface production GRU_unavailable_future_rain | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| surface production GRU_unavailable_future_rain | theta_backfill_mean | 289 | 0 | 0 | 0 |
| surface production GRU_unavailable_future_rain | theta_native_mean | 289 | 0 | 0 | 0 |
| Diagnosed residual thermal-buffer offset before final correction | T_conductor_max_C | 289 | 0.257648 | 0.171481 | -0.169622 |
| Diagnosed residual thermal-buffer offset before final correction | theta_near_cable_mean | 289 | 6.29332e-05 | 4.19473e-05 | 3.96609e-05 |
| Diagnosed residual thermal-buffer offset before final correction | theta_backfill_mean | 289 | 2.17832e-05 | 1.70368e-05 | 1.66236e-05 |
| Diagnosed residual thermal-buffer offset before final correction | theta_native_mean | 289 | 2.39453e-05 | 2.33388e-05 | 2.33279e-05 |
| 48h final thermal and water start; unused buffer invariance | T_conductor_max_C | 289 | 0 | 0 | 0 |
| 48h final thermal and water start; unused buffer invariance | theta_near_cable_mean | 289 | 0 | 0 | 0 |
| 48h final thermal and water start; unused buffer invariance | theta_backfill_mean | 289 | 0 | 0 | 0 |
| 48h final thermal and water start; unused buffer invariance | theta_native_mean | 289 | 0 | 0 | 0 |

## Final public implementation: executed engineering cases

| case | status | evidence_status | profile | peak_C | I_star_A | multiplier | max_mass_relative | max_energy_defect_J_m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| closed_reference_dry_GRU | ok | verified_equivalent_exact_window | sand_closed_reference_v2 | 80.5195 | nan | nan | 6.35495e-13 | 2.12605e-06 |
| closed_screening_dry_GRU | ok | verified_equivalent_exact_window | sand_closed_screening_v2 | 80.5301 | nan | nan | 6.3699e-13 | 2.10863e-06 |
| initialization48_cropped | ok | superseded_thermal_buffer_diagnostic | sand_closed_screening_v2 | 76.9515 | nan | nan | 3.31128e-12 | 2.12701e-06 |
| initialization48_full_buffer | ok | superseded_thermal_buffer_diagnostic | sand_closed_screening_v2 | 77.1605 | nan | nan | 3.18453e-12 | 2.08754e-06 |
| initialization48_thermal_corrected_cropped | ok | final_source | sand_closed_screening_v2 | 76.9515 | nan | nan | 3.31128e-12 | 2.12701e-06 |
| initialization48_thermal_corrected_full_buffer | ok | final_source | sand_closed_screening_v2 | 76.9515 | nan | nan | 3.31128e-12 | 2.12701e-06 |
| operational_closed_screening_dry_GRU | ok | verified_equivalent_exact_window | sand_closed_screening_v2 | 80.5301 | nan | nan | 6.3699e-13 | 2.10863e-06 |
| surface_screening_GRU_unavailable_future_rain | ok | verified_equivalent_exact_window | sand_surface_screening_v2 | 89.1084 | nan | nan | 9.08801e-12 | 2.08502e-06 |
| surface_screening_observed_with_rain | ok | verified_equivalent_exact_window | sand_surface_screening_v2 | 89.3918 | nan | nan | 9.08801e-12 | 2.11816e-06 |
| surface_screening_observed_without_future_rain | ok | verified_equivalent_exact_window | sand_surface_screening_v2 | 89.4555 | nan | nan | 9.08801e-12 | 2.14632e-06 |

Only complete72h trajectories are scored. Rows marked superseded thermal-buffer diagnostics are preserved before-correction controls and are excluded as final-model predictions. Earlier exact-window source revisions are retained only with the explicit equivalence proof. Positive current or multiplier is usable only when the numerical search verification flags pass. Refusals/errors remain in the register; a failed candidate never becomes a rating. Fixed proposed-load temperatures above90C are diagnostics of excessive loading, not permissible limits.

The final-reference matched rain-case searches and subsequent observed-environment replays are below. Their environmental inputs differ by information mode, while physical settings and observed prehistory are matched. Small current differences must be interpreted against the thermal brackets and numerical sensitivity.

No complete records yet.

No complete records yet.

The exact recommended surface-reference engineering profile is checked separately at750A using observed and GRU environmental inputs. Both runs retain identical past forcing and the explicit zero-demand scenario. The following are modeled-state differences, not measured cable/moisture errors; future rain is unavailable in the GRU mode, so differences are not attributed solely to temperature forecasting.

Fine surface engineering pair is not complete yet.

## Darmstadt: measured experiments and material transfer

The final production weather-forced comparison below uses all24–840h measured observation times, with separate original thermal-only96h experimental initialization. Measured electrical current drives every future step. Hargreaves/Ra25is an explicit demand scenario using the experimental weather; it is not an operational future-weather product or a parameter fitted to temperature MAE. Earlier4mm/8sector results and final2mm/32sector/.25h results are named separately; changes are not attributed solely to evaporation. Primary24–648h drying and648–840h rewetting metrics are in Final_Darmstadt_Matched_Metrics.csv.

| case | temperature_n | temperature_MAE | temperature_RMSE | temperature_bias | temperature_peak_error | moisture_MAE | moisture_RMSE | drying_recovery_pct | rewetting_delta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Historical20mm row-mean/4mm8sector/.5h | 4865 | 7.43078 | 8.34848 | -7.19784 | -12.5854 | 0.0320099 | 0.0390761 | 79.573 | 0.102511 |
| Verified pointwise10mm/4mm8sector/.5h | 4865 | 7.18926 | 8.09167 | -6.93532 | -12.1352 | 0.0334233 | 0.0402542 | 75.8545 | 0.100038 |
| Final production10mm/2mm32sector/.25h | 4865 | 6.08659 | 7.04647 | -5.69036 | -10.8726 | 0.0324073 | 0.039156 | 77.1344 | 0.101237 |

The closed-water1mm64sector5.78C/76.5%drying result remains same-formulation numerical/measured evidence under its original initialization, not the score of the weather-forced profile. Full840h32sector2→1mm and1mm32→64sector sheath differences were at most0.26C and0.23C. Surface10/20mm fronts remain moisture-sensitive. Brief conductor transients are less uniformly converged than global peaks, partly because exact-RMS electrical bins change with timestep. No universal convergence claim follows.

All12MFIV integral-reference transfers remain visible in the original matched table; no per-case selection by lower MAE was made.

| bed | loading | conductor_n | conductor_MAE | conductor_RMSE | conductor_bias |
| --- | --- | --- | --- | --- | --- |
| fbf | CL | 5454 | 1.27457 | 1.51152 | -1.06223 |
| loam | CL | 5454 | 33.1152 | 33.1446 | -33.1152 |
| sand | CL | 5454 | 11.2221 | 12.8285 | -10.663 |
| silt | CL | 5454 | 8.9346 | 9.03504 | -8.9346 |
| sand | EVU | 574 | 1.49249 | 1.83223 | -0.435004 |
| silt | EVU | 574 | 2.93158 | 3.13286 | -2.93158 |
| fbf | EVU | 574 | 1.22487 | 1.60333 | -0.809404 |
| loam | EVU | 574 | 26.9724 | 27.9173 | -26.9724 |
| sand | PV | 574 | 3.09194 | 3.42274 | -2.5596 |
| silt | PV | 574 | 3.69612 | 3.84607 | -3.69612 |
| fbf | PV | 574 | 2.39886 | 2.65559 | -1.87512 |
| loam | PV | 574 | 14.4127 | 17.0149 | -14.4127 |

Constant-load sand/silt and loam remain inaccurate. SF V/VI full thermal conductor MAEs are8.49/6.65C and pipe MAEs3.91/2.32C; those reconstructions specify cross-run moisture. Conditional measured-pipe results are not predictive electrical validation. These configurations are not silently assigned the sand feedback coefficients. The final design is material-scoped rather than a claim of solved cohesive-soil physics.

## Environmental forecasts retained without retraining

No adopted change alters forecast inputs, features, targets, loss or training. The selected GRUr_V4seed20260003checkpoint/scaler and2012–2015training/2016–2017internal-validation protocol are unchanged. Twelve primary GRUV1–V4/three-seed fits, blocked temporal and six-station exclusion evaluations remain preserved. The original-mask/age alternative is not promoted after worse development evidence. Static site features, capped-run convergence and an all-development refit remain gaps; retrospective evaluation is not fresh prospective confirmation.

| model | variable | issues | n | MAE | RMSE | bias |
| --- | --- | --- | --- | --- | --- | --- |
| persistence | T | 17999 | 6264754 | 1.07608 | 1.94071 | -0.654731 |
| persistence | M | 17999 | 5619314 | 0.0103864 | 0.0233714 | -0.000174657 |
| LGBMp_V3 | T | 17999 | 6264754 | 0.717017 | 1.27459 | -0.0546861 |
| LGBMp_V3 | M | 17999 | 5619314 | 0.0119692 | 0.0242977 | -0.000371516 |
| GRUr_V4 | T | 17999 | 6264754 | 0.632986 | 1.08122 | 0.0377543 |
| GRUr_V4 | M | 17999 | 5619314 | 0.0123366 | 0.0249062 | -0.00344544 |
| GRUr_V4+PM | T | 17999 | 6264754 | 0.632986 | 1.08122 | 0.0377543 |
| GRUr_V4+PM | M | 17999 | 5619314 | 0.0103864 | 0.0233714 | -0.000174657 |
| GRUr_V4+VM | T | 17999 | 6264754 | 0.632986 | 1.08122 | 0.0377543 |
| GRUr_V4+VM | M | 17999 | 5619314 | 0.0100074 | 0.0230454 | -0.00182595 |

These pool valid depth/hour targets across17999retrospective issues; they are not the original716-event statistic. Original716events/99clusters retain20cm72h mean eventMAE0.5855C versus operational environmental conduction0.9412C, and50cm0.2966C versus persistence0.3951C. Those reduced environmental baselines are distinct from the local cable solver and physical laws. Learned moisture does not consistently beat persistence; PM/VM products remain explicit.

## Integrated engineering value: preserved matched screening population

The126fixed750Arequests yielded108successes/18wet-property refusals, leaving12complete nine-mode cases. All45rating requests are terminal:36valid and9wet-end measured-property refusals, giving4complete nine-mode cases and32observed-environment replays. No observations or porosity were clipped to force Montrose/Pierre through a sand proxy.

| mode | cases | trajectory_MAE_C | trajectory_RMSE_C | peak_MAE_C | peak_bias_C | exceeding_cases |
| --- | --- | --- | --- | --- | --- | --- |
| COND_GLOBAL | 12 | 0.0896965 | 0.133754 | 0.328727 | 0.212999 | 4 |
| GRUr_V4 | 12 | 0.0473844 | 0.0743044 | 0.200319 | 0.0899673 | 4 |
| GRUr_V4+PM | 12 | 0.0473826 | 0.0743021 | 0.200313 | 0.0899571 | 4 |
| GRUr_V4+VM | 12 | 0.0473826 | 0.0743021 | 0.200313 | 0.0899572 | 4 |
| LGBMp_V3 | 12 | 0.0938073 | 0.137109 | 0.354943 | -0.146723 | 4 |
| STAT_DIURNAL | 12 | 0.0896916 | 0.133745 | 0.328692 | 0.212931 | 4 |
| fixed_reference | 12 | 0.403178 | 0.519302 | 1.01761 | -1.01761 | 4 |
| observed_future | 12 | 0 | 0 | 0 | 0 | 4 |
| persistence | 12 | 0.300948 | 0.384671 | 0.728048 | -0.718492 | 4 |

| mode | cases | current_MAE_A | current_RMSE_A | current_bias_A | maximum_positive_difference_A |
| --- | --- | --- | --- | --- | --- |
| COND_GLOBAL | 4 | 1.00373 | 1.01171 | 0.0203776 | 1.17016 |
| GRUr_V4 | 4 | 0.805981 | 0.816012 | 0.0718522 | 0.878048 |
| GRUr_V4+PM | 4 | 0.805981 | 0.816012 | 0.0718522 | 0.878048 |
| GRUr_V4+VM | 4 | 0.805981 | 0.816012 | 0.0718522 | 0.878048 |
| LGBMp_V3 | 4 | 0.857348 | 0.966007 | 0.313025 | 1.4627 |
| STAT_DIURNAL | 4 | 1.00373 | 1.01171 | 0.0203776 | 1.17016 |
| fixed_reference | 4 | 2.29526 | 2.51466 | 2.29526 | 3.32939 |
| observed_future | 4 | 0 | 0 | 0 | 0 |
| persistence | 4 | 1.50551 | 1.71447 | 1.50551 | 2.63414 |

| mode | cases | mean_peak_C | worst_peak_C | exceedance_cases |
| --- | --- | --- | --- | --- |
| COND_GLOBAL | 4 | 89.9338 | 90.2927 | 2 |
| GRUr_V4 | 4 | 89.9571 | 90.292 | 2 |
| GRUr_V4+PM | 4 | 89.9571 | 90.292 | 2 |
| GRUr_V4+VM | 4 | 89.9571 | 90.292 | 2 |
| LGBMp_V3 | 4 | 90.0489 | 90.4006 | 2 |
| STAT_DIURNAL | 4 | 89.9338 | 90.2927 | 2 |
| fixed_reference | 4 | 90.7624 | 91.0692 | 4 |
| persistence | 4 | 90.5084 | 91.1077 | 4 |

These temperature/current errors compare forecast-driven outputs with the same model under subsequently observed boundaries. They are not measured cable/ampacity errors or certified safety margins. GRUcurrent MAE0.806A versus persistence1.506A is a small scenario-dependent model-reference improvement, alongside much larger material/model/prehistory uncertainties. All12paired forecast-residual paths remain complete, with750Apeak79.947–80.829C; that spread excludes physical uncertainty and is not an ampacity confidence interval.48/96/144hprehistory effects are reported separately rather than pooled into an unsupported confidence interval.

The prior two-circuit523.548A/conductor, installation/spacing controls, transport ablations and cyclic sensitivity remain versioned closed-operator evidence. Full-factorial material/climate/installation uncertainty is not complete. Similar8sector4mm and32sector2mm currents at.5Asearch resolution can include error cancellation; separate16sector and full840hcontrols remain necessary.

## Reproduce and integrate

Use REPRODUCE_FINAL.md for exact commands and resume procedures, API_UI_HANDOVER.md for the request/status/units/provenance contract, and FINAL_V4_TRACEABILITY.csv for implemented/executed/unresolved scope. Figures are generated from the cited complete tables and state signatures. UI files are unchanged. Verified commits are pushed only to codex/physics-audit-corrections; main is not merged.
