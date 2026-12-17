"""Matched information/physics contrasts and nonprobabilistic engineering scenarios."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve();b=r/'soilsens/results/darmstadt/continuation_20261217';old=r/'soilsens/results/darmstadt/correction_20261217';out=b/'matched_evaluation';out.mkdir(exist_ok=True)
def load(path):return json.loads(path.read_text(encoding='utf8')) if path.exists() else None
after={
 'fixed_reference':b/'engineering_angular_modes_retry1/fixed_reference_single_direct_corr.json',
 'persistence':b/'resumed_engineering_angular_persistence/persistence_single_direct_corr.json',
 'trained_forecast':b/'resumed_engineering_angular_trained_forecast/trained_forecast_single_direct_corr.json',
 'observed_future':b/'resumed_engineering_angular_observed_future/observed_future_single_direct_corr.json'}
before={mode:old/f'engineering_modes/{mode}_single_direct_base.json' for mode in after}
before['persistence']=b/'engineering_persistence_fixed_retry1/persistence_single_direct_base.json'
rows=[]
reference_new=load(after['observed_future']);reference_old=load(before['observed_future'])
for mode in after:
 x,y=load(before[mode]),load(after[mode])
 if not x or not y or x['status']!='ok' or y['status']!='ok':continue
 if x['environment_sha256']!=y['environment_sha256']:raise ValueError('Matched before/after environmental inputs differ: '+mode)
 rows.append(dict(mode=mode,legacy_I_A=x['I_star_A'],angular_integral_I_A=y['I_star_A'],change_A=y['I_star_A']-x['I_star_A'],
     legacy_delta_to_retrospective_A=x['I_star_A']-reference_old['I_star_A'],corrected_delta_to_retrospective_A=y['I_star_A']-reference_new['I_star_A'],
     peak_C=y['peak_C'],margin_C=y['min_margin_C'],plus_1_exceeds=y['search']['verification']['plus_1_exceeds'],
     coarse_refined_current_difference_A=y['search']['current_timestep_difference'],
     before_source=str(before[mode].relative_to(r)),after_source=str(after[mode].relative_to(r)),
     scope='72-hour model-constrained current; observed_future is a retrospective model reference, not measured ampacity. Matching observed histories/future fields before/after; each physical model evolves its own prior state.'))
df=pd.DataFrame(rows);df.to_csv(out/'engineering_matched_before_after.csv',index=False)
if len(df):
 fig,axs=plt.subplots(1,2,figsize=(12,4));x=np.arange(len(df));w=.38
 axs[0].bar(x-w/2,df.legacy_I_A,w,label='Legacy physics');axs[0].bar(x+w/2,df.angular_integral_I_A,w,label='Angular + integral')
 axs[0].set_xticks(x,['Fixed','Persistence','GRU','Retrospective']);axs[0].set_ylabel('Permissible model current (A)');axs[0].set_ylim(0,950);axs[0].legend(fontsize=8)
 for i,row in enumerate(df.itertuples()):axs[0].text(i,row.legacy_I_A+10,f'{row.angular_integral_I_A:.1f}',ha='center',fontsize=8)
 axs[1].bar(x,df.corrected_delta_to_retrospective_A);axs[1].set_xticks(x,['Fixed','Persistence','GRU','Retrospective']);axs[1].set_ylabel('Current difference from retrospective model (A)');axs[1].axhline(0,color='k',lw=.6)
 fig.suptitle('Same issue, electrical installation and full72h constraint; no measured ampacity target');fig.tight_layout();fig.savefig(out/'Engineering_Matched_Information_Physics.png',dpi=150);plt.close(fig)
# Each trajectory is kept as a complete joint development residual; three draws
# are a sensitivity sample, not a calibrated confidence interval.
scenario_paths=[b/'extensions_residual1001/result.json',b/'extensions_residual1002/result.json',b/'resumed_extensions_residual1003/result.json']
scenario_paths += [b/('resumed_extensions_'+name)/'result.json' for name in ['warm48','warm144','pm','trefoil','balanced','kminus15','kplus15']]
scenarios=[]
for path in scenario_paths:
 d=load(path)
 if not d:continue
 scenarios.append(dict(case=path.parent.name,status=d['status'],I_star_A=d.get('I_star_A'),peak_C=d.get('peak_C'),error=d.get('error') or d.get('search',{}).get('error'),
     plus_1_exceeds=d.get('search',{}).get('verification',{}).get('plus_1_exceeds'),source=str(path.relative_to(r))))
pd.DataFrame(scenarios).to_csv(out/'engineering_uncertainty_scenarios.csv',index=False)
fixed=[]
fig,axs=plt.subplots(2,1,figsize=(10,7),sharex=True)
for mode in ['persistence','trained_forecast']:
 for variant in ['legacy','angular_integral']:
  path=b/('fixed_load_'+mode)/(variant+'.json');d=load(path)
  if not d or d['status']!='ok':continue
  fixed.append(dict(mode=mode,variant=variant,current_A=750.,peak_C=d['peak_C_at_proposed'],source=str(path.relative_to(r))))
  trajectory=path.parent/'runs'/d['run_id']/'trajectory_at_limit.csv';t=pd.read_csv(trajectory)
  axs[0].plot(t.t_h,t.T_conductor_max_C,label=mode+' / '+variant)
  axs[1].plot(t.t_h,t.theta_near_cable_mean,label=mode+' / '+variant)
pd.DataFrame(fixed).to_csv(out/'engineering_common_750A.csv',index=False)
axs[0].set_ylabel('Conductor maximum (C)');axs[1].set_ylabel('Local near-cable moisture fraction');axs[1].set_xlabel('Assessment time (h)');axs[0].legend(fontsize=8);fig.suptitle('Same 750A future load; 250A observed-history loading scenario')
for ax in axs:ax.grid(alpha=.2)
fig.tight_layout();fig.savefig(out/'Engineering_Common_Current_Trajectories.png',dpi=150);plt.close(fig)
print(df[['mode','legacy_I_A','angular_integral_I_A','corrected_delta_to_retrospective_A']].to_string(index=False))
