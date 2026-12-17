# SoilSens: Darmstadt physical mechanism investigation

The conservative solver executes the complete available reconstruction records, but **field validation remains unestablished**. The thermal source audit did not uncover a missing order-one electrical heating factor. A calibrated static contact correction did not transfer reliably. The hydraulic experiments show that the unmeasured spatial soil-temperature field changes predicted drying substantially, even when the same measured sheath history is imposed. Neither problem can be reduced to one fitted parameter.

This report extends the preserved physical audit and paused checkpoint `323a1e0`, with resumption checkpoints `61c75ec` and `ed868c5`. Work is confined to `codex/physics-audit-corrections`; no merge to main is authorised. Historical results retain their original source versions. The final receipt records the exact subsequent checkpoint and file hashes.

## 1. Experimental separation and evidence

The original [Darmstadt field paper](https://doi.org/10.3390/en14217189) and [workbook dataset](https://doi.org/10.48328/tudatalib-665) govern experiment identity, electrical loading and observables. SF V/VI, MF IV CL/EVU/PV, and MF III are separate records. Same-run current and weather are used. MF IV and SF lack coincident local moisture in the supplied records, so their MF III-derived moisture values remain labelled cross-run scenarios. Conductor, exterior sheath and outer-pipe measurements are never treated as interchangeable targets.

V4 sections 16.7–16.8 and 20.11–20.14 define the reduced equations, reconstruction limitations and claim boundaries. The exact unavailable V4 continuation bundle is not claimed as reproduced. The corrected solver uses conservative liquid-plus-vapour mass, phase enthalpy and boundary exchange, guarded nonlinear acceptance, rollback and material ownership. Its existing architecture and default physical closures are retained. Optional contact, dry-tail and dry thermal limits are explicit scenarios; none is silently enabled to improve field error.

The original 24–648 h drying score remains distinct from the new full 24–840 h score and post-648 h rain/rewetting period. Serial sensor samples are not independent experiments. Moisture values are fractions in m3/m3, so a drop 0.10899 is 10.899 volumetric percentage points. Invalid negative observations remain preserved and are excluded from valid-target scores.

## 2. Thermal source, resistance, geometry and observables

The source audit checks 15 workbook/current/sensor mappings exactly and reproduces the electrical loss formula independently. At 300 A and 90 C the MV150 model gives 23.85095 W/m per cable. Checked legacy current-processing differences in integrated I-squared-R forcing are below 0.3%. Experimental open screens and low applied voltage do not justify adding normal-service screen/dielectric heat to these tests. These checks constrain the source hypothesis; they do not establish that all spatial and boundary assumptions are correct.

The model's polymer envelope is approximately 0.5023 K m/W and already includes unresolved semiconductive/screen/water-blocking layers as polymer. Increasing internal resistance arbitrarily is unsupported, especially when the target is the external sheath. Cable min/mean/max targets are retained. Their tested differences do not account for the general deficit, while unknown instrumented cable/angle remains a limitation.

The nominal MF III model uses the reconciled 6 m transverse width, two MV trefoils, 7 cm clear gaps, about 0.823 m centroid depth and a probe near 0.723 m. Figure-derived coordinates, passive inclusions, sensor support and initial spatial fields remain assumptions. The surface temperature follows air as a scenario, not a measured radiative/convective surface-energy balance. A 96 h heated prehistory and longer issue-conditioned histories do not recover the actual months of prehistory. A constant issue-temperature offset is not equivalent to a measured spatial initial field.

SF measured-pipe-boundary controls isolate internal cable/duct behaviour. For SF V, bottom-resting and concentric placement give roughly -21.08 and +11.88 C bias; refining the bottom mesh changes MAE only from 21.08 to 20.82 C. SF VI is less placement-sensitive. This leaves SF V placement, radiation/convection and homogenised-air treatment as substantial uncertainty. The molecular-air-only limit was refused where its footprint resistance was inadmissible; it is not a simulated physical success.

The complete SF rerun retains joint conductor/pipe errors:

| case | theta_scenario | conductor_MAE_C | pipe_MAE_C |
| --- | --- | --- | --- |
| SF_V_near_cable | 0.0511206 | 10.62 | 2.65063 |
| SF_V_undisturbed | 0.121671 | 17.5184 | 4.30184 |
| SF_VI_near_cable | 0.0511206 | 3.14778 | 4.34819 |
| SF_VI_undisturbed | 0.121671 | 10.1469 | 2.57353 |

For example, the lower-moisture SF VI scenario improves the conductor score while worsening the pipe score. This prevents selection from one observable alone. The assumed air closure and bottom placement are not validated by these scores.

## 3. Contact, dry layers, calibration and independent evaluation

The optional massless nonnegative contact resistance carries identical heat on both sides. Analytical tests verify the fixed-heat limit DeltaT=qR and unchanged steady ground heat flow. Its zero value preserves the corrected baseline. Thin-air-annulus equivalents use a declared conduction-only k_air=0.026 W/(m K); neither complete gaps nor their thickness are measured. Radiation/partial contact are unresolved.

The declared MF IV CL-silt calibration uses a heat-normalised mean discrepancy over 24–336 h. It yields R=0.50605746 K m/W, frozen before separate EVU/PV evaluation. EVU MAE becomes about 5.90 C versus 4.87 baseline; PV becomes 4.72 versus 4.87. Both issue-offset dynamic scores worsen. The effective resistance **fails reliable independent transfer** and is not adopted as a default physical contact correction.

With prescribed MF III measured moisture, a declared 20 mm dry zone gives sand/silt/loam sheath MAE about 5.82/6.88/21.71 C; a 1 mm air-gap equivalent gives 3.74/4.78/22.63 C. These interventions demonstrate possible thermal sensitivity. They supply a spatial moisture/contact state and therefore do not predict the dry zone or identify its true extent. The large loam deficit persists. No geometry, contact, conductivity or heat factor is chosen by minimum evaluation MAE.

The new complete supplied MF IV records cover 935.833 h for CL and 120 h each for EVU/PV; the paper's longer narrative is not synthetically extended beyond the supplied traces. Their defaults give:

| case | end_h | conductor_MAE_C |
| --- | --- | --- |
| fbf_CL_baseline | 935.833 | 3.55848 |
| fbf_EVU_baseline | 120 | 2.89859 |
| fbf_PV_baseline | 120 | 3.13309 |
| loam_CL_baseline | 935.833 | 35.8861 |
| loam_EVU_baseline | 120 | 29.192 |
| loam_PV_baseline | 120 | 15.7516 |
| sand_CL_baseline | 935.833 | 22.3711 |
| sand_EVU_baseline | 120 | 3.13804 |
| sand_PV_baseline | 120 | 4.09688 |
| silt_CL_baseline | 935.833 | 11.33 |
| silt_EVU_baseline | 120 | 4.87579 |
| silt_PV_baseline | 120 | 4.87652 |

These are conditional reconstructions using cross-run moisture and an assumed prehistory. Their heterogeneous errors do not establish a universal thermal resistance correction.

## 4. Isolating hydraulics from thermal underprediction

The completed electrical-heating sand experiment gives drying around 0.01015. Imposing measured sheath temperature, while letting the soil heat and water equations evolve together, increases drying to 0.0154734 with the optional explicit dry endpoint. This remains much smaller than measured 0.10898923. Low sheath temperature alone is therefore insufficient under this model and geometry.

A stronger experiment prescribes the **same complete spatial temperature history** to every hydraulic variant. That history comes from fixed-initial-moisture conduction driven by measured sheath; it is **not measured soil temperature**. A distributed thermostat supplies/removes the energy needed to maintain it, so it cannot be interpreted as a self-consistent I-squared-R prediction.

Under that temperature history, baseline drying is 0.07918583, substantially larger than the sheath-only constraint. The nominal probe-region maximum temperature rises from 50.894 to 61.940 C; the end difference is 11.493 C. Thus a matched sheath temperature does not imply a matched soil thermal field. Thermal resistance changes, latent/sensible transport and phase redistribution can move the drying front relative to the probe. Missing coincident soil temperatures prevent unique attribution to the hydraulic law.

All declared identical-temperature controls, including any partial failures, are retained below. A drying drop below zero means net wetting:

| mode | status | end_h | drying_drop | theta_end | moisture_MAE |
| --- | --- | --- | --- | --- | --- |
| baseline | ok_recovered_trajectory | 648 | 0.0791858 | 0.0330994 | 0.0557135 |
| balanced | ok | 648 | 0.0698809 | 0.0424044 | 0.0612554 |
| head_boundary | ok | 648 | 0.0791896 | 0.0330957 | 0.0557038 |
| no_gravity | ok | 648 | 0.10168 | 0.0106053 | 0.0457036 |
| retention_mualem | ok | 648 | 0.0794268 | 0.0328585 | 0.0556529 |
| beta1_no_liquid | ok | 648 | -0.00286743 | 0.115153 | 0.0816443 |
| cass_0p01 | ok | 648 | 0.110536 | 0.00174954 | 0.0136325 |
| thermal_liquid | ok | 648 | 0.0977798 | 0.0145055 | 0.0499834 |
| beta0 | ok | 648 | 0.00623378 | 0.106051 | 0.0700114 |
| beta1 | ok | 648 | 0.00962774 | 0.102658 | 0.0680096 |
| no_vapour | ok | 648 | 0.00622386 | 0.106061 | 0.0700179 |

![Conditional hydraulic mechanisms](Hydraulic_Mechanisms.png)

The predeclared clay=0.01 Cass/Saito scenario produces drying **0.110536** under the locked full soil-temperature history, with conditional moisture MAE **0.013633**. This demonstrates that this hydraulic family can produce severe sensor-region drying under that imposed temperature field. The phase ledger switches to vapour outflow with liquid inflow, showing that the direction of the probe's phase fluxes is state dependent. The clay fraction remains unmeasured, and this is not a parameter identified from the experiment.

With evolving coupled soil temperature but measured sheath, the same Cass scenario produces drying **0.0806465**, compared with **0.0154734** for beta=4 at the same 4 mm resolution. This independently shows that the hydraulic closure matters even after sheath temperature is constrained. It still misses the severe-drying trajectory.

The same already-declared scenario was therefore transferred out of the full-temperature reservoir, with no clay-fraction search or new contact/geometry fit:

| evaluation | status | end_h | drying_0_648 | sheath_MAE_24_648_C | error |
| --- | --- | --- | --- | --- | --- |
| default electrical 4 mm | ok | 840 | 0.0103131 | 20.7369 |  |
| measured sheath / evolving soil T | ok | 648 | 0.0806465 |  |  |
| electrical 6 mm | failed | 175 |  |  | ConfigError('Footprint correction gives nonpositive resistance; refine geometry') |
| electrical 4 mm | ok | 840 | 0.0169882 | 19.0373 |  |

The table uses a matched 0–648 h moisture drop and 24–648 h temperature window whenever those intervals complete. Prescribed sheath is an input, so its tiny residual is not reported as predictive temperature skill. Failed/partial transfer runs have no full-window score. The refined electrical Cass run completes 840 h, with full-record sheath MAE 18.286 C and substantial remaining underprediction; this is improvement without validation.

The 6 mm electrical case is a numerical footprint-resistance refusal, not a completed thermal or hydraulic evaluation. Its low partial MAE must not be compared against a full-record score. Refinement retains the physical scenario and the guard, without adding a contact resistance to hide an inadmissible subgrid connection. A conditional match under prescribed full soil temperature cannot be promoted to a self-consistent electrical reconstruction.

Some historical material `assumptions` strings describe the baseline beta=4 even for ablations. `Hydraulic_Execution_Settings.csv` reconstructs the actual constructor beta, vapour flags, gravity, liquid-K changes and Cass enhancement from the preserved runner. Those explicit settings and source versions govern control identity; the inherited baseline-description string does not override the executed mode.

The beta=1 reference is paired with beta=1/no-liquid so that suppressing liquid transport does not also silently change the vapour coefficient. At the nominal probe, suppressing liquid flow can produce net wetting, and ledgers can show liquid outflow with vapour inflow. This rules out the blanket interpretation that liquid replenishment always prevents the measured probe from drying. It does not imply liquid replenishment is absent immediately next to a hot cable.

Gravity-off and thermal-liquid scenarios are transport sensitivities under an unmeasured imposed thermal field. A closer endpoint in one such scenario is not an independent calibration or evidence to disable gravity. The far-head common-temperature run gives drying 0.0791896 versus baseline 0.0791858 despite net boundary loss 0.09324 m3/m; the distant boundary choice has little effect on this probe over this interval. The retained-WRC dry-K alternative gives 0.0794268. These bounded comparisons do not rule out nearer or different field replenishment. The complete trajectory, declared thermostat heat, phase budgets and measurement support matter. The common-temperature results are conditional mechanism tests, not competing validated physical fits.

## 5. Constitutive laws and primary literature

[Philip and de Vries (1957)](https://doi.org/10.1029/TR038i002p00222) and [Saito et al. (2006)](https://doi.org/10.2136/vzj2006.0007) motivate separate head- and temperature-driven liquid/vapour transport with sensible/latent heat and a specified surface balance. The implemented reduced model is not advertised as complete HYDRUS. The Cass/Saito diagnostic uses a moisture-dependent enhancement shape with explicitly unmeasured clay fraction, not a fitted heat multiplier.

[Peters and Durner (2008)](https://doi.org/10.1029/2008WR007136), [Peters (2013)](https://doi.org/10.1002/wrcr.20548) and the [dry-range identifiability study](https://doi.org/10.1029/2020WR028513) motivate separating capillary, adsorptive and film processes. The optional log-head tail to -1e5 m only removes the previous numerical moisture endpoint under a declared dry-state assumption. It does not identify film conductivity or constitute a complete PDI model. The dry thermal extension holds the driest measured conductivity to zero moisture; it does not clip moisture.

The measured sand K data cover theta approximately 0.0584–0.1325, whereas the severe-drying record extends far below that range. A source-only wet-calibration/dry-holdout test, with no temperature/FDR fitting, gives withheld log10-K RMS 0.1165 decades for the retained-WRC Mualem shape versus 1.0095 for the VG shape. This supports the former shape within that measured holdout, not its unmeasured dry continuation or a universal change across materials. The earlier radial alternative changes drying only from about 0.00732 to 0.00714.

[The related tank study](https://doi.org/10.1002/vzj2.20173) distinguishes apparent from conductive thermal conductivity and highlights temperature-dependent hydraulic measurements and hysteresis. Its separate parameters are not transplanted into the field. Combining measured effective conductivity with explicit latent flux remains a source-decomposition concern. The available field measurements do not justify an exact latent-conductivity subtraction; no proxy subtraction is promoted to a correction.

## 6. Numerical verification and failure boundaries

The final complete suite passes **151 tests**; logs and source provenance accompany the final receipt. No local/global acceptance tolerance was relaxed to obtain the reported field results. A failed numerical run remains failed, even when its partial score is attractive.

Old/current source processes take equivalent accepted next steps from both paused fields: max temperature difference below 5e-14 C, and identical water totals/balancing sources. Legacy restoration requires an externally recorded SHA256 and explicit migration opt-in. New checkpoints preserve settings signatures, balance arrays, thermal/moisture/head/time state and accepted accounting. Physical rejection restores the original live state. Prefix phase/energy maxima missing from legacy files are not manufactured; resumed cumulative diagnostics cover only the continued segment.

The 2 mm measured-sheath run finishes with status **ok** at **648 h**. Its maximum overlapping 2/4 mm probe-moisture difference is **0.00376016**. This is the measured scope of the comparison, not a general domain/constitutive convergence proof. Radial refinement and the locked-temperature 0.5/1 h check provide separate limiting checks; the latter differs by at most 1.82e-5 through 432 h.

The clean balanced coupled run fails at 598.5 h after adaptive retries. Its last accepted head is -99930.98 m near the assumed -1e5 m endpoint, with a maintained local sink at the driest cell. The sink is an assumed distributed forcing, not measured recharge. Endpoint proximity and imposed withdrawal diagnose the failure context; they do not prove a unique numerical or constitutive cause. Neither endpoint clipping nor an arbitrary further tail was added to force completion.

The old aliased balanced and subsequent controls in `mechanism_20261217/hydraulic_sand/INVALIDATED_SUBSET.json` remain invalid and excluded. They are preserved as execution evidence. Model ownership of mutable materials and dedicated regressions prevent that cross-case inheritance in the new controlled matrix.

A final audit identified a separate transaction defect: `ConfigError` (a `ValueError`) and cancellation could escape after a hydraulic advance without cleanup. It was documented and reproduced before correction. The current implementation adds restore-and-rethrow cleanup for nonretryable exits, named **all_exits_restore_v2**; the physical formulation remains unchanged. The old coarse Cass failed final NPZ is explicitly **inadmissible** and preserved with `FAILED_STATE_VALIDITY.json`; its accepted CSV prefix remains valid. Complete default/Cass replays and a corrected coarse refusal are recorded in `Transaction_Contract_Verification.json`. This repair changes rejected-state handling, not the successful numerical equations or acceptance tolerances.

The original common-temperature baseline completed 648 h, then report generation failed on a relative-path conversion. Its SHA-verified 648 h water state and complete scalar history recover that trajectory. Global water defect is about 1.54e-13 m3/m. Lost local/phase/thermostat accumulators remain unavailable. The code now resolves paths before execution; other common-temperature controls retain their full ledgers. SF metadata and rain-run path preflights are preserved separately from valid reruns.

## 7. Full MF III reconstruction, including rain period

Separate closed-water temperature windows are:

| bed | window | n | MAE | bias |
| --- | --- | --- | --- | --- |
| sand | drying_24_648 | 3716 | 20.7403 | -20.7403 |
| sand | post648_to840 | 1149 | 22.4535 | -22.4535 |
| sand | full_24_840 | 4865 | 21.145 | -21.145 |
| silt | drying_24_648 | 3716 | 11.2142 | -11.2142 |
| silt | post648_to840 | 1149 | 11.8414 | -11.8414 |
| silt | full_24_840 | 4865 | 11.3623 | -11.3623 |
| loam | drying_24_648 | 3716 | 29.6934 | -29.6934 |
| loam | post648_to840 | 1149 | 30.5097 | -30.5097 |
| loam | full_24_840 | 4865 | 29.8862 | -29.8862 |

![Complete MF III time histories](MFIII_Full_Record.png)

The full 24–840 h MAEs are approximately 21.145/11.362/29.886 C. Large systematic deficits remain despite numerical conservation. The default closed-water model cannot claim to reconstruct rainfall-driven rewetting.

A separate measured-rain/Epot=0 scenario uses the existing surface contract: infiltration=min(rain,Ksat), excess runoff, no ponding, and incoming rain temperature equal to air as an assumption. Hour-ending precipitation rates are used; 95.2 mm is supplied after issue through 840 h. Potential evaporation is an explicit zero scenario, not measured demand. No surface atmospheric energy balance is inferred. These runs retain accepted exchange counters and phase enthalpy. Their moisture scores are:

| bed | window | n | MAE | bias |
| --- | --- | --- | --- | --- |
| sand | drying_24_648 | 1155 | 0.0725851 | 0.0725671 |
| sand | post648_to840 | 319 | 0.0842573 | 0.0842573 |
| sand | full_24_840 | 1474 | 0.0751112 | 0.0750971 |
| silt | drying_24_648 | 1161 | 0.0130399 | 0.0127471 |
| silt | post648_to840 | 368 | 0.0107111 | 0.0094896 |
| silt | full_24_840 | 1529 | 0.0124794 | 0.0119631 |
| loam | drying_24_648 | 1161 | 0.00482688 | 3.13265e-05 |
| loam | post648_to840 | 368 | 0.0233053 | 0.0233053 |
| loam | full_24_840 | 1529 | 0.00927428 | 0.00563292 |

The rainfall sensitivity changes replenishment and rewetting, but does not validate the complete atmosphere–soil–cable problem. In particular, a model that already fails to dry before rain cannot be declared successful because its final wet state resembles a later measurement.

## 8. What is established and what remains unresolved

The audit establishes corrected conservation and nonlinear/numerical contracts, trustworthy case isolation, preserved execution provenance, independent contact-transfer testing, and strong conditional sensitivity to the soil thermal field. It excludes the tested small current-processing errors and a universally transferable fitted contact resistance as complete explanations.

It does not establish actual cable/soil contact, the spatial dry front, the real initial field, the FDR sensitivity kernel, dry-range film conductivity, field clay fraction, complete atmospheric demand or a valid universal temperature-dependent conductivity decomposition. The [EC-5 manufacturer specification](https://metergroup.com/products/ech20-ec-5-soil-moisture-sensor/) documents calibration and temperature limits; the field paper's nominal +/-0.03 moisture accuracy is not a Gaussian error bar or a basis for altering observations. No temperature correction is inferred using a simulated soil temperature. The severe-drying time history remains evidence to explain.

The decisive next evidence would be coincident spatial soil temperatures and sensor coordinates/orientation/calibration; field-material drying/wetting retention and K below theta=0.0584; conductive-versus-apparent thermal measurements across relevant temperatures; actual contact/placement observations; and the surface forcing needed for an independently specified water/energy balance. These measurements would distinguish a wrongly placed/insulated thermal field from an inadequate dry-range hydraulic closure. Additional unconstrained MAE fitting cannot make that distinction.

All hypotheses, failures, partial intervals, source snapshots, numerical results and historical outputs are retained. No operational rating, certified ampacity or field validation is claimed.
