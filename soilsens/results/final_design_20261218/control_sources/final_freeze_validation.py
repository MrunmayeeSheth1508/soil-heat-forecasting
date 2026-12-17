"""Final source/result consistency gate, separate from scientific field-validation claims."""
from pathlib import Path
import sys,json,hashlib,subprocess,datetime
import numpy as np,pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';sys.path[:0]=[str(R),str(Path(__file__).parent)]


def git(*args):return subprocess.check_output(['git',*args],cwd=R,text=True).strip()


def main():
 from final_revalidation import jobs
 verification=json.loads((B/'CURRENT_VERIFICATION.json').read_text());assert verification['tests_passed']==233
 for p,h in verification['verified_sources'].items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h,p
 assert hashlib.sha256((R/verification['log']).read_bytes()).hexdigest()==verification['log_sha256']
 assert git('branch','--show-current')=='codex/physics-audit-corrections'
 assert git('rev-parse','main')=='b6e31bc7dfba6a46e7b47704497cd4ce39f650f2'
 assert json.loads((B/'FINAL_DELIVERY_STATUS.json').read_text())['targeted_stage_complete']
 cases=[]
 for job in jobs():
  path=B/'engineering'/job['id']/'COMPLETED.json';d=json.loads(path.read_text());assert d['status']=='ok',str(path)
  if job.get('search'):
   assert all(d['search']['verification'][k] for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
  cases.append(dict(case=job['id'],status=d['status']))
 eq=pd.read_csv(B/'Final_Matched_Equivalence.csv');pair=eq[eq.comparison=='48h final thermal and water start; unused buffer invariance'];assert len(pair)==4 and pair.max_abs_difference.max()==0.
 for model in ['persistence','GRUr_V4']:
  p=B/'engineering'/('reference_rain_'+model+'_observed_replay')/'COMPLETED.json';assert json.loads(p.read_text())['status']=='ok'
 for name in ['observed_with_rain','GRU_unavailable_future_rain']:
  p=B/'engineering'/('surface_reference_'+name)/'COMPLETED.json';d=json.loads(p.read_text());assert d['status']=='ok' and d['design']['profile_id']=='sand_surface_reference_v2'
 comparison=pd.read_csv(B/'Final_Reference_Rating_Comparison.csv')
 assert set(comparison['mode'])=={'observed_future','persistence','GRUr_V4'} and len(comparison)==3
 assert comparison.replay_end_h.eq(72.).all() and (comparison.refined_upper_A>comparison.refined_lower_A).all()
 assert comparison.loc[comparison['mode']=='observed_future','current_error_A'].iloc[0]==0.
 inputs=[]
 for mode in ['persistence','GRUr_V4','observed_future']:
  d=json.loads((B/'engineering'/('closed_reference_rain_'+mode+'_rating')/'COMPLETED.json').read_text())
  assert d['assessment_source_sha256']=='d1ba43993b46491f12635b008c0bc52badcfa38dfc75dc398bc96cc25d7115c9'
  assert d['pre_h']==96. and d['horizon_h']==72. and d['prior_A']==250.
  assert d['search']['verified_dt_h']==.25
  inputs.append(d['environment_sha256'])
 assert len(set(inputs))==3,'Forecast comparison reused identical environmental inputs'
 environmental=pd.read_csv(B/'Final_Reference_Environmental_Metrics.csv')
 assert len(environmental)==36 and environmental.loc[environmental.depth_cm=='all','n'].eq(360).all()
 assert environmental.loc[environmental['mode']=='observed_future','MAE'].eq(0.).all()
 field=json.loads((B/'FINAL_FIELD_PROVENANCE.json').read_text());assert field['signatures_verified'] and field['t_h']==840.
 assert hashlib.sha256((R/field['state']).read_bytes()).hexdigest()==field['state_sha256']
 runtime=json.loads((B/'NUMERICAL_RUNTIME.json').read_text())
 assert hashlib.sha256((B/runtime['all_package_versions_path']).read_bytes()).hexdigest()==runtime['all_package_versions_sha256']
 physical=json.loads((B/'PHYSICAL_COMPLETED.json').read_text());assert physical['status']=='ok' and physical['completed_end_h']==840.
 detail=json.loads((R/physical['folder']/'cass_cond_gain7_integral_rain.json').read_text())
 assert detail['initial_state_conditioning'] is False and detail['warm_mode']=='thermal' and detail['warm_h']==96.
 assert detail['dt_h']==.25 and detail['h_fine_m']==.002 and detail['h_max_y_m']==.01
 f=pd.read_csv(R/physical['folder']/'cass_cond_gain7_integral_rain.csv');assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==840. and (np.diff(f.t_h)>0).all()
 assert np.isfinite(f[['T_sheath_C','T_conductor_max_C','theta_probe']]).all().all()
 register=pd.read_csv(R/'soilsens/results/framework_20261217/consolidated/Ampacity_45_Register.csv');assert len(register)==45 and register.status.eq('ok').sum()==36
 assert len(list((R/'soilsens/results/framework_20261217/engineering_population/retrospective_rating_replays').glob('*/COMPLETED.json')))==32
 files={}
 selected=list(B.glob('*.csv'))+list(B.glob('*.json'))+list(B.glob('*.png'))+list(B.glob('*.pdf'))+[B/'runtime_packages.txt',B/'FINAL_DESIGN_RESULTS.md',B/'REPRODUCE_FINAL.md',B/'API_UI_HANDOVER.md']+list((B/'engineering').glob('*/COMPLETED.json'))
 for receipt in (B/'engineering').glob('*/COMPLETED.json'):
  d=json.loads(receipt.read_text())
  if d['status']=='ok':
   folder=receipt.parent/'details'/d['run_id']
   trajectory=pd.read_csv(folder/'trajectory_at_limit.csv')
   assert trajectory.t_h.iloc[0]==0. and trajectory.t_h.iloc[-1]==72. and (np.diff(trajectory.t_h)>0).all(),str(receipt)
   assert np.isfinite(trajectory[['T_conductor_max_C','theta_near_cable_mean','theta_backfill_mean','theta_native_mean']]).all().all(),str(receipt)
   selected.extend(folder/name for name in ['config.json','result.json','trajectory_at_limit.csv','warm_up.csv'])
 selected.extend([R/field['state'],R/physical['folder']/'cass_cond_gain7_integral_rain.csv',R/physical['folder']/'cass_cond_gain7_integral_rain.json'])
 selected.extend(p for p in (B/'control_sources').iterdir() if p.is_file())
 for p in selected:
  if p.name in ['FINAL_RESEARCH_FREEZE.json','LIVE_STATUS.json','CAMPAIGN_INTERRUPTED.json','FINALIZER_INTERRUPTED.json']:continue
  files[str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
 (B/'FINAL_RESEARCH_FREEZE.json').write_text(json.dumps(dict(verified_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),branch=git('branch','--show-current'),parent_checkpoint=git('rev-parse','HEAD'),main_unchanged=git('rev-parse','main'),tests_passed=verification['tests_passed'],main_targeted_engineering=cases,corrected_initialization_full72h_exact_invariance=True,physical_reference_complete840h=True,reference_rating_observed_replays=2,retained_primary_screening_requests=45,retained_successful_ratings=36,retained_primary_replays=32,files_sha256=files,scope='Verified final design adoption and declared targeted revalidation. Does not claim complete original V4 scope, universally accurate cohesive/native soil physics, prospective forecasting or experimentally measured ampacity/safety certification.'),indent=2))
 print('FINAL_DESIGN_FREEZE_GATE_PASSED')


if __name__=='__main__':main()
