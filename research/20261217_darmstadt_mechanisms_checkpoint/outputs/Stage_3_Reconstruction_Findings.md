# Darmstadt reconstruction after the physical audit

17 December 2026 · untuned controlled studies · no claim of experimental validation

The corrected numerical model still misses much of the MF_III temperature rise and sand drying. The strongest retained result is diagnostic: prescribing measured sand moisture substantially improves the thermal reconstruction, while the same intervention does not resolve silt or loam. Conservation defects were real, but correcting them alone does not explain the large recorded temperature errors.

Read [the implementation report](Physics_Corrections_Implementation_Report.md) for the solver changes and numerical verification. The [parameter provenance](Stage_3_Parameter_Provenance.csv), [experiment summary](Stage_3_Experiment_Summary.csv), [raw result JSON](Stage_3_Experiment_Results.json) and [reproduction/evidence archive](Physics_Corrections_Evidence.zip) preserve the distinctions between observations, numerical corrections and reconstruction scenarios.

![Measured and modelled MF_III temperature and moisture](Stage_3_MFIII_Comparison.png)

## 1. Source reconciliation before evaluation

The inputs are the original Darmstadt-derived CSVs and the [primary experimental paper](https://doi.org/10.3390/en14217189), interpreted alongside V4. MF_III, MF_IV and SF V/VI remain separate experiments with different loads, targets and moisture evidence. USCRN and environmental ML predictions do not enter these reconstructions.

The source comparison establishes several corrections and limits:

| Quantity | Existing MF_III evaluator | Source-based interpretation used here |
|---|---|---|
| Transverse bedding width | 3.5 m | 6 m. The 3.5 m dimension is the length of each material section along the cable route. |
| Configuration-II MV depth | Lower axes at 0.623 m; group mean about 0.6132 m | Figure 2 puts the MV row about 20 cm below the upper cable level. Taking its depth arrows as underside levels gives an approximate MV centroid of 0.823 m. Exact survey coordinates remain unavailable. |
| Trefoil gap | 70 mm clear | Retained as Figure 2's lower configuration-II clear gap. This is independent of the separate generic installation-builder spacing bug. |
| Energised sources | Six MV cables | Retained. Passive LV inclusions are omitted and labelled. No extra heat multiplier is introduced. |
| Sheath observable | Mean of internal chain nodes 5/6 | Reconstruct the exterior temperature from the outer radial node and its outgoing heat flux. Retain the mean and individual-cable range. The actual instrument's cable/angle is not published. |
| Local moisture initialisation | First-day mean of undisturbed moisture | First valid same-run near-cable reading, extended uniformly as an explicit field assumption. Native sand uses the same-run undisturbed sand reference. |
| Initial moisture time | Value assigned before a 96-hour coupled warm-up | Distinguish back-extrapolating the observation through an evolving-water warm-up from keeping moisture fixed during thermal warm-up so it is honoured at record start. |
| Current processing | Block-averaged current, sampled at model midpoint | Retain raw same-run current with declared piecewise-linear interpolation; use interval RMS to preserve the integral of current squared in the electrical source. |
| Moisture observation | Mean in a 3 cm neighbourhood near the group centre | Nominal point about 10 cm above/between trefoils, sampled over the declared 3 cm neighbourhood, with vertical offsets ±3 cm. Exact support remains an assumption. |

Figure 2 was inspected at sufficient resolution to separate the 0.65 m upper depth level, the 20 cm configuration-II row offset, the 7 cm clear gaps and the 6 m field width. This improves the nominal interpretation; it does not turn an illustrative diagram into a surveyed coordinate file. The domain is still centred on the selected group rather than reconstructing every passive inclusion and the exact field-wide lateral position.

Electrical losses remain the source-derived MV150 model: aluminium, 150 mm², DC resistance 0.206 ohm/km at 20°C, temperature coefficient 0.00403/K as an assumption, and constant skin/proximity factor approximately 0.0034. The primary experiment's low voltage and open screens justify omitting normal-service dielectric/screen losses for this experiment. The unresolved Southwire utility-cable AC-resistance issue is a separate reference case and was not used to raise Darmstadt heat generation.

## 2. Evaluation protocol and preservation

The MF_III study evaluates record hours 0–648 and scores sheath temperature over 24–648. Each complete temperature comparison has **3716 serial paired observations**. They are not 3716 independent experiments. Source temperatures and moisture remain raw; invalid moisture values are excluded from valid targets rather than replaced by zero.

The campaign contains **89 MF_III settings/runs**, including repeated methods at different resolutions: 87 completed and two were refused. They cover matched frozen/corrected solvers, separate reconstruction changes, full-window thermal/liquid/liquid-vapour runs, timestep/mesh/domain/depth/history checks and measured-moisture interventions. This count describes diagnostic settings, not independent experimental replications or evidence of statistical generalisation.

The numerical implementation used by each study is identified by source hashes in its result JSON where that instrumentation was available. The archive also preserves exact intermediate physical-source snapshots. Final source changes adding local guards, cache refinement, version/provenance metadata and verification do not justify rewriting earlier execution hashes. Frozen results without coupled energy instrumentation are recorded as **unavailable**, not as zero energy defect, in the combined table.

All baseline and new results are kept separately. No contact, heat-generation, vapour-enhancement or dry-conductivity multiplier was fitted. The geometry and initial-state alternatives are source/assumption checks, with one-at-a-time runs before the combined scenario. No temporal segment was described as independent experimental validation.

Drying drops in this report use the model's first recorded state minus its final recorded state and the first valid measured moisture minus the last valid measured point. The historical approximately 0.1063 sand drop used day/end averages; the **0.10899** point-to-point drop here is a different, explicitly identified summary. These should not be interchanged in improvement claims.

## 3. Numerical correction versus experimental change

Keeping legacy physical inputs, the old internal sheath observable, the same footprint choice and the same unbalanced-background setting makes the attribution clear:

| Bedding | Thermal-only MAE, frozen/corrected | Liquid/vapour MAE, frozen | Liquid/vapour MAE, corrected |
|---|---:|---:|---:|
| Sand | 20.1761 / 20.1761°C | 20.5388°C | 20.5025°C |
| Silt | 9.7159 / 9.7159°C | 9.8633°C | 9.8591°C |
| Loam | 28.7039 / 28.7039°C | 29.0660°C | 29.0516°C |

These are **matched new comparisons**, not a rerating of the historical base2 outputs. In particular, base2's footprint setting and balanced-background assumptions differ. The numerical conservation correction changes these particular field trajectories modestly even though it removes a genuine mathematical defect. Large manufactured-case errors should not be substituted for a measured estimate of the defect's contribution to field MAE.

One-at-a-time thermal checks show why “correct the setup” is not equivalent to “reduce every error.” For sand, widening the bed changes MAE from 20.176 to 20.313°C; using the exterior observable changes it to 22.053°C; first-valid local moisture gives 19.374°C; the deeper nominal geometry gives 18.411°C; current-squared-preserving loading gives 20.130°C. Combining source-based changes gives 19.597°C at 1 h/10 mm. The individual effects are not additive, and none was chosen because it minimised the scoring error.

## 4. Remaining full-window mismatch

For the nominal 6 m, approximately 0.823 m scenario, the final issue-state comparison keeps liquid moisture fixed through the assumed 96-hour thermal warm-up, then enables coupled transport at record start. It uses 0.5-hour steps, 6 mm fine spacing, no balancing source and the actual measured loading processed as interval RMS.

| Bedding | Sheath MAE | RMSE | Bias | Model maximum sheath | Measured maximum sheath | Moisture MAE |
|---|---:|---:|---:|---:|---:|---:|
| Sand | 20.740°C | 22.034°C | −20.740°C | 43.632°C | 74.987°C | 0.06670 |
| Silt | 11.214°C | 11.273°C | −11.214°C | 37.207°C | 48.701°C | 0.01282 |
| Loam | 29.693°C | 29.726°C | −29.693°C | 44.271°C | 75.011°C | 0.00391 |

Moisture errors are fractions in m³/m³. Loam's relatively small moisture MAE does not establish correct thermal behaviour. All three temperature biases are strongly negative.

Sand's modelled drying drop is **0.01037**, against **0.10899** measured. Silt slightly wets at the nominal model probe instead of reproducing the measured drop of about 0.03184. Loam's modelled drop is about 0.00202 against 0.01084 measured. These results remain conditional on the assumed field/probe geometry; the recorded ±3 cm probe curves preserve a spatial sensitivity rather than a statistical confidence interval.

The alternative with water evolved through the assumed prehistory also completed: at 1 h/10 mm its sheath MAEs are 20.589°C sand, 11.142°C silt and 29.584°C loam. For sand the drop is about 0.01250. It does not solve the problem either, and its initial sensor state is not the same issue-time constraint as the fixed-water warm-up.

Closed-domain invariants and accepted local/global budgets establish numerical consistency of the adopted reduced equations. They do not establish that omitted contact, surface, material-temperature, shrinkage or atmospheric processes are negligible in the experiment.

## 5. Numerical and reconstruction sensitivities

### Thermal-only numerical checks

At 10 mm fine spacing, sand thermal MAE is 19.5966°C with 1-hour steps, 19.5919°C with 0.5-hour steps and 19.5913°C with 0.25-hour steps. The timestep variation is much smaller than the field mismatch.

At 0.25-hour steps, the 6→4 mm change shifts sheath MAE by about 0.0159°C sand, 0.0076°C silt and 0.0050°C loam. Expanding half-width/depth to 4.5/4.5 m changes MAE by about 0.1366, 0.1287 and 0.1113°C respectively relative to the 6 mm nominal domain. A ±3 cm centroid-depth shift produces a sand MAE span of about 0.317°C. These are numerical/scenario checks of this setup, not universal error bars.

### Coupled sand check

For the evolving-water prehistory scenario at 10 mm, liquid/vapour MAE changes from 20.5892°C at 1 h to 20.5851°C at 0.5 h and 20.5847°C at 0.25 h. The modelled drying drop is stable near 0.01250. At 0.25 h/6 mm, MAE is 20.7138°C and the drop is 0.01229. Thus neither this timestep refinement nor the tested mesh change approaches the observed 0.10899 drop.

The finer run's maximum reported global mass residual is approximately 6.84e−12 relative to stored water, and maximum coupled energy residual is about 4.29e−6 J/m per accepted outer-step diagnostic. These support the stated reduced balance, not experimental accuracy. Local residual acceptance was also added; whole-run summaries retain the maximum rather than averaging positive and negative local errors away.

### Thermal surface assumption

A separate zero-heat-flux top sensitivity, with the same 96-hour history and fixed materials, gives thermal MAEs 15.66 C sand, 9.65 C silt and 27.68 C loam, compared with 19.70, 11.12 and 29.28 C under the air-temperature Dirichlet assumption at the same numerical resolution. This is a material boundary-condition sensitivity, distinct from moving the far-domain edges. Zero flux is not a measured surface condition and is not selected as a fit. The supplied weather table contains air temperature, 0.8 m soil temperature and rain, but no radiation, humidity or wind series to independently specify a full atmospheric energy/evaporation balance.

### Unknown prehistory

Holding the first recorded current for 720 hours rather than 96 hours is an explicitly unobserved thermal-history scenario. Thermal-only MAEs become approximately 18.09°C sand, 9.45°C silt and 26.25°C loam. They remain large. The actual experiment had months of preceding operation, but those earlier loads and spatial temperatures are not recovered by choosing a longer constant warm-up. The better-looking scenario is not selected as a fitted “true history.”

## 6. Prescribed measured moisture: useful but conditional

The intervention supplies measured same-run near-cable moisture within 10 cm of each cable surface. It tests the thermal response when that moisture is supplied, rather than predicting it. Water added/removed and the corresponding local-temperature sensible enthalpy are recorded as an external intervention. Small thermal-step residuals do not make this an independently measured whole-system water/energy budget.

At 6 mm, both the strict and nominally clipped sand interventions stop at **285.5 hours** because a footprint correction would give nonpositive cable-interface resistance. No moisture was clipped before this failure. The problem is numerical geometry/admissibility, not missing conductivity support. That partial score is not used as a full-window success.

The same unaltered measured conductivity relation and moisture intervention complete at **4 mm and 2 mm**, without clipping. Sheath MAE is **9.3397°C and 9.3638°C**, respectively; model maximum sheath is about **63.15°C and 63.12°C**, still below the measured maximum of 74.99°C. Their roughly 0.024°C MAE difference supports the stability of this *conditional thermal diagnostic*.

The footprint admissibility check explains the earlier failure: an undersized 6 mm voxel footprint can demand a negative correction larger than the physical outer half-layer resistance as the surrounding sand dries. At the tested 4 mm geometry the effective footprint radii are not smaller than the cable radius; at 2 mm any negative correction remains safely smaller than the positive physical resistance over the supported conductivity range. Silently removing that correction would change the model during drying; refinement is the defensible remedy here.

Probe means do not equal an imposed point value automatically. The 3 cm diagnostic neighbourhood partly intersects the imposed near-cable zone, and its coarse-cell representation changes with mesh. Consequently the raw prescribed-moisture “moisture MAE” is not a prediction score, nor evidence of an independently calibrated sensor volume. The much more stable sheath response is the relevant conditional comparison.

For silt and loam, full-window prescribed-moisture MAEs remain approximately **11.064°C and 29.288°C** at 6 mm/0.25 h. Supplied probe moisture therefore cannot generally repair the thermal model. A thin dry region closer to the cable than the sensor, uncertain contact, actual material/construction properties and initial thermal state remain distinct hypotheses. Their effects have not been established merely by naming them.

## Hydraulic support of the drying inference

The [constitutive support table](Hydraulic_Constitutive_Support.csv) shows that measured sand K(theta) covers theta 0.0584-0.1325. Predicting the observed final sand theta near 0.0033 therefore requires dry-range hydraulic continuation even though the measured thermal curve supports that diagnostic. The retained log-suction fit RMS is about 0.310 decades for sand, 0.081 silt, 0.316 loam and 0.582 fluidized backfill. Retention is used as a processed measured curve; these fit residuals describe the continuation fit and are not direct errors of every retained retention point. They do not establish dry hydraulic conductivity. Source retention coordinates also extend beyond quoted porosity for some materials; those points are not silently treated as admissible pore occupancy.

Dry-range K, heat-driven vapour flux, replenishment and missing atmospheric exchange are therefore separate uncertain mechanisms. Numerical underflow/failure and conservation are corrected; dry-range constitutive identifiability is not. A small probe moisture error in loam does not identify near-surface cable contact or a thin dry layer closer to the sheath.

## 7. Supplementary MF_IV and SF V/VI checks

The final supplementary campaign completed **28 SF V/VI score rows and two MF_IV silt score rows**. These include overlapping loaded/quasi-steady subsets and conditional internal/external solves, not 30 independent experiments. The [complete score table](Supplementary_Reconstruction_Scores.csv) retains every reported target and subset. The following table uses all loaded rows (current >50 A) from the complete models, without selecting a favourable time segment:

| Experiment and soil scenario | Conductor/sheath bias | Conductor/sheath MAE | Pipe bias | Pipe MAE |
|---|---:|---:|---:|---:|
| SF V, undisturbed sand theta=0.122 | -17.37 C | 17.37 C | -4.03 C | 4.21 C |
| SF V, drier sand theta=0.049 | -10.00 C | 10.00 C | +0.76 C | 2.77 C |
| SF VI, undisturbed sand theta=0.122 | -9.91 C | 9.92 C | -1.95 C | 2.56 C |
| SF VI, drier sand theta=0.049 | -2.44 C | 2.54 C | +4.67 C | 4.77 C |
| MF_IV silt, cross-run theta=0.273 | -11.41 C | 11.41 C | unavailable | unavailable |

SF V and SF VI retain their separate measured currents and conductor/pipe targets (12194 serial loaded rows each); MF_IV silt has 5598 loaded rows. SF VI's drier scenario improves the conductor but worsens the pipe prediction. Choosing it on conductor MAE alone would conceal that conflict. MF_IV remains substantially underpredicted. These results do not establish a unique contact, grout or soil state.

Conditional stage-1 internal checks, driven by measured pipe temperature, give conductor MAEs 20.89 C for SF V and 7.15 C for SF VI. Conditional stage-2 external checks, driven by measured conductor temperature, give pipe MAEs 3.73/3.00 C for SF V and 2.19/5.56 C for SF VI under the undisturbed/drier soil scenarios. Both use observed boundary information and must not be described as complete independent predictions. The quick campaign tests the declared bottom-resting trefoil and nominal grout only; broader concentric/grout alternatives mentioned in the inherited assumption inventory were not run here.

For the five complete-model supplementary runs, the maximum absolute cumulative energy residual divided by total generated energy lies between approximately 1.5e-12 and 3.3e-11. The executed console log and final source hashes are archived. These check numerical accounting of the adopted model, not experimental energy closure or mesh convergence of every duct detail.

These experiments do not supply the coincident same-run moisture fields needed to experimentally validate hydraulic drying. Their thermal reconstructions can be run under labelled moisture scenarios, and SF's conductor/pipe measurements permit useful conditional internal/external checks. Cross-run MF_III moisture is not silently promoted to an SF or MF_IV observation. Grout conductivity remains the paper's nominal approximately 2.5 W/(m K); no fitted grout, contact or heat multiplier is introduced in the selected checks.

The initial supplementary pass revealed a timestep-cache defect during event-aligned standalone solves and is invalidated. The completed final table, rather than any preliminary console number, is the evidence linked here. It remains a thermal/scenario assessment, not validation of the corrected coupled moisture model.

## 8. What is established and what is still needed

The adopted conservative numerical formulation passes its verification problems. MF_III source/observable problems have been separated from numerical corrections, and the new evaluator preserves exact settings and status. The full-window underprediction survives the tested numerical refinements. Measured sand moisture improves a correctly labelled thermal diagnostic, while silt/loam show that the problem is broader than a single moisture forecast error.

The current evidence does **not** identify a unique cause of the remaining experimental discrepancy. In particular, it does not justify multiplying heat generation, choosing contact resistance from the evaluation temperature series, increasing vapour enhancement until the sand curve falls, or selecting a warm-up because its MAE is best.

The most useful missing evidence is the as-built cable/sensor coordinates and sheath-sensor identity/angle; the actual preceding load and initial spatial temperature/moisture fields; near-interface moisture/contact observations; and source-supported installed cable-layer, bedding and duct-fill properties. These distinguish contact/local drying from a wrong initial state or property representation. Measured FDR moisture 10 cm away does not uniquely determine conditions at the cable surface.

Next physical investigation should therefore preserve this verified baseline, resolve or explicitly bound those source/thermal hypotheses one at a time, and evaluate any justified extension against both temperatures and sensor-matched moisture with mass/enthalpy budgets. A new fit must identify its calibration data and keep evaluation distinct. No supported dry-out-time accuracy, thermal-runaway prediction, engineering current gain or independent experimental validation is claimed by this campaign.
