"""Freeze task-owned workers briefly, validate derived evidence, commit and resume."""
from pathlib import Path
import os,psutil,subprocess,json,shutil,datetime,hashlib,sys
import numpy as np,pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent


def git(*args):
 p=subprocess.run(['git',*args],cwd=R,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p.stdout


def main():
 frozen=[];seen=set();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 try:
  verification=json.loads((B/'CURRENT_VERIFICATION.json').read_text())
  assert all(hashlib.sha256((R/path).read_bytes()).hexdigest()==value for path,value in verification['verified_sources'].items()),'Production sources changed after recorded verification'
  roots=['sustain_framework.py','boost_ampacity_queue.py','finish_ampacity_queue.py','finalize_population.py','local_surface_diagnostic.py','additional_engineering_suite.py','incremental_rating_replays.py','early_rating_replays.py','monitor_completed_results.py','watch_followup_results.py','engineering_transport_ablations.py','fixed_waveform_engineering.py','waveform_current_search.py','engineering_resolution.py','continue_engineering_resolution.py','engineering_resolution_rating.py','rainfall_engineering.py','waveform_fine_postverification.py']
  for p in psutil.process_iter(['cmdline']):
   try:
    if any(Path(a).name in roots for a in (p.info['cmdline'] or [])):
     for q in p.children(recursive=True)+[p]:
      if q.pid not in seen:q.suspend();frozen.append(q);seen.add(q.pid)
   except (psutil.NoSuchProcess,psutil.AccessDenied):pass
  for script in ['evaluate_population_progress.py','consolidate_engineering_extended.py','consolidate_surface_variants.py','consolidate_execution_followup.py','consolidate_rainfall_engineering.py','consolidate_sf_evidence.py','v4_current_matrix.py','audit_fixed_waveform_history.py','summarize_framework_stage.py']:
   subprocess.run([sys.executable,'soilsens/scripts/'+script],cwd=R,check=True,stdout=subprocess.DEVNULL)
  scope=json.loads((B/'consolidated/Engineering_Extended_Scope.json').read_text());n=scope['completed'];ok=scope['successful']
  physical=[]
  for name in ['local_surface_10mm_full','local_surface_20mm_full','local_surface_20mm_quarter']:
   folder=B/name;state=folder/'cass_cond_gain7_integral_rain_accepted_state.npz'
   if not state.exists():continue
   with np.load(state,allow_pickle=False) as z:hour=float(z['t_h'])
   record=dict(name=name,hour=hour,state_sha256=hashlib.sha256(state.read_bytes()).hexdigest())
   receipt=folder/'cass_cond_gain7_integral_rain.json'
   if receipt.exists():record['result']=json.loads(receipt.read_text())['status']
   physical.append(record)
  (B/'FOLLOWUP_EXECUTION_CHECKPOINT.json').write_text(json.dumps(dict(time_utc=stamp,ratings_completed=n,ratings_successful=ok,workers=[dict(pid=p.pid,command=p.cmdline()) for p in frozen],physical=physical),indent=2))
  status=f'''# Current status against the comprehensive Priority0–5 prompt

Checkpoint UTC: {stamp}. This supersedes active counts in earlier checkpoints; historical evidence remains preserved. The research stage is not complete.

## Priority0 — physical solver

The angular cable/integral hydraulic sand reference remains restricted to declared sand bedding/native proxies. MFIII sand improvement and full840h fine cable mesh/angular controls are preserved, including the1mm64sector5.78C sheath-MAE/76.5% drying result under original initialization. All12MFIV material/loading transfers are preserved; several variable-load non-loam configurations are below4C, while constant-load silt and loam discrepancies remain. No other material is silently assigned sand-specific coefficients.

The 10 mm rainfall failure was traced to a row-mean evaporation limiter imposing demand on locally dry cells. Smaller timesteps alone did not resolve it. An isolated pointwise version of the existing local moisture-limitation law passes conservation/restart checks and has completed both 20 mm and 10 mm runs over all 840 hours. The 20 mm run gives primary sheath MAE 7.306 C and 80.02% drying recovery, versus 7.339 C / 79.57% with row-mean limitation. Its rewetting moisture MAE is slightly worse: 0.02426 versus 0.02395; this is retained.

The completed 10 mm run gives full 24–840 h sheath MAE 7.189 C, primary MAE 7.029 C, and 75.85% drying recovery. Over all 840 h, 20→10 mm changes sheath temperature by at most 0.657 C and probe moisture by 0.01589 m3/m3. Thus moisture-front sensitivity remains substantial. The matched 20 mm / 15-minute timestep control continues; accepted states are recorded in FOLLOWUP_EXECUTION_CHECKPOINT.json. No partial trajectory is scored as a complete experiment.

Left: complete surface convergence assessment; resolve remaining thermal/material and initialization uncertainties, especially silt and loam. Pointwise surface correction is an isolated experimental variant and has not been silently inserted into active engineering journals.

## Priority1 — environmental forecasting

Three purged seeds for each primary GRUV1–V4, blocked temporal evaluation, six-station geographic transfer, baseline/LightGBM comparisons, masks/depth/horizon/event evaluation, and the updated original716event comparison are complete. A separate12fit original-mask/age study is complete but was not promoted because its development scores worsened. Full provenance and historical models are retained. Joint learned moisture still does not reliably outperform persistence; the development-fitted moisture blend remains explicit.

The latest selected-model residual support is implemented with station/time alignment and delivered-moisture checks. All12full72h joint residual-path engineering propagations succeed; peak range79.947–80.829C at750A. This empirical spread excludes physical/model/initial-state uncertainty and is not an ampacity confidence interval.

Left: static soil/site feature support, final full-development refit policy and capped-run convergence, broader learning alternatives and the full direct LightGBM representation. Retrospective evaluation remains familiar data, not prospective confirmation.

## Priority2 — Pierre and execution failures

The corruption redo is complete: the entire affected Kingston case was reconstructed from fresh initialization, exact peak difference0.0C. Post-redo JSON/NPZ/CSV/code integrity and22model hashes pass. Restarts are durable and strictly input/material/source bound. Water admissibility and nested-work bounds remain enforced.

Pierre's station evidence is clay-rich and cannot justify assigning measured sand properties. Missing site porosity/thermal evidence is unresolved, not solved by clipping. Two wet-population cases exceed measured sand thermal-curve support and retain explicit refusals. Numerical failure does not become a permissible current.

## Priority3 — forecast-to-ampacity (main active compute priority)

All126fixed750A assessments are processed:108successes and18wet-property-support refusals. There are12complete supported nine-mode cases, with identical histories and72h windows. JointGRU trajectory MAE against the subsequently observed-environment model is0.04738C versus0.30095C persistence; peak MAE0.20032 versus0.72805C. These are model-information comparisons, not measured cable errors.

The45whole-horizon current searches have **{n} complete records, {ok} successful** at this snapshot. Five bounded workers now use the same frozen requests; OS locks and receipt checks prevent duplicate journal writers. Successful searches require refined thermal brackets and limit/+1A checks; no incomplete prefix is scored. {scope['completed_replays']} forecast-derived ratings already have complete observed-environment replays, and a released worker continues those in parallel. The first complete dry case has fixed-reference/persistence replays0.265/0.144C above90C, while jointGRU is0.329C below; small current differences must be read against0.5A search resolution.

Left: complete all45requests, retain refused cases, finish matched complete-climate current/peak/exceedance comparisons and replays. There is no population-wide or measured safety/ampacity claim yet.

## Priority4 — V4 engineering and scientific suite

Eleven additional full 72 h installation/size/depth/domain scenarios and the two-circuit rating are complete. A controlled-spacing comparison holds trench/domain fixed: 0.3→0.6 m reduces peak by 4.149 C at 450 A per conductor. The two-circuit permissible current is 523.548 A per conductor, with peak 89.9808 C, refined bracket [523.548,523.804] A, and +1 A peak 90.4903 C. Earlier initial-history, climate, analytical/conservation and material scenarios remain preserved.

New matched transport ablations with the latest selected forecast are complete: frozen moisture76.599C, liquid-only78.986C, full coupled80.530C at750A. All use unchanged material parameters, conductive-reference convention,96h250A prehistory and72h future; prehistory itself follows each ablation, so initial states can differ. These are mechanism sensitivity experiments, not independent field validation.

The public fixed-current service now actually applies shape_fn, preserves event times, rejects ambiguous constant-plus-waveform loading, and binds waveform specifications into restart identity. Four new tests cover physical temperature response, event timing, exact completed restart, changed-waveform refusal, and unchanged constant-load results. The full suite now passes 220 tests. The ongoing constant-load population retains the exact previous service bytes and checksummed dependencies through framework_service.py; no accepted journal identity is rewritten or weakened. A complete 72 h constant-waveform run matches the old constant result exactly: 80.5301 C.

Three complete engineering scenarios have the same 750 A RMS / integral I²dt: constant current peaks at 80.530 C; daily 12 h at 650 A / 12 h at 838.153 A peaks at 101.549 C; daily 18 h at 700 A / 6 h at 883.176 A peaks at 110.199 C. They have identical forecast, materials and 96 h prehistory. Equal I²dt does not imply equal Joule heat with temperature-dependent resistance. The cyclic permissible-multiplier search is active, separately from the primary 45 constant-current searches. Representative engineering angular/mesh controls are also active. Failed/partial cases are not scored.

Left: finish the active searches and outstanding V4 population/matrices, broader materials/transport/climate/prehistory combinations and physical uncertainty. Full SF thermal reconstructions are preserved separately from measured-pipe conditional diagnostics: at 8 sectors SF V/VI conductor MAE is 8.49/6.65 C, while pipe MAE is 3.91/2.32 C. These do not establish universal errors below 4 C, nor are their cross-run moisture assumptions validated.

## Priority5 — reproducibility and synthesis

New matched ampacity registers/plots retain all 45 requests including pending/refused cases and score only complete nine-mode groups. Installation, controlled-spacing, residual-path, physical field, forecasting, original 716-event, numerical convergence, MFIV material, SF conductor/pipe and waveform plots/tables are consolidated. The current V4 register checks evidence paths for 34 requirement groups and distinguishes executed, partial and unresolved scope. The full suite passes 220 tests (full_verification_waveform.txt). Runtime extensions and the frozen service have exact source snapshots and manifests. Main is unchanged; checkpoints target only codex/physics-audit-corrections.

Left: final completed-population figures and model-reference conclusions, full requirement-by-requirement V4 reconciliation and manuscript synthesis. This is an active checkpoint, not a declaration of completion.

Resume: read FOLLOWUP_EXECUTION_CHECKPOINT.json and AMPACITY_PROGRESS.json. Retain COMPLETED.json receipts. Engineering workers restore strictly bound journals and skip completed jobs; no completed training or full experiment needs repetition. For interrupted surface experiments use local_surface_diagnostic.py --resume-state <acceptedNPZ> --state-sha <SHA> --resume-records <progressCSV> --resume-issue <issueNPZ>, with the original h-max-y, dt and840h end in a new output directory. Preserve old partial folders and their source snapshots.
'''
  status=status.replace('220 tests',str(verification['tests_passed'])+' tests')
  status=status.replace('Five bounded workers now use','Bounded workers now use')
  status=status.replace('with5bounded workers','with bounded workers')
  status=status.replace('34 requirement groups',str(len(pd.read_csv(B/'consolidated/V4_Current_Requirement_Register.csv')))+' requirement groups')
  quarter=B/'local_surface_20mm_quarter/cass_cond_gain7_integral_rain.json'
  if quarter.exists() and json.loads(quarter.read_text())['status']=='ok':
   status=status.replace('The matched 20 mm / 15-minute timestep control continues; accepted states are recorded in FOLLOWUP_EXECUTION_CHECKPOINT.json.','The matched 20 mm / 15-minute control has also completed all840h: full sheath MAE7.389C and drying80.046%. Versus30minutes, global sheath/conductor peak differences are0.017/0.054C; mean absolute trajectory changes0.030/0.081C. Brief conductor differences reach1.518C at shared endpoints (3.477C with coarse-output interpolation). Exact raw-current RMS bins differ by timestep; see Surface_Timestep_Endpoint_Check.csv and Surface_Timestep_Load_Events.csv. Uniform transient convergence is not claimed. Accepted states are recorded in FOLLOWUP_EXECUTION_CHECKPOINT.json.')
  status=status.replace('full_verification_waveform.txt',Path(verification['log']).name)
  status=status.replace('final full-development refit policy and capped-run convergence','capped-run convergence (the retained-checkpoint policy is now explicit in FORECAST_SELECTION_POLICY.md)')
  cyclic=B/'waveform_current_search/COMPLETED.json'
  if cyclic.exists():
   d=json.loads(cyclic.read_text())
   if d['status']=='ok':status=status.replace('The cyclic permissible-multiplier search is active, separately from the primary 45 constant-current searches.',f"The cyclic permissible multiplier at the verified15minute timestep is {d['multiplier']:.6f}, RMS {d['permissible_RMS_A']:.3f} A and peak current {d['permissible_peak_current_A']:.3f} A, with conductor peak {d['peak_C']:.4f} C. This is separate from the primary45constant-current searches;7.5minute postverification is retained separately.")
  initfix=B/'INITIALIZATION_CORRECTION_COMPLETED.json'
  if initfix.exists():status+='\n\nThe public service now initializes native moisture at the declared warm-up start. The controlled extra-buffer discrepancy was0.643429C and is now below1e-10C; source-bound in-flight runs were not migrated. See INITIALIZATION_CORRECTION_COMPLETED.json and CURRENT_VERIFICATION.json.\n'
  post=B/'waveform_fine_postverification/COMPLETED.json'
  if post.exists():status+='\n\nFiner waveform check: '+json.dumps(json.loads(post.read_text()))+'\n'
  (B/'PRIORITY_STATUS_CURRENT.md').write_text(status,encoding='utf8')
  for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
   p=R/'soilsens'/name;old=p.read_text(encoding='utf8')
   prefix='# Verified waveform correction and engineering follow-up\n\nThe full suite passes 220 tests. See [Priority0–5 current status](results/framework_20261217/PRIORITY_STATUS_CURRENT.md), [current V4 evidence register](results/framework_20261217/consolidated/V4_Current_Requirement_Register.md) and FOLLOWUP_EXECUTION_CHECKPOINT.json. Fixed-waveform execution is corrected; the live constant-load population retains exact source-bound service bytes. The 45 ampacity assessments continue with five bounded workers. Historical entries below remain preserved.\n\n---\n\n'
   prefix=prefix.replace('220 tests',str(verification['tests_passed'])+' tests')
   while old.startswith(prefix):old=old[len(prefix):]
   p.write_text(prefix+old,encoding='utf8')
  for p in W.glob('*.py'):shutil.copy2(p,B/'control_sources'/p.name)
  outputs=W.parents[1]/'outputs/framework_checkpoint';outputs.mkdir(exist_ok=True,parents=True)
  for p in (B/'consolidated').iterdir():
   if p.is_file():shutil.copy2(p,outputs/p.name)
  shutil.copy2(B/'PRIORITY_STATUS_CURRENT.md',outputs/'PRIORITY_STATUS_CURRENT.md')
  assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
  git('add','--all','--','.',':(exclude)**/*.tmp');git('diff','--cached','--check')
  git('-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Checkpoint verified physical service and ampacity experiment milestones')
  print('COMMITTED',git('rev-parse','HEAD').strip(),flush=True)
 finally:
  for p in frozen:
   try:p.resume()
   except psutil.NoSuchProcess:pass
  print('WORKERS_RESUMED',flush=True)
 git('-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections')
 print('PUSHED',flush=True)


if __name__=='__main__':
 sys.path.insert(0,str(R))
 from soilsens.experiments.coupled.replay_lock import replay_lock
 with replay_lock(B/'checkpoint_operation_lock'):main()
