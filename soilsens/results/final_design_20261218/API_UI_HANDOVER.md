# Final SoilSens integration handover

Use `soilsens.src.assessment.assess_final` and `design_manifest()` for the consolidated research design. UI files have not been modified. The original radial and low-level coupled interfaces remain historical/research interfaces; their defaults are not the consolidated recommendation.

```python
from soilsens.src.assessment import assess_final, design_manifest

design = design_manifest()
result = assess_final(
    'ND_Northgate_5_ESE', '2021-08-17 08:00', 'trained_forecast',
    material_profile='darmstadt_sand_study',
    water_boundary='closed', fidelity='reference',
    arrangement='single_direct', prior_A=250., pre_h=96,
    horizon_h=72, T_limit_C=90.,
    search_checkpoint_dir='results/site_case_unique_journal', save=True,
)
```

This is a specified installation/material/prior-loading study, not a field-certified rating. The station supplies background environmental observations/forecasts. It does not identify native hydraulic curves or verify the assumed prior electrical loading. A sand profile must not be inferred from station name or silently substituted for a cohesive soil.

## Request contract

Required declarations are station, local archive issue timestamp, information mode, `material_profile`, and `water_boundary`. Supported modes are `fixed_reference`, `persistence`, `trained_forecast`, and `observed_future`. Display observed future as a **retrospective model reference**; it is not deployable forecasting or experimentally measured ampacity. The archive timestamps do not acquire an invented station timezone or UTC conversion at this interface.

The material profile currently accepted by the recommended API is `darmstadt_sand_study`: characterized sand bedding and a declared sand hydraulic native proxy. It is not a universal native-soil classifier. Silt, loam and unsupported wet states need separate defensible material characterization; their refusal is intentional. The low-level scientific factory retains other explicit materials/alternatives and their unresolved errors.

`fidelity='reference'` uses 2 mm fine cable spacing and 32 angular sectors; screening uses 4 mm/8 sectors. Surface reference additionally caps vertical spacing at 10 mm; surface screening at 20 mm. Geometry validity guards remain active. The manifest gives every constitutive option. Do not silently mix a screening benchmark with reference numerics in one score.

`water_boundary='closed'` explicitly excludes surface water exchange, while applying the background thermal profile at the declared thermal boundaries. `surface` uses hour-ending rain from the information mode and requires both `evaporation_mm_h` and `evaporation_source`. Demand is a nonnegative scalar or series on the environment time axis, including prehistory. A declared zero-demand scenario is allowed and must remain labelled. Future rain in forecast modes is unavailable and set 0, which is not a prediction of dry weather. No operational future evaporative-demand product exists. Do not populate it with observed future weather while describing the result as predictive. Rain sensible temperature currently defaults to the local soil temperature in the engineering service; the experimental Darmstadt runner explicitly supplies observed air temperature and labels that reconstruction.

Potential demand is reduced **at each active top cell**, using that cell's accepted old moisture and actual hydraulic material. Infiltration and evaporation are separate local liquid/vapour enthalpy fluxes; counters are surface-area means. The explicit `thermal_liquid_gain=7` enables the published sand cross term independently of the legacy `thermal_liquid=False` flag, which disables the alternative old retention-head scaling. Those flags are not interchangeable.

Default trained mode uses development-selected `GRUr_V4` seed 20260003. `model='GRUr_V4+PM'` and `+VM` explicitly request persistence moisture and the development-fitted blend. Statistical, LightGBM and other registered models can be selected explicitly; model provenance must remain attached. No forecast model/scaler/features were retrained or changed in this design adoption. Operational windows use whole hours; fractional research warm-up requires a declared `env_override`, which is an internal scientific/testing input rather than an ordinary UI upload.

The allowed installation parameters are `arrangement`, `cable_id`, `burial_m`, `backfill_width_m`, `x_half_m`, `depth_m`, and `circuit_spacing_m`. The installation builder enforces its supported construction/geometry. Display depth reference and conductor/circuit interpretation from the saved configuration. Do not convert three single-core conductors into an equivalent multicore cable. `prior_A` is the assumed historical current; default 96 h is a declared initialization scenario, not proof of equilibrium or actual site prehistory. Longer supported histories can be assessed separately.

## Electrical loading and response contract

Search defaults to a whole-horizon constant current, with 1 h search steps and 0.25 h verification. `load_shape_spec={'t_h': [...], 'values_A': [...], 'interpolation': 'hold'|'linear'}` supplies **absolute amperes** and exact event times covering0–horizon. In a search, its dimensionless multiplier is the unknown, initialized near1, and verification defaults to 0.125 h. A waveform result is not a current in amperes: multiply each supplied amplitude by the returned multiplier. Current values apply per specified conductor; circuit totals must not be substituted into I²R.

For a fixed assessment set `search=False` and either `proposed_A` or an absolute waveform. A fixed waveform cannot also supply `proposed_A`. Fixed assessments default to 0.25 h for constant load and.125h for waveforms. A temperature above the constraint is a valid diagnostic of an excessive proposed load, not a permissible rating.

Consume `status` first. Only an `ok` search with all three verification flags (`satisfies_limit_refined`, `resolved_thermal_upper_bracket`, `plus_1_exceeds`) supplies a supported numerical limit. Use `I_star_A` for constant searches, `multiplier` for shapes, and `search.verified_dt_h`/`accepted_trajectory_dt_h` for actual verification. Preserve upper/lower thermal brackets, initial temperature and whole-horizon peak/time. Numerical failure, work-budget exhaustion, inadmissible moisture, unsupported geometry, infeasible initial temperature, unbracketed limits and `unsupported_final_design` produce no usable rating. Never replace these by0A or the last successful candidate. No measured safety/ampacity certification follows from model-reference replay agreement. The accepted current is the lower feasible result across coarse and refined brackets. The larger tested peak determines the saved trajectory; use accepted_trajectory_dt_h rather than assuming the trajectory always uses the refinement step. The +1 A flag refers to violation by either member of this conservative numerical envelope; peak_plus_1_C is the finer probe alone.

Results contain design/profile identifiers, resolved options, forecast/model/scaler identity, environmental-array hash, imported solver/service hashes, numerical steps, initialization time and source-bound saved configuration/trajectories. Surface counters state their full prehistory-plus-future window. Preserve all of these with exported figures and tables. The waveform parser source and final wrapper source are bound to persistent request identity. A different source, forcing, waveform or model requires a new journal; no automatic signature migration is allowed.

## Long tasks and interruption

Run numerical assessment off the UI thread. Persist its request and per-job journal on disk; the current implementation is synchronous Python, not an HTTP job service. Do not claim that a REST endpoint or UI job manager has been built. A backend adapter can submit this function to its own worker, poll saved task status and expose the existing complete-only result contract.

Search journals use atomic, checksummed generations for warm-ups and candidate trajectories, including accepted 12 h progress. Resume using exactly the same request, source and journal directory. The final research campaign helper additionally serializes stage ownership and pushes verified checkpoints only to the correction branch. Its LIVE_STATUS is research execution status, not a production API endpoint.

Cancellation should leave accepted journals intact. Never treat an incomplete CSV prefix or stale LIVE_STATUS entry as a full-horizon result. Do not write to the same journal from two workers. Forecast residual paths, initial-state scenarios, material perturbations and numerical sensitivities remain separate uncertainties; an empirical temperature range is not an ampacity confidence interval.

The final initialization correction also binds both local thermal reference temperatures to the declared warm-up start. An older unused temperature buffer formerly caused a 0.208961°C full 72 h peak difference after the moisture-only correction. Old exact-window cases are unchanged; affected extra-buffer cases are preserved as diagnostics and rerun with separate final-source journals.

Native material detail: the engineering builder retains the declared Johansen thermal approximation (porosity 0.4, dry bulk density 1550 kg/m³, quartz proxy 0.5), while the native hydraulic curve is a Darmstadt sand proxy (porosity 0.391). These approximations do not identify station soil. Measured sand bedding and native thermal properties are not interchangeable. Exact material definitions are exported with DEFAULT_INSTALLATION_GEOMETRY.json; actual initialized states come from the profile and accepted state, rather than unused template scenario moisture/metadata. This limitation is retained explicitly instead of fitting new native parameters to cable error.
