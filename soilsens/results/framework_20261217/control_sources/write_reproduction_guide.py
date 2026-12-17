from pathlib import Path
import json,sys,platform,importlib.metadata,hashlib
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217'


def main():
 versions={}
 for package in ['numpy','scipy','pandas','torch','lightgbm','scikit-learn','matplotlib','pytest','psutil','joblib','PyYAML']:
  try:versions[package]=importlib.metadata.version(package)
  except importlib.metadata.PackageNotFoundError:versions[package]=None
 metadata=dict(python=sys.version,platform=platform.platform(),packages=versions,scope='Current verified local environment; package names/versions only. Historical experiments retain their own source identities. Byte-bound checkpoints require matching source bytes and material/grid signatures.')
 (B/'REPRODUCTION_ENVIRONMENT.json').write_text(json.dumps(metadata,indent=2))
 text='''# Reproduce or resume the verified SoilSens framework checkpoint

Run from the repository root on `codex/physics-audit-corrections`. Do not merge main. `REPRODUCTION_ENVIRONMENT.json` records Python and numerical-library versions; raw archive provenance is in `audit/archive_file_manifest.csv`, dataset paths in `soilsens/data/MANIFEST.md`, and the original V4 source is preserved in this stage. Keep all existing historical output folders.

## Read current state before executing

- `AMPACITY_PROGRESS.json`: all45requested constant-current searches, actual complete/refused counts and active process IDs.
- `FOLLOWUP_LIVE_STATUS.json`, `PERIODIC_CHECKPOINT_STATUS.json`: derived-result refresh and pushed-checkpoint status.
- `FOLLOWUP_EXECUTION_CHECKPOINT.json`: workers and checksums of accepted physical states at a frozen checkpoint.
- `CURRENT_VERIFICATION.json`: passing full-suite log, test count and exact production source hashes.
- `FORECAST_SELECTION_POLICY.json`: retained2012–2015training/2016–2017internal-validation policy and checked selected model/scaler.
- `consolidated/V4_Current_Requirement_Register.csv`: checked evidence paths, completed scope and outstanding limitations for34requirement groups.

## Numerical verification and result regeneration

```powershell
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider
python soilsens/scripts/evaluate_population_progress.py
python soilsens/scripts/consolidate_engineering_extended.py
python soilsens/scripts/consolidate_surface_variants.py
python soilsens/scripts/consolidate_execution_followup.py
python soilsens/scripts/consolidate_sf_evidence.py
python soilsens/scripts/v4_current_matrix.py
```

Postprocessors score complete trajectories only. The primary population requires complete nine-mode case groups; no partial72h or840h prefix is substituted for a full run. Raw refusals remain in registers. The stored sampled-indicator exceedance duration and the postprocessed linear-crossing duration are distinct, labelled approximations.

## Resume the issued engineering population

First check the live process list to avoid starting a second owner of an already-running task. Missing requests are listed in `POPULATION_MONITOR.json`; all original171specifications are in `engineering_population/specs.json`.

```powershell
python soilsens/experiments/coupled/framework_engineering.py --job <exact_job_id_from_specs>
python soilsens/experiments/coupled/incremental_rating_replays.py
python soilsens/experiments/coupled/finalize_population.py
```

The first command skips `COMPLETED.json` and restores input/source/material-bound journals for incomplete jobs. OS locks serialize concurrent attempts. The frozen population and associated replays use `framework_service.py` plus exact archived service bytes and checked dependencies. Its constant-loading protocol is unaffected by the later public fixed-waveform and initialization corrections; journal identities are never rewritten. If a dependency changes, the runner refuses rather than resuming incompatible state. Use its archived source checkout or a separately named new experiment.

The original3-worker and additional2-worker batches take the same frozen jobs from opposite ends; locks and completed receipts prevent duplicate numerical integration. Their manifests/logs remain under `recovery_151905/rating` and `ampacity_boost_*`. Do not rerun preparation into the existing stage.

## Resume standalone engineering controls

```powershell
python soilsens/experiments/coupled/fixed_waveform_engineering.py
python soilsens/experiments/coupled/waveform_current_search.py
python soilsens/experiments/coupled/engineering_resolution.py
python soilsens/experiments/coupled/engineering_resolution_rating.py
```

Completed studies skip without overwriting their executed-source/protocol manifests. Before running incomplete studies, match their stored service/physical source identity. Older public-v2waveform studies retain their exact source under `source_before_initialization_time_fix`; they completed before the public initialization correction. The finer ampacity control waits for the initialization correction's verified completion receipt. A waveform search returns a multiplier and derived RMS/peak currents, not a constant-current Istar.

## Resume a physical surface continuation

Use the acceptedNPZ, its SHA256, matching accepted records and original issueNPZ. Retain the old folder; use a new output folder and the original surface spacing and timestep:

```powershell
python soilsens/experiments/darmstadt/local_surface_diagnostic.py --root . --out <new_folder> --end 840 --h-max-y <0.01_or_0.02> --dt <0.5_or_0.25> --resume-state <accepted_state.npz> --state-sha <sha256> --resume-records <accepted_progress.csv> --resume-issue <original_issue_state.npz>
```

The explicit cellwise surface variant is required. Strict configuration/material/grid checks remain active; never relabel a different grid or physics state as compatible. Preserve `INTERVENTION.json` and the exact `runtime_patch_at_start.py` source snapshot. Update the postprocessor's source-folder reference if a new continuation folder supplies the completed run.

## Training and cache integrity

Primary12replicated fits, blocked/generalization fits, selected checkpoints, scalers and predictions are retained. The separate mask/age study was not promoted after poorer development scores. Use each training completion manifest and optimizer/RNG checkpoint; do not retrain completed fits to recover an interrupted engineering run. Large generated featureX.npyfiles remain locally on disk and are gitignored; their builder/source/split manifests permit reconstruction. They are not the sole copy of trained weights, predictions or scientific results.

## Interpretation

Darmstadt measured conductor, sheath, pipe and moisture observables are distinct. Conditional prescribed-temperature diagnostics, electrical hindcasts, calibrated scenarios and forecast-driven engineering cases retain separate scope. USCRN cases use a specified sand installation with proxy hydraulics, not measured station cable installations. Subsequently observed-environment ratings are retrospective model references. Neither within-model forecast differences nor successful conservation establishes experimentally measured ampacity or safety certification. Initialization, material/model discrepancy, numerical resolution and empirical forecast-residual spread remain separate sensitivities.
'''
 (B/'REPRODUCE_CURRENT.md').write_text(text,encoding='utf8');print('REPRODUCTION_GUIDE_AND_ENVIRONMENT_SAVED')


if __name__=='__main__':main()
