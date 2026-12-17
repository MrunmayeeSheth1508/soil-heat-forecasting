# SoilSens: physical corrections and controlled evaluation

17 December 2026 · baseline `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2` · local correction branch `codex/physics-audit-corrections`

The first correction campaign is implemented and verified. It fixes the confirmed conservation, nonlinear convergence, result-acceptance, rollback, geometry and forcing defects while retaining the existing finite-volume architecture. The corrected model still substantially underpredicts MF_III sheath temperatures and sand drying. Numerical correction has not been presented as experimental validation.

The audited checkout and its existing results remain unchanged. Changes are in the attached worktree at `C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting`. No branch was pushed, no PR was published, and no previous experimental output was replaced. The [patch](SoilSens_Physics_Corrections.patch) and [changed-source archive](SoilSens_Physics_Changed_Files.zip) make the implementation reviewable without relying on this chat.

## What changed

**Current-limit acceptance.** The search requires successfully solved feasible and thermally exceeded brackets. A numerical failure cannot establish the hot bracket. An unresolved interval returns an explicitly labelled tested lower bound, without a successful maximum current. Search and refined timesteps both constrain the candidate; the reported peak, margin and trajectory belong to the worst verified run. Refined infeasibility cannot retain plain `ok`. Multiplier tolerance is dimensionless, and the one-ampere verification probe accounts for declared waveform events.

**Conserved water and enthalpy.** Liquid and vapour now have explicit separate face fluxes. Liquid gravity and the optional liquid temperature/head factor are not applied implicitly to the vapour coefficient. The energy calculation transports liquid and vapour enthalpy across those same faces, subtracting changes in stored vapour enthalpy. The former local phase term that lost energy in a closed domain is removed.

With vapour storage enabled, a local phase-equilibrium update after heating conserves transported total water and total sensible-plus-vapour enthalpy together. The accepted temperature becomes the next hydraulic old temperature. Positive-pressure water-equivalent storage is separated from physical pore-air occupancy, preventing negative vapour storage. Extra compressed-water storage has liquid sensible capacity; conductivity is evaluated at saturation.

The reduced enthalpy reference is liquid water at 0°C. Constant vapour specific heat is explicitly assumed at 1850 J/(kg K); the existing latent heat at 20°C sets the reference offset. Solid heat capacity remains fixed at 30°C in the 2D approximation, as in V4. This is a conservative reduced model with first-order splitting, not a complete simultaneous thermodynamic mixture model.

**Nonlinear and energy acceptance.** The full implicit hydraulic Jacobian includes vapour conductivity derivatives, including head boundaries. Accepted water steps require local and global physical-volume residuals. Both thermal APIs now refuse exhausted nonlinear iterations and unacceptable local energy residuals. Coupled steps independently check local/global total-energy budgets. Hydraulic continuation fit failures are explicit, underflow warnings are removed, and exposure outside measured hydraulic support is recorded. Neither finite fit residuals nor continuation are relabelled as measured accuracy.

**Properties, geometry and state.** Cable-footprint corrections are recalculated when surrounding conductivity changes. A nonpositive resulting resistance is refused and requires spatial refinement. The correction switch is model-specific rather than changed globally when a coupled model is created. Two-trefoil clear spacing is corrected; overlapping/out-of-domain cables and cables that do not fit their ducts are rejected. Duct air equivalents are recomputed for the selected cable diameter. Multi-cable near-moisture diagnostics use a union around actual cable axes.

Snapshots restore surface counters as well as physical state. Accepted hydraulic exchanges supply the surface accounting, rather than reevaluating evaporation after the fact. Accepted substep records retain internal peaks and aggregate diagnostics. Exact horizon endpoints and declared forcing events are resolved. The radial solver now uses cellwise material enthalpy with nonlinear secant capacities, and compares storage over matching issue-to-final intervals.

**Boundary and input contracts.** Environmental head boundaries carry external temperature for water enthalpy and consistent optional liquid head conversion. Surface infiltration and evaporation have separate liquid/vapour energy fluxes. Rain remains hour-ending interval data; potential evaporation and incoming rain temperature remain explicit assumptions when not measured. No atmospheric energy balance is invented.

Custom warm-up duration and proposed zero current propagate correctly. Batch load shapes require a defined waveform; the historical names alone have no supplied authoritative definition and are refused. Corrected assessments record formulation, source and environmental-input hashes. Resuming a file from another/unrecorded formulation is refused without rewriting it. The separate historical ML residual-pool protocol issue has not been advertised as corrected by this physics campaign.

## Verification and quantitative corrections

The final complete suite passes **129 tests**: the original 104 plus 25 new regression items. Existing tests were strengthened where “total water” previously meant liquid only; the nonlinear-retry test now uses a nonequilibrium state, since an equilibrium state correctly needs no factorisation. The [captured final log](Physics_Corrections_Tests.txt) records the executed result. The new cases verify invariants and failures rather than fitted experimental agreement.

Identical diagnostic problems were run in separate processes against the frozen and corrected implementations:

| Diagnostic | Frozen implementation | Corrected implementation |
|---|---:|---:|
| Closed two-cell energy defect over 60 s | −36.8139 J/m | 0 to reported precision |
| Unaccounted total water during sealed 20→80°C heating | 3.69236e−8 m³/m | 0 to reported precision |
| Vapour-enabled residual/Jacobian relative difference | 3.77526e−4 | 4.21842e−11 |
| Constant-capacity radial enthalpy-report maximum fractional error | 0.997188 | 0 to reported precision |
| Search failing numerically above 100 A, physical limit 264.575 A | `ok`, 99.9023 A | `unresolved_thermal_bracket`; no maximum current |

These are manufactured verification problems, not field error estimates. Their raw results, tests, source hashes and experiment scripts are included in [the evidence archive](Physics_Corrections_Evidence.zip).

The supplementary reconstruction checks exposed an additional timestep-cache defect: nearly coincident forcing times could create tiny steps, while the old cache rounded distinct durations to the same factorisation key. Event alignment made the problem visible. The final implementation coalesces round-off-coincident events while preserving endpoints, uses exact tiny-step keys, and permits nearby ordinary durations to share only a preconditioner with residual refinement against the actual matrix and an exact-factorisation fallback. Local thermal energy acceptance independently guards the result. The affected preliminary supplementary outputs are explicitly invalidated; their numbers are excluded from the final experimental findings.

## Experimental work completed

The [reconstruction findings](Stage_3_Reconstruction_Findings.md) document **89 MF_III diagnostic runs/settings**, including frozen/corrected comparisons, separate reconstruction changes, full-window liquid/vapour runs, timestep/mesh/domain/depth/history checks, and measured-moisture interventions. **87 completed and two were correctly refused** when the 6 mm footprint resistance became nonpositive during prescribed sand drying. The same diagnostic completed at 4 mm and 2 mm, without clipping measured moisture.

Each full-window MF_III temperature comparison uses the same-run target over hours 24–648, with 3716 serial paired temperatures. No extra heat, contact or dry-conductivity multiplier was fitted. The final source-derived scenario uses a 6 m transverse field, a nominal approximately 0.823 m MV centroid depth interpreted from Figure 2's lower row, exterior sheath sampling, first valid local moisture and measured same-run loading. Exact sensor placement, spatial initial conditions and months of prehistory remain unavailable. The [provenance table](Stage_3_Parameter_Provenance.csv) distinguishes measured quantities, derivations and assumptions.

For issue-time moisture preserved during a 96-hour thermal warm-up, followed by coupled transport at 0.5 h/6 mm, sheath MAEs remain **20.74°C sand, 11.21°C silt and 29.69°C loam**. Sand's modelled moisture drop is about **0.01037**, versus **0.10899 measured**, using first/final-point definitions. These are not the earlier base2 configuration or its day-mean drying metric.

Prescribing measured sand moisture in the stated near-cable zone reduces thermal MAE to **9.34–9.36°C** on admissible 4/2 mm grids. This uses future measurements and external water/enthalpy exchange; it is a diagnostic, not a moisture forecast. Silt and loam remain about **11.06°C and 29.29°C** under their prescribed-moisture diagnostics. Their errors cannot generally be assigned to an inaccurate predicted moisture series alone.

The supplementary SF V/VI and MF_IV silt thermal campaign also completed. Joint conductor/pipe comparisons preserve conflicting scenario effects: drier sand improves SF VI conductor MAE but worsens pipe MAE. The [full supplementary table](Supplementary_Reconstruction_Scores.csv) and reconstruction report retain all score rows; these cross-run moisture scenarios do not validate drying.

## Remaining limits and disposition

The [issue disposition](Physics_Audit_Issue_Disposition.csv) records 16 implementation corrections, eight bounded modelling/verification limitations, and two still-open source/reconstruction issues from the original 26 findings. “Corrected” applies to the documented contract, not to universal model validity.

The Southwire reference AC resistance discrepancy remains unresolved at the level of the applicable manufacturer loss/bonding definition. It was not patched with an unexplained heat multiplier. Sharp wet/dry interface accuracy, geometry-dependent footprint admissibility, duct contact/convection, native hydraulic proxies, temperature-dependent material behaviour outside the reduced regime and atmospheric surface closure remain limitations. The 0–95°C active-ground check does not supply missing freeze/boiling physics.

MF_III remains experimentally unresolved. The defensible result is a more truthful, conservative and verifiable solver, plus a controlled diagnosis of the remaining mismatch. The present evidence supports further source-based investigation of local thermal state/contact/material representation and the location of drying relative to the probe; it does not justify tuning multiple uncertain parameters until MAE falls or reporting a validated cable rating.
