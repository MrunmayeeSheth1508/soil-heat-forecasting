# Resume Darmstadt mechanisms after the user-requested pause

## Current branch and safety of evidence

Work only on `codex/physics-audit-corrections`. The user explicitly authorised pushing this branch, never merging main. Initial checkpoint commits: `2e7dea7`, `37568a8`. The original checkout and inherited result files remain unchanged. Read `research/20261217_physics_checkpoint/README.md`, the completed implementation/reconstruction reports, `DARMSTADT_MECHANISM_PROTOCOL.md`, and the current hypothesis register before continuing. Never overwrite or reinterpret previous outputs as a new solver version.

The current solver formulation is `conservative_phase_enthalpy_v5_owned_materials`. It adds an optional nonnegative per-cable massless series contact resistance (default zero), an optional explicitly assumed dry-retention endpoint (default off), and a finite dry thermal-conductivity continuation (default off). Near-zero-flux Newton stopping uses tight physical-volume tolerances alongside the existing final mass acceptance. Coupled models own copies of mutable hydraulic materials. The latest performance change reuses the already known head in the standard Kelvin coefficients; custom material overrides are respected. A 15,000-state comparison found maximum relative coefficient change 6.4e-16 and a 5x field-evaluation speed ratio, not a claimed whole-run speedup.

Cass/Saito enhancement lives in the experimental diagnostic module, not the default material. Its clay fractions 0.001/0.01/0.1 were declared uncertainty scenarios, never selected by MAE; field clay fraction is not measured. The assumed pF=7 dry endpoint and constant thermal dry limit do not constitute an identified film-flow/PDI model. The endpoint's admissibility guard can reject materials whose retained endpoint is already drier. Do not apply the sand option blindly to every bedding.

## Exact interrupted state

Read `soilsens/results/darmstadt/mechanism_20261217/PAUSED_AT_USER_REQUEST.json`. Saved full states:

- `hydraulic_fine/sand_dry_endpoint_accepted_state.npz`: 216 h, 2 mm, dt=0.5 h.
- `hydraulic_controls/sand_dry_endpoint_balanced_accepted_state.npz`: 576 h, 4 mm, dt=0.5 h.
- `locked_temperature/baseline_accepted_progress.csv`: scalar trajectory through 432 h only. Its **water field is absent**. Restart in a NEW directory using `locked_temperature/temperature_field.npz`; do not invent a field from the probe value.

NPZ state has full `T`, `theta`, `u`, `t_h`, `water_in`. It does not by itself encode every model parameter, original balance array or previous diagnostics. Rebuild the exact case from `request.json`, source template and the archived executed source; initialise original coefficients and the original undisturbed balance before restoration. Then set T/theta/u/water/time, restore hydraulic temperature history, and reassemble properties. A validated CLI resume path has not yet been implemented. A fresh run in a new directory is safer until that path is verified. Progress CSV may lag a saved full state by half a step due to the experimental write order.

Archived `source_snapshots` preserve executed intermediate runners/physical files. The two paused coupled runs started before the latest known-head performance change. Do not silently stitch solver hashes: either reproduce their source version or document and verify a numerical-equivalence continuation. Any partial-score record remains partial, even if a scalar MAE looks favourable.

## Invalid and provisional work

`hydraulic_sand/INVALIDATED_SUBSET.json` excludes old balanced and subsequent controls that could inherit beta/K changes through cached materials. Earlier explicitly set baseline/electrical/no-vapour/beta1/beta0 cases retain their settings. The clean `hydraulic_controls` run uses model-owned material copies but is incomplete. Do not select old invalid results by low error.

The first `sf_internal` attempt failed configuration validation before simulation; `sf_internal_v2` is the physical campaign. The first `mfiv_baseline` used rounded example coordinates and was refused for tiny overlap; `mfiv_baseline_v2` uses the exact tangent trefoil and is the valid campaign. Preserve both attempts.

**Before running the remaining locked-temperature controls:** replace its provisional `[7.7,10,14]` deep background in balanced/head setup with the actual profile from `temperature_field_config.json`. Those planned controls were not completed. This is a pending experimental-helper correction, not a new physical observation. Locking a full soil temperature field is itself a conditional reservoir experiment; only sheath history is measured.

## Completed evidence and next scientific actions

Read `checkpoint_case_register.csv`, `hypothesis_register.csv`, and individual JSON/config/CSV files. Thermal MF III covers 21 completed settings; SF V/VI conditional controls, MF IV all four CL beddings, a frozen CL-silt resistance and separate EVU/PV evaluations are saved. The effective 0.50606 K m/W resistance did not transfer reliably and must not become a default contact correction.

The source-only withheld-K test favours the retained-WRC Mualem shape for sand within the withheld measured range (0.1165 versus 1.0095 decades RMS) but does not validate conductivity below the measured dry limit. No FDR/temperature target entered that fit. Radial dry-K alternatives barely change probe-scale drying. Literature-shaped vapour scenarios matter more but still do not reproduce severe observed drying in the radial limiting problem.

Finish the isolated temperature-constrained controls and assess the existing full 2D result (drop 0.01547 vs observed 0.10899), phase-flux ledgers, spatial support and numerical refinement. Do not claim temperature correction alone resolves drying. Optional closures, initial fields, contact and sensor geometry remain distinct uncertainties; do not combine fitted changes to chase MAE.

Only after the independent thermal and hydraulic investigation has been assessed should justified changes be reintegrated and the complete reconstruction rerun. That final reintegration has NOT happened. Consider the full available MF III 840 h record, distinguishing primary 24–648 h drying scores from subsequent rain/rewetting; preserve SF V/VI and MF IV CL/EVU/PV as different records. The existing surface model lacks a full atmospheric energy balance; rain-only/Epot=0 is a labelled scenario, not measured evaporation.

From repository root, use the pinned numerical environment in the first checkpoint and run `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q`. Each diagnostic CLI requires a NEW output directory. The archived workspace helpers retain some original absolute paths and should be treated as execution evidence unless their ROOT/output are explicitly adapted. No source document, failed run, test or historical output should be deleted.


## Verified resume update

The new `checkpoint_io.py` and diagnostic CLI restoration path pass three dedicated tests and the full 145-test suite. Old/current source one-step checks at 216/576 h agree within floating-point roundoff; see `results/darmstadt/resumed_20261217/continuation_equivalence.json`. Legacy state hashes remain immutable. Prefix diagnostic accumulators are unavailable and are not invented. The balanced continuation failed at 598.5 h, with its last accepted field saved. Fine-grid and locked-temperature controls are active in fresh directories. The saved-profile background correction described above is implemented; no provisional-background balanced/head run is treated as completed evidence.
