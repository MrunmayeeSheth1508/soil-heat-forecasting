# Darmstadt mechanism investigation protocol

Checkpoint: `37568a8eb53b5f5ae02f8be99c157a9785bf83fe`, conservative correction implementation `2e7dea7`. Both are pushed only to `codex/physics-audit-corrections`; main remains at `b6e31bc7`. Later experiments use distinct directories and retain source hashes, configurations, trajectories, failures and execution-source snapshots.

Two questions remain separate: why electrical heating underpredicts cable temperatures, and why predicted sand drying is weak. Prescribing measured moisture is a thermal diagnostic; prescribing measured sheath temperature is a hydraulic diagnostic. Neither is an independent prediction. Conservation is a numerical contract, not field validation.

## Literature reviewed before extensions

| Primary source | Consequence for this investigation |
|---|---|
| [Verschaffel-Drefke et al., 2021 field experiment](https://doi.org/10.3390/en14217189) and original workbook, [dataset](https://doi.org/10.48328/tudatalib-665) | Reconcile each sensor/current column exactly. Keep SF V/VI, MF IV CL/EVU/PV and MF III separate. Nominal cable dimensions and experimental open-screen/low-voltage loss allocation constrain thermal-source hypotheses. Source diagrams do not supply every sensor/cable coordinate. |
| [Verschaffel-Drefke et al., 2022 tank experiment](https://doi.org/10.1002/vzj2.20173), sections 2.2–2.3 | Treat contact and apparent versus conductive thermal conductivity explicitly. The article distinguishes measured apparent conductivity from conductive conductivity and notes a small difference at 20 C. Its separate tank material parameters are not silently transferred to the field experiment. |
| [Philip and de Vries, 1957](https://doi.org/10.1029/TR038i002p00222) | Distinguish isothermal and thermal phase fluxes. Enhancement is a reduced closure, not a free heat-generation factor. |
| [Saito, Simunek and Mohanty, 2006](https://doi.org/10.2136/vzj2006.0007) | Separate liquid/vapour pressure and temperature fluxes and sensible/latent heat transport; surface exchange needs a declared water/energy boundary. Missing meteorological measurements are not replaced by invented observations. |
| [Mualem, 1976](https://doi.org/10.1029/WR012i003p00513) | Compare the existing fitted VG dry continuation with a capillary-only integral computed from the retained measured retention curve, anchored at measured K support. This is an alternative assumption, not a newly measured dry conductivity. |
| [Peters and Durner, 2008](https://doi.org/10.1029/2008WR007136), [Peters, 2013](https://doi.org/10.1002/wrcr.20548), [Iden et al. identifiability study](https://doi.org/10.1029/2020WR028513) | Film/adsorptive and capillary processes need distinct constraints. A retention fit alone does not identify the missing dry-range liquid-conductivity amplitude. Do not insert unconstrained film parameters by fitting cable-temperature MAE. |
| [Shahraeeni and Or, 2012](https://doi.org/10.1029/2011WR011036), [Novak, 2016](https://doi.org/10.1002/2016WR018874) | Use beta=1 and thermal-vapour-off ablations around the existing beta=4 assumption. Enhanced local flux need not cause proportionate net drying because phase flows and thermal gradients interact. Do not raise enhancement until a target is matched. |

## Optional contact formulation

The existing chain-to-footprint finite-volume connection receives a nonnegative static massless series resistance, in K m/W per cable. It transports exactly the same heat on both sides and has no independent energy store. With fixed cable heat q, the analytical limit is `Delta T_contact=q*R_contact`, while the steady ground solution is unchanged. Zero contact is exactly the checkpoint's formulation. Geometry correction and contact are separate; a contact value cannot rescue an inadmissible negative footprint correction.

For interpreting a scenario, a conduction-only thin annulus gives `R_gap=log(1+delta/r)/(2*pi*k_air)`, with declared `k_air=0.026 W/(m K)`. Gap width is not measured. Radiation and partial solid contact reduce a real gap's resistance; these annular equivalents do not identify shrinkage, gap coverage or actual construction. No artificial conductivity/heat multiplier is introduced.

## Calibration and independent evaluation

If a single effective resistance is calibrated, use MF IV constant-load silt only, a declared 24–336 h calibration window, and a heat-normalised mean temperature discrepancy. Freeze that value before examining separate MF IV EVU/PV loading records. Score both absolute temperatures and changes relative to the observed issue temperature. The latter conditions out one initial observation and is not an independently reconstructed initial field. A transferable effective resistance can remain non-identifiable with uncertain history, moisture and external thermal properties; improvement alone does not establish cable–soil contact as its cause.

Do not select contact, initial fields, boundary variants, dry-layer widths or hydraulic coefficients by the best evaluation MAE. Retain all predeclared scenarios. Only a supported correction is a candidate for reintegration; unresolved assumptions remain scenarios. Reintegrate only after both thermal and temperature-constrained hydraulic investigations have been independently assessed.

## Hypothesis register

| ID | Hypothesis | Discriminating experiment | Initial status |
|---|---|---|---|
| T01 | Wrong units/current/loss allocation explains large heat deficit | Exact workbook mapping; independent I-squared-R calculation; integrated-current preprocessing check | Mapping and algebra verified; evaluate magnitude |
| T02 | Underestimated cable polymer resistance explains all errors | Calculate known/envelope layer resistances; separate conductor and sheath observables | Envelope already includes unresolved layers as polymer; not a general explanation for sheath error |
| T03 | Averaging cable temperatures hides the actual sensor cable | Retain min/mean/max individual conductor/sheath values | Pending conditional SF controls |
| T04 | Assumed duct placement and homogenised air closure cause internal SF error | Measured pipe boundary, bottom versus concentric placement, molecular-air limit, finer mesh | Pending; no position selected by MAE |
| T05 | Unknown initial thermal field/surface boundary causes persistent offset | Preserve earlier history/surface controls; issue-conditioned heated-field experiment | Pending |
| T06 | Contact resistance can account for residual cable rise | Analytically verified optional interface; fixed 1/2 mm equivalent-gap scenarios; separately frozen transfer experiment | Pending; actual contact not measured |
| T07 | A thin dry zone inside the FDR distance explains thermal rise | Prescribed measured moisture plus independently declared 5/20 mm dry zones using the measured dry thermal curve | Pending; dry-zone moisture is supplied, not predicted |
| H01 | Sand drying is weak only because temperatures are too low | Same water model under electrical heat versus measured-sheath temperature reservoir | Pending full 648 h comparison |
| H02 | Thermal vapour coefficient is the controlling deficiency | No vapour; beta=0/1/4; regional liquid/vapour flux ledger | Pending |
| H03 | Liquid replenishment offsets local vapour-driven drying | No-liquid limiting ablation; regional phase fluxes; far-head boundary versus closed | Pending; ablation is not a proposed physical model |
| H04 | Unsupported dry K continuation controls the result | VG continuation versus measured-retention Mualem integral; preserve measured K nodes and report unsupported exposure | Pending; neither identifies film flow |
| H05 | Maintained-background forcing suppresses drying | Balance source computed from undisturbed profile; report net/gross exchange | Pending |
| H06 | Cartesian resolution or probe support hides the drying front | Fine-space/time checks and stored local fields; alternative sampling locations evaluated as uncertainty | Pending |
| H07 | Gravity/initial disequilibrium, rather than heating, dominates the probe drop | Gravity-off case and liquid/vapour regional flux budget | Pending |
| H08 | Missing atmospheric/surface and hysteretic/non-equilibrium physics is needed | Reconcile available weather/support and primary formulations before adding parameters | Remains unconstrained; no invented atmospheric observations |

The final register will state what the observed experiment establishes, what it rules out only within the tested scenario, and what it leaves unidentified. Failed/partial runs remain in the record.
