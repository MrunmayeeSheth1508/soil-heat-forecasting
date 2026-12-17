"""Preserve completed and interrupted research at the user's requested pause."""
from pathlib import Path
import csv,hashlib,json,shutil,subprocess,zipfile
import numpy as np
import pandas as pd

BASE=Path.cwd();ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
RESULT=ROOT/'soilsens/results/darmstadt/mechanism_20261217'
DEST=ROOT/'research/20261217_darmstadt_mechanisms_checkpoint'
DEST.mkdir(parents=True,exist_ok=False)
(DEST/'.gitattributes').write_text('* -text -diff -whitespace\n',encoding='utf8')
(RESULT/'.gitattributes').write_text('* -text -diff -whitespace\n',encoding='utf8')

def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

invalid={'hydraulic_sand/sand_balanced','hydraulic_sand/sand_no_liquid','hydraulic_sand/sand_retention_mualem','hydraulic_sand/sand_head_boundary','hydraulic_sand/sand_no_gravity'}
rows=[]
for folder in sorted(RESULT.iterdir()):
 if not folder.is_dir():continue
 for p in sorted(folder.glob('*.json')):
  if p.stem.endswith('_config') or p.stem in ['request','INVALIDATED_SUBSET']:continue
  try:j=json.loads(p.read_text(encoding='utf8'))
  except Exception:continue
  if 'status' not in j:continue
  key=folder.name+'/'+p.stem
  rows.append(dict(study=folder.name,case=p.stem,recorded_status=j['status'],evidence_status='invalidated_material_alias' if key in invalid else j['status'],completed_end_h=j.get('completed_end_h',j.get('completed_h')),thermal_MAE_C=j.get('thermal',{}).get('MAE'),drying_drop=j.get('model_drying_drop'),result_path=p.relative_to(ROOT).as_posix(),sha256=sha(p)))
pd.DataFrame(rows).to_csv(RESULT/'checkpoint_case_register.csv',index=False)
paused=[]
for group,label in [('hydraulic_fine','sand_dry_endpoint'),('hydraulic_controls','sand_dry_endpoint_balanced')]:
 p=RESULT/group/(label+'_accepted_state.npz')
 with np.load(p) as data:
  paused.append(dict(study=group,case=label,status='paused_at_user_request',latest_saved_state_h=float(data['t_h']),state_path=p.relative_to(ROOT).as_posix(),state_sha256=sha(p),grid_shape=list(data['theta'].shape),state_contents=data.files,notes='Accepted full T/theta/u/water-in state; reconstruct model, original boundary/balance and coefficient settings before restoring. No CLI --resume exists yet. Progress CSV may end half a timestep before this state because of write order.'))
p=RESULT/'locked_temperature/baseline_accepted_progress.csv';frame=pd.read_csv(p)
paused.append(dict(study='locked_temperature',case='baseline',status='paused_at_user_request',latest_saved_trajectory_h=float(frame.t_h.max()),trajectory_path=p.relative_to(ROOT).as_posix(),trajectory_sha256=sha(p),notes='Water spatial state was not saved by this experimental runner. Do not reconstruct it from the scalar probe. Rerun from zero in a NEW output directory using the preserved full temperature_field.npz.'))
dump(RESULT/'PAUSED_AT_USER_REQUEST.json',dict(reason='User requested commit/push everything and pause because limits are exhausted.',active_processes_stopped=True,paused_cases=paused,unstarted_cases='Read request.json per study; cases after the interrupted case were not executed. Locked-temperature planned modes are in its script and execution log.',reintegration_status='Not performed: both mechanisms were investigated independently, but fine/background controls and complete final reintegrated reconstruction remain unfinished. Do not present them as completed.',important_pending_fix='locked_temperature_hydraulics.py planned balanced/head controls contain a provisional hardcoded 14 C deep background. Derive it from temperature_field_config.json before running those controls. No such control result was completed.'))

hypotheses=[
('T01','Electrical losses / source mapping','Exact workbook values and manual I-squared-R calculations agree. Integrated-current preprocessing differences are below 0.3% for the checked records.','Checked; no evidence of an order-one source factor.'),
('T02','Cable layers / observable','The polymer envelope is about 0.5023 K m/W and already includes unresolved layers as polymer. Conductor and sheath targets remain separate.','Larger arbitrary cable resistance is not justified; sheath discrepancy remains.'),
('T03','Which cable was instrumented','SF retains mean/min/max cable targets; mean-to-max changes are small in these controls.','Unknown sensor identity/angle remains a source limitation.'),
('T04','Duct placement / air approximation','SF V pipe-conditioned bias changes from about -21.08 C bottom-resting to +11.88 C concentric; fine bottom mesh gives MAE 20.82 C. SF VI placement sensitivity is much smaller.','Large SF V geometric/air-closure ambiguity; no placement chosen by MAE.'),
('T05','Initial thermal field / history','Issue-matched 720 h thermal prehistory still gives prescribed-moisture MAE about 7.44/9.02/23.85 C sand/silt/loam.','Tested history shapes do not resolve the general mismatch; actual history remains unavailable.'),
('T06','Static contact resistance','A frozen effective R=0.50606 K m/W from MF IV CL silt gives EVU MAE 5.90 C versus 4.87 baseline; PV 4.72 versus 4.87. Issue-offset dynamic scores worsen in both.','Not a validated transferable contact correction; zero remains default.'),
('T07','Local drying / spatial support','With prescribed moisture, a 20 mm dry zone gives sand/silt/loam MAE 5.82/6.88/21.71 C; 1 mm air-gap equivalents give 3.74/4.78/22.63 C. A 20 cm moisture zone gives sand MAE 6.35 C.','Conditional scenarios improve some temperatures but do not identify actual contact/dry-layer geometry.'),
('H01','Only low heating causes weak sand drying','Electrical sand run drying drop 0.01015; measured-sheath 2D run with explicit dry endpoint gives 0.01547, versus measured 0.10899.','Thermal underprediction is not the sole explanation within tested assumptions.'),
('H02','Vapour closure','2D beta=1 drop 0.00981; thermal-vapour-off 0.00624; no-vapour 0.00623. Radial Cass/Saito shapes over unfitted clay fractions give drops about 0.0367-0.0381.','Vapour assumptions matter; no enhancement is selected by field MAE. Full 2D literature-shaped closure not yet evaluated.'),
('H03','Liquid replenishment / condensation','Regional budgets distinguish liquid outflow and vapour inflow at the nominal probe. Some no-liquid limits fail at dry support and may wet parts of the probe region.','Do not equate local near-cable drying with FDR-volume drying; controlled comparisons remain bounded.'),
('H04','Dry constitutive continuation','Retained-WRC Mualem shape has sand withheld-K RMS 0.1165 decades versus 1.0095 VG shape in the declared wet-calibration test. Radial endpoint-enabled drying changes only from 0.00732 to 0.00714 with that dry-K alternative.','Constitutive shape matters and remains uncertain below measurements; tested K change alone does not solve drying.'),
('H05','Balanced-background forcing','Contaminated old balanced run is invalidated. Isolated coupled balanced control is saved through 576 h, not a complete 648 h result.','Paused; finish clean control before drawing a conclusion.'),
('H06','Near-cable resolution','Radial dr/dt refinement changes endpoint-enabled point drying 0.007316 to 0.007377. Full 2D 2 mm case is saved through 216 h.','Radial limiting study is stable; full 2D fine-grid conclusion remains pending.'),
('H07','Gravity and initial disequilibrium','No-vapour and beta=0 2D controls retain appreciable probe drying; spatial phase budgets separate this from vapour transport.','Gravity-off and full controlled comparisons remain unfinished.'),
('H08','Atmosphere, film flow, hysteresis, sensor support','Primary literature reviewed; required local soil temperatures, clay fraction, dry film conductivity and atmospheric observations are incomplete.','No invented observations or arbitrary fitted parameters introduced.'),
('N01','Material isolation','Sequential controls inherited cached mutable materials. CoupledModel now owns copies; affected controls are preserved and explicitly invalidated.','Regression added; do not reuse invalidated controls.'),
('N02','Near-equilibrium convergence','Relative residual alone failed when physical fluxes approached roundoff. Added tighter physical-volume stopping alongside unchanged final conservation checks.','Numerically verified; no acceptance by mass clipping.'),
('N03','Dry endpoint / redundant inversion','Optional source-labelled dry tail and finite dry-matrix limit are off by default. Known-head reuse is 5x faster for field evaluation and differs by at most 6.4e-16 in the benchmark.','Full-range inverse checks passed. Numerical consistency is not experimental validation.'),
]
pd.DataFrame(hypotheses,columns=['id','hypothesis','evidence_so_far','disposition']).to_csv(RESULT/'hypothesis_register.csv',index=False)
shutil.copyfile(RESULT/'hypothesis_register.csv',BASE/'outputs/Darmstadt_Hypothesis_Register.csv')
report='''# Paused Darmstadt investigation checkpoint

The user requested preservation and pause before further investigation. The earlier conservative solver checkpoint (`2e7dea7`, followed by byte-preservation checkpoint `37568a8`) is already pushed to `codex/physics-audit-corrections`. Main remains at `b6e31bc7`. This new checkpoint preserves subsequent source changes, tests, primary-source checks, thermal/hydraulic experiments, calibration/evaluation, failures, invalidated controls and accepted partial states. It is a work-in-progress research checkpoint, not a completed final reintegration or experimental validation.

Read [the hypothesis register](Darmstadt_Hypothesis_Register.csv) for bounded conclusions. The two problems were investigated separately. The actual 2D measured-sheath experiment, with an explicitly assumed dry endpoint, completes 648 h with a sand drying drop of 0.01547 versus 0.10899 measured; the matched electrical-heating run gives 0.01015. Heating error alone therefore does not account for the drying discrepancy in the tested setup. The 2 mm case remains partial.

For thermal diagnosis, duct placement flips the conditional SF V bias from approximately -21.08 to +11.88 C. MF III contact, local dry-zone and initial-field scenarios improve some errors but leave substantial silt/loam mismatch. A resistance frozen from MF IV CL silt fails to transfer reliably to separate EVU/PV records. Those outcomes are preserved rather than selecting a scenario by its best MAE.

The original 26-finding audit, 129-test correction campaign and 89-setting reconstruction remain frozen separately. A later full suite passed 140 tests before the final material-isolation, literature-shaped experimental enhancement and known-head performance changes; a fresh full-suite result is recorded with this checkpoint once completed. All new experimental features remain explicit assumptions/options; the default contact remains zero and no whole-system validation, engineering current gain or physical-runaway claim is made.

Three active experiments were interrupted at the user's request: 2 mm coupled sand at a saved state of 216 h, isolated balanced control at 576 h, and locked-temperature water baseline with a saved scalar trajectory through 432 h. The first two have full T/theta/u states. The locked-temperature runner did not save its water field and must be restarted from zero using its preserved complete thermal field. Cases after these interrupted cases were not executed.

The cached-material contamination is explicitly listed in `INVALIDATED_SUBSET.json`; those old results must not be included as valid controls. No final integrated reconstruction has been run. Resume instructions are in the repository checkpoint README and `soilsens/docs/DARMSTADT_RESUME.md`.
'''
(BASE/'outputs/Darmstadt_Paused_Checkpoint.md').write_text(report,encoding='utf8')

resume='''# Resume Darmstadt mechanisms after the user-requested pause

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
'''
(ROOT/'soilsens/docs/DARMSTADT_RESUME.md').write_text(resume,encoding='utf8')

for filename in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=ROOT/'soilsens'/filename;s=p.read_text(encoding='utf8');first=s.find('\n')+1
 header='''
## Paused investigation checkpoint — 17 December 2026

The user requested a full commit/push and pause because limits are exhausted. Current research is saved under [the new checkpoint](../research/20261217_darmstadt_mechanisms_checkpoint/README.md), with [explicit resume instructions](docs/DARMSTADT_RESUME.md), [hypothesis register](results/darmstadt/mechanism_20261217/hypothesis_register.csv), source snapshots, valid/invalid/failed result records and accepted partial states. The first conservative checkpoint (`2e7dea7`, `37568a8`) remains separate. Pushing the Codex branch is now authorised; merging main remains prohibited.

Implemented/numerically investigated since the first checkpoint: optional static contact (default zero), optional dry endpoint and finite dry thermal limit (default off), physical-volume near-equilibrium convergence, model-owned hydraulic material copies, known-head coefficient evaluation, and primary-literature experimental enhancement/temperature-lock diagnostics. A full 140-test suite passed before the last changes; the fresh checkpoint test receipt records the current suite result. Numerical verification does not establish field validity.

Thermal and hydraulic discrepancies remain distinct. MF III prescribed-moisture scenarios, SF V/VI pipe-conditioned internal solves, four MF IV CL beddings, frozen CL-silt effective-resistance calibration and separate EVU/PV evaluation are preserved. The fitted resistance does not transfer reliably. The completed 4 mm measured-sheath sand run with an explicit dry endpoint gives drying drop 0.01547 versus 0.10899 observed, while electrical heating gives 0.01015. Severe probe drying remains unresolved.

The 2 mm state is saved at 216 h, the isolated balanced control at 576 h, and a locked-temperature scalar trajectory at 432 h. These are incomplete. Old cached-material-contaminated controls are explicitly invalidated and excluded. The latter helper's remaining head/balance controls need its provisional background replaced by the actual saved profile before execution. No final reintegrated/full reconstruction has been performed, no experimental validation or engineering gain is claimed, and earlier sections retain historical status only.

'''
 p.write_text(s[:first]+header+s[first:],encoding='utf8')

snapshot=RESULT/'source_snapshots/final_paused_source'
for rel in ['soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py','proposal/code/07_local_ground_model/cross_section_thermal_solver.py','proposal/code/07_local_ground_model/radial_thermal_solver.py','soilsens/experiments/darmstadt/diagnostic_campaign.py','soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py','soilsens/experiments/darmstadt/locked_temperature_hydraulics.py']:
 p=ROOT/rel;q=snapshot/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
dump(DEST/'input_sha256.json',[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for folder in ['01_Soil_and_Climate','02_Electricity_and_Cables','03_Installation_and_Materials'] for p in sorted((ROOT/'SoilSens_Ampacity_Dataset'/folder).glob('*.csv'))])

(DEST/'README.md').write_text('''# User-requested paused Darmstadt research checkpoint

This commit is a complete preservation checkpoint, not a completed final investigation. Read [resume instructions](../../soilsens/docs/DARMSTADT_RESUME.md), [the hypothesis register](../../soilsens/results/darmstadt/mechanism_20261217/hypothesis_register.csv), [pause state](../../soilsens/results/darmstadt/mechanism_20261217/PAUSED_AT_USER_REQUEST.json), and [current findings](outputs/Darmstadt_Paused_Checkpoint.md).

The solver, tests and reusable diagnostic runners are in their normal source paths. All new experimental configurations, trajectories, numerical results, failures, invalidated subsets, material-curve holdouts, source snapshots and accepted partial NPZ states are under `soilsens/results/darmstadt/mechanism_20261217`. Archived workspace scripts and console logs are retained here under work/investigation. The complete prior audit/reconstruction remains frozen in `research/20261217_physics_checkpoint` and is not overwritten.

Original workbook, governing specification hashes, original paper/data DOI attribution, package versions and pinned numerical requirements remain in the first checkpoint. Dataset attribution: Verschaffel-Drefke et al. (2021), DOI 10.48328/tudatalib-665, CC BY-NC 4.0. The reports cite primary literature; full-text literature extracts are not redistributed.

Use only the Codex correction branch. The user authorised pushing it but prohibited a main merge. Incomplete, failed and invalid controls are never silently promoted to completed evidence. A manifest captures this checkpoint and result files; live source hashes additionally allow explicitly recorded LF normalisation, while archived evidence has Git text conversion disabled. Reproduce verification with the test command in DARMSTADT_RESUME.md.
''',encoding='utf8')
print(json.dumps(dict(completed_records=len(rows),evidence_statuses=pd.DataFrame(rows).evidence_status.value_counts().to_dict(),paused=paused),indent=2))
