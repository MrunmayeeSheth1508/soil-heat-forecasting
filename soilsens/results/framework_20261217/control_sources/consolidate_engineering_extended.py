"""Complete-case engineering tables and figures; never score pending searches."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R=Path(__file__).resolve().parents[2]
if not (R/'soilsens').exists():
 R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
B=R/'soilsens/results/framework_20261217'; P=B/'engineering_population'; O=B/'consolidated'


def checked_rating(data):
 if data['status']!='ok':return None
 s=data['search'];v=s['verification'];bracket=s['thermal_bracket'];refined=s['refined_thermal_bracket']
 assert all(v[k] is True for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
 assert data['horizon_h']==72 and s['verified_dt_h']==.25 and s['accepted_trajectory_dt_h'] in (.25,1.)
 assert 0<refined[1]-refined[0]<=.500001
 assert 0<bracket[1]-bracket[0]<=.500001 and abs(bracket[0]-data['I_star_A'])<1e-9
 assert max(s['peak_refined_C'],s['peak_coarse_C'])<=data['T_limit_C']
 return dict(I_star_A=data['I_star_A'],lower_A=bracket[0],upper_A=bracket[1],
  verified_peak_C=max(s['peak_refined_C'],s['peak_coarse_C']),refined_dt_h=s['verified_dt_h'],
  history_sha=data['forecast_provenance']['history_sha256'],
  physical_identity=json.dumps([data['physics_source_sha256'],data['case'],data['physics'],data['prior_A'],data['pre_h'],data['T_limit_C']],sort_keys=True))


def main():
 specs=[s for s in json.loads((P/'specs.json').read_text()) if s['kind']=='rating']
 register=[];sources=[]
 for spec in specs:
  path=P/'runs'/spec['job_id']/'COMPLETED.json'
  row={k:spec[k] for k in ['case_id','stratum','label','job_id']};row['status']='pending'
  if path.exists():
   d=json.loads(path.read_text());row.update(status=d['status'],error=d.get('error'))
   checked=checked_rating(d)
   if checked:row.update(checked)
   row['source']=str(path.relative_to(R));sources.append(dict(path=str(path.relative_to(R)),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
  register.append(row)
 reg=pd.DataFrame(register);reg.to_csv(O/'Ampacity_45_Register.csv',index=False)
 paired=[];complete=[]
 for case,group in reg.groupby('case_id'):
  if len(group)!=9 or not group.status.eq('ok').all():continue
  assert group.history_sha.nunique()==1 and group.physical_identity.nunique()==1
  complete.append(case);ref=group[group.label=='observed_future'].iloc[0]
  for _,row in group.iterrows():
   paired.append(dict(case_id=case,stratum=row.stratum,mode=row.label,I_star_A=row.I_star_A,
    model_reference_I_A=ref.I_star_A,current_difference_A=row.I_star_A-ref.I_star_A,
    lower_A=row.lower_A,upper_A=row.upper_A,reference_lower_A=ref.lower_A,reference_upper_A=ref.upper_A,
    brackets_disjoint=bool(row.lower_A>ref.upper_A or row.upper_A<ref.lower_A),
    scope='Same72h/same physical model and history; model-reference current difference, not measured ampacity.'))
 matched=pd.DataFrame(paired);matched.to_csv(O/'Ampacity_Complete_Case_Differences.csv',index=False)
 replays=[]
 for path in (P/'retrospective_rating_replays').glob('*/COMPLETED.json'):
  d=json.loads(path.read_text());request=d['request'];rating_path=P/'runs'/request['job_id']/'COMPLETED.json'
  original=json.loads(rating_path.read_text());checked_rating(original)
  assert abs(original['I_star_A']-request['rating_A'])<1e-9 and d['horizon_h']==72
  peak=d.get('peak_C_at_proposed')
  replays.append(dict(case_id=request['case_id'],mode=request['label'],status=d['status'],rating_A=request['rating_A'],
   reference_peak_C=peak,margin_C=None if peak is None else 90.-peak,
   exceeds90C=None if d['status']!='ok' else peak>90,
   scope='Retrospective observed-environment model replay; same full72h. Not measured temperature or safety certification.'))
 replay=pd.DataFrame(replays);replay.to_csv(O/'Ampacity_Replay_Progress.csv',index=False)
 if not matched.empty:
  fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
  for case,g in matched[matched['mode']!='observed_future'].groupby('case_id'):
   axes[0].plot(g.current_difference_A,g['mode'],'o',label=case)
  axes[0].axvline(0,c='gray');axes[0].set_xlabel('Forecast rating minus model-reference rating (A)')
  axes[0].set_title(f'{len(complete)} complete nine-mode cases; search brackets ≤0.5A')
  if not replay.empty:
   for case,g in replay[replay.status=='ok'].groupby('case_id'):
    axes[1].plot(g.reference_peak_C-90,g['mode'],'o',label=case)
   axes[1].axvline(0,c='gray');axes[1].set_xlabel('Observed-environment replay peak minus90°C (°C)')
  axes[1].set_title('Completed full-horizon replays; population unfinished')
  axes[0].legend(fontsize=6);fig.savefig(O/'Ampacity_Matched_Progress.png',dpi=150);fig.savefig(O/'Ampacity_Matched_Progress.pdf');plt.close(fig)
 # Installation and uncertainty are separate sensitivity experiments, not pooled error bars.
 installation=pd.read_csv(B/'additional_engineering/summary.csv')
 fixed=installation[installation.status.eq('ok')&installation.I_star_A.isna()].copy()
 spacing=pd.read_csv(B/'controlled_spacing/summary.csv')
 uncertainty=pd.read_csv(B/'latest_forecast_uncertainty/summary.csv')
 fig,axes=plt.subplots(1,3,figsize=(15,5),layout='constrained')
 axes[0].barh(fixed['case'],fixed.peak_C);axes[0].set_xlabel('Full72h maximum conductor temperature (°C)');axes[0].set_title('Installation scenarios:450A/conductor')
 axes[1].plot(spacing.gap_m,spacing.peak_C,'o-');axes[1].set_xlabel('Circuit clear gap (m)');axes[1].set_ylabel('Conductor peak (°C)');axes[1].set_title('Fixed trench and domain;450A')
 good=uncertainty[uncertainty.status=='ok'];axes[2].plot(good.seed,good.peak_C,'o');axes[2].set_xlabel('Development residual draw seed');axes[2].set_ylabel('Conductor peak at750A (°C)');axes[2].set_title(f'{len(good)} paired72h residual paths; no CI claim')
 fig.savefig(O/'Engineering_Installation_Uncertainty.png',dpi=150);fig.savefig(O/'Engineering_Installation_Uncertainty.pdf');plt.close(fig)
 scope=dict(requested_ratings=len(specs),completed=int(reg.status.ne('pending').sum()),successful=int(reg.status.eq('ok').sum()),
  matched_complete_nine_mode_cases=complete,completed_replays=len(replays),sources=sources,
  installation_case_count=len(fixed),controlled_spacing_delta_C=float(spacing.peak_C.iloc[1]-spacing.peak_C.iloc[0]),
  residual_draw_count=len(good),residual_peak_range_C=[float(good.peak_C.min()),float(good.peak_C.max())],
  integrity='Only completed successful whole-horizon searches with refined thermal brackets enter paired comparisons. All45requested records, including failures/pending, remain in register.',
  limits='Specified sand installation across climate cases; station soil is not identified. Empirical forecast residual paths exclude initialization/material/model discrepancy. Small current differences must be interpreted against search resolution.')
 (O/'Engineering_Extended_Scope.json').write_text(json.dumps(scope,indent=2))
 print(json.dumps({k:v for k,v in scope.items() if k!='sources'},indent=2))


if __name__=='__main__':main()
