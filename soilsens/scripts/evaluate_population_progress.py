"""Matched full-horizon subsets only; no incomplete prefixes enter scoring."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';P=B/'engineering_population';O=B/'consolidated'


def trajectory(path,data):
 if data.get('clean_corruption_redo'):path=R/data['clean_corruption_redo']['source']
 folder=path.parent/'details'/data['run_id'];df=pd.read_csv(folder/'trajectory_at_limit.csv')
 if df.t_h.min()!=0. or abs(df.t_h.max()-72.)>1e-9 or np.any(np.diff(df.t_h)<=0):raise ValueError('Not a complete trajectory: '+str(folder))
 return df


def main():
 records={};allrows=[]
 for p in (P/'runs').glob('*/COMPLETED.json'):
  d=json.loads(p.read_text());s=d['spec'];allrows.append(dict(case_id=s['case_id'],mode=s['label'],kind=s['kind'],status=d['status'],I_star_A=d.get('I_star_A'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C'))))
  if d['status']=='ok' and s['kind']=='fixed':records.setdefault(s['case_id'],{})[s['label']]=(p,d)
 rows=[];fullcases=[]
 for case,modes in records.items():
  if len(modes)!=9:continue
  fullcases.append(case);rp,rd=modes['observed_future'];ref=trajectory(rp,rd);histories=set()
  for mode,(p,d) in modes.items():
   t=trajectory(p,d);times=np.union1d(t.t_h,ref.t_h);observed=np.interp(times,ref.t_h,ref.T_conductor_max_C);pred=np.interp(times,t.t_h,t.T_conductor_max_C)
   # Ignore names: verify actual issue-state observables and history hashes.
   histories.add(d['forecast_provenance']['history_sha256'])
   initial=np.array([t[c].iloc[0] for c in ['T_conductor_max_C','theta_backfill_mean','theta_native_mean']]);refinitial=np.array([ref[c].iloc[0] for c in ['T_conductor_max_C','theta_backfill_mean','theta_native_mean']])
   if not np.allclose(initial,refinitial,rtol=0,atol=1e-10):raise ValueError('Unmatched physical initial observables')
   e=pred-observed;rows.append(dict(case_id=case,stratum=d['spec']['stratum'],mode=mode,n=len(times),
    trajectory_MAE_C=float(np.trapezoid(abs(e),times)/72.),trajectory_RMSE_C=float(np.sqrt(np.trapezoid(e*e,times)/72.)),bias_C=float(np.trapezoid(e,times)/72.),
    peak_error_C=float(pred.max()-observed.max()),peak_C=float(pred.max()),model_reference_peak_C=float(observed.max()),minimum_margin_C=90-float(pred.max()),
    exceeds90C=bool(pred.max()>90),model_reference_exceeds90C=bool(observed.max()>90),
    max_mass_relative=float(t.mass_residual.max()),max_energy_defect_J_m=float(t.energy_residual_J_per_m.abs().max()),
    source=str(p.relative_to(R)),scope='750A modeled conductor response versus subsequently observed environment under identical physical installation; not cable measurement error'))
  if len(histories)!=1:raise ValueError('Unmatched observed histories')
 df=pd.DataFrame(rows);df.to_csv(O/'Fixed_Current_Matched_Complete_Cases.csv',index=False);pd.DataFrame(allrows).to_csv(O/'Engineering_Completed_Register.csv',index=False)
 fixed=[s for s in json.loads((P/'specs.json').read_text()) if s['kind']=='fixed']
 fixed_finished=sum((P/'runs'/s['job_id']/'COMPLETED.json').exists() for s in fixed)
 all_fixed_processed=fixed_finished==len(fixed)
 if not df.empty:
  summary=df.groupby('mode').agg(cases=('case_id','nunique'),trajectory_MAE_C=('trajectory_MAE_C','mean'),trajectory_RMSE_C=('trajectory_RMSE_C','mean'),peak_MAE_C=('peak_error_C',lambda x:float(abs(x).mean())),peak_bias_C=('peak_error_C','mean'),exceeding_cases=('exceeds90C','sum'))
  summary.to_csv(O/'Fixed_Current_Matched_Summary.csv')
  fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained');shown=summary.drop('observed_future',errors='ignore')
  axes[0].barh(shown.index,shown.trajectory_MAE_C);axes[0].set_xlabel('Mean trajectory MAE vs model reference (°C)')
  for mode,q in df[df['mode']!='observed_future'].groupby('mode'):axes[1].scatter(q.model_reference_peak_C,q.peak_error_C,label=mode,s=22)
  axes[1].axhline(0,color='k',lw=.8);axes[1].set_xlabel('Observed-environment model peak at750A (°C)');axes[1].set_ylabel('Predicted minus model-reference peak (°C)');axes[1].legend(fontsize=7)
  fig.suptitle(f'Matched750A full72h comparison: {len(fullcases)} supported cases; '+('all126assessments processed' if all_fixed_processed else 'population still running'))
  fig.savefig(O/'Fixed_Current_Matched_Progress.png',dpi=150,bbox_inches='tight');fig.savefig(O/'Fixed_Current_Matched_Progress.pdf',bbox_inches='tight');plt.close(fig)
  print(summary.to_string())
 (O/'PROGRESS_SCOPE.json').write_text(json.dumps(dict(complete_nine_mode_case_ids=fullcases,all_fixed_assessments_processed=all_fixed_processed,fixed_completed=fixed_finished,fixed_requested=len(fixed),ampacity_population_still_in_progress=sum(r['kind']=='rating' for r in allrows)<45,complete_assessments=len(allrows),requested=171,
  attrition_scope='Original20cases ->14input-admissible cases ->12complete nine-mode physical comparisons. Port Aransas and Montrose are refused for wet thermal-curve support; observations and porosity are not clipped. Stored legacy exception name dry_range_unsupported is retained but does not describe the direction of this wet-range failure.'),indent=2))
 print('FULL_NINE_MODE_CASES',len(fullcases))


if __name__=='__main__':main()
