"""Rebuild concise evidence tables/figures from completed records only."""
from pathlib import Path
import json,sys,shutil
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')]
B=R/'soilsens/results/framework_20261217';O=B/'consolidated';O.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140})


def save(fig,name):
 fig.tight_layout();fig.savefig(O/(name+'.png'),bbox_inches='tight');fig.savefig(O/(name+'.pdf'),bbox_inches='tight');plt.close(fig)


def forecast_evidence():
 from soilsens.scripts.evaluate_framework import targets
 ev=B/'forecast_evaluation';selected=json.loads((ev/'COMPLETED.json').read_text())['selected_variant']
 data=pd.read_csv(ev/'by_depth_lead.csv');models=['persistence','LGBMp_V3','GRUp_V3',selected]
 fig,axes=plt.subplots(2,5,figsize=(15,6),sharex=True)
 for d,depth in enumerate([5,10,20,50,100]):
  for v,kind in enumerate(['T','M']):
   for model in models+([selected+'+VM'] if kind=='M' else []):
    q=data[(data.split=='eval_all')&(data.depth_cm==depth)&(data.variable==kind)&(data.window=='hour')&(data.model==model)]
    axes[v,d].plot(q.lead_end,q.MAE,label=model,lw=1.4)
   axes[v,d].set_title(str(depth)+' cm');axes[v,d].grid(alpha=.2)
   if v==1:axes[v,d].set_xlabel('Lead (h)')
 axes[0,0].set_ylabel('Temperature MAE (°C)');axes[1,0].set_ylabel('Moisture MAE (m³/m³)');axes[1,4].legend(fontsize=7)
 fig.suptitle('Matched five-depth retrospective forecasting, 2018–2021',y=1.02);save(fig,'Forecast_Depth_Lead')
 rows=[]
 for split in ['eval_all','eval_spell']:
  target=targets(split)
  for variant in ['V1','V2','V3','V4']:
   for seed in [20260001,20260002,20260003]:
    z=np.load(B/f'training/{variant}_s{seed}/pred_{split}.npz')
    for variable,p,y,mask in [('T',z['dT'],target['yT'],target['mT']),('M',np.maximum(z['M'],0),target['yM'],target['mM']&np.isfinite(target['SM0_persist'][:,None,:]))]:
     for depth in range(5):
      e=(p-y)[:,:,depth][mask[:,:,depth]];rows.append(dict(split=split,variant=variant,seed=seed,variable=variable,depth_cm=[5,10,20,50,100][depth],MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean())))
 pd.DataFrame(rows).to_csv(O/'Three_Seed_Metrics.csv',index=False)
 pd.DataFrame(rows).groupby(['split','variant','variable','depth_cm']).MAE.agg(['mean','std','min','max']).to_csv(O/'Three_Seed_Spread.csv')
 overall=pd.read_csv(ev/'overall.csv');overall.to_csv(O/'Forecast_Overall.csv',index=False)
 geo=pd.read_csv(B/'blocked_generalization/metrics.csv')
 geo.groupby(['fold','split','model','variable']).apply(lambda q:np.average(q.MAE,weights=q.n),include_groups=False).rename('depth_count_weighted_MAE').to_csv(O/'Blocked_Geographic_Summary.csv')


def physical_evidence():
 import reconstruct_darmstadt as D
 T,L,W,M=D.load();ts,vs=D.ser_of(T,'MF_III_CL_sheath_sand','temperature_C')
 w=M[(M.sensor_id=='MF_III_CL_VWC_sand')&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=w.elapsed_time_h.to_numpy();vm=w.volumetric_water_content_pct.to_numpy()/100
 old=R/'soilsens/results/darmstadt/continuation_20261217';catalogue=pd.read_csv(old/'matched_evaluation/mfiii_matched.csv');paths={
  '1mm64sectors, closed water':old/'sand_angular64_h1/cass_cond_gain7_integral.csv',
  '20mm vertical cap, rain/Ra25':B/'physical_surface_v2/rain_ra25_y20mm/cass_cond_gain7_integral_rain.csv'}
 candidate=catalogue[(catalogue.bed=='sand')&(catalogue.window=='primary')&catalogue.case.str.contains('rain',case=False)]
 if len(candidate):paths['Original vertical mesh, rain/Ra25']=R/candidate.iloc[0].source
 fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True);axes[0].plot(ts,vs,'k.',ms=1,label='Measured sheath');axes[1].plot(tm,vm,'k.',ms=1,label='Measured probe')
 rows=[]
 for label,path in paths.items():
  if not path.exists():continue
  d=pd.read_csv(path)
  if d.t_h.max()<839.999:continue
  axes[0].plot(d.t_h,d.T_sheath_C,lw=1.4,label=label);axes[1].plot(d.t_h,d.theta_probe,lw=1.4,label=label)
  for window,lo,hi in [('primary',24,648),('rewetting',648,840),('full',24,840)]:
   row=dict(case=label,window=window,source=str(path.relative_to(R)))
   for name,t,y,column in [('temperature',ts,vs,'T_sheath_C'),('moisture',tm,vm,'theta_probe')]:
    k=(t>=lo)&(t<=hi);e=np.interp(t[k],d.t_h,d[column])-y[k]
    row.update({name+'_MAE':float(abs(e).mean()),name+'_RMSE':float(np.sqrt(np.mean(e**2))),name+'_bias':float(e.mean()),name+'_n':int(k.sum())})
   drop=float(d.theta_probe.iloc[0]-np.interp(648,d.t_h,d.theta_probe));observed=float(vm[0]-np.interp(648,tm,vm));row.update(drying_drop=drop,drying_recovery_pct=100*drop/observed,rewetting=float(np.interp(840,d.t_h,d.theta_probe)-np.interp(648,d.t_h,d.theta_probe)),observed_rewetting=float(np.interp(840,tm,vm)-np.interp(648,tm,vm)))
   rows.append(row)
 axes[0].set_ylabel('Sheath temperature (°C)');axes[1].set_ylabel('Probe VWC (m³/m³)');axes[1].set_xlabel('Time (h)');axes[0].legend(fontsize=8)
 for ax in axes:ax.axvline(648,ls=':',c='gray');ax.grid(alpha=.2);ax.set_xlim(0,840)
 fig.suptitle('MF III sand: original initialization; issue-water-constrained runs excluded');save(fig,'Darmstadt_Surface_Mesh')
 pd.DataFrame(rows).to_csv(O/'Darmstadt_Surface_Matched.csv',index=False)
 shutil.copy2(old/'matched_evaluation/mfiv_matched.csv',O/'MFIV_All_Material_Results.csv')
 shutil.copy2(old/'matched_evaluation/controlled_convergence.csv',O/'Numerical_Convergence.csv')
 q=pd.read_csv(O/'MFIV_All_Material_Results.csv');q=q[q.source.str.contains('mfiv_angular_integral')].drop_duplicates(['bed','loading'])
 fig,axes=plt.subplots(1,3,figsize=(11,4),sharey=True)
 for ax,load in zip(axes,['CL','EVU','PV']):
  z=q[q.loading==load].set_index('bed').reindex(['sand','silt','loam','fbf']);ax.bar(z.index,z.conductor_MAE,color=['#ddaa33','#66aacc','#aa6677','#228833']);ax.set_title(load);ax.set_ylim(0,36)
 axes[0].set_ylabel('Conductor temperature MAE (°C)');fig.suptitle('MF IV transfer: unresolved loam discrepancy retained');save(fig,'MFIV_Material_Transfer')


def engineering_status():
 rows=[]
 for p in (B/'engineering_population/runs').glob('*/COMPLETED.json'):
  d=json.loads(p.read_text());s=d['spec'];rows.append(dict(case_id=s['case_id'],stratum=s['stratum'],mode=s['label'],kind=s['kind'],status=d['status'],I_star_A=d.get('I_star_A'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C')),runtime_s=d.get('runtime_s'),source=str(p.relative_to(R))))
 pd.DataFrame(rows).to_csv(O/'Engineering_Completed_Register.csv',index=False)
 report=['# SoilSens framework continuation','',
 'Verified baseline:204 tests; subsequent registered-inference and fresh-object restart checks6passed. Check full_verification_registered.txt for the latest complete-suite result.',
 '','Twelve purged GRU replications and additional temporal/geographic folds have completed. Models were selected using development evidence. Raw moisture remains worse than persistence; explicit development-calibrated blending gives a modest improvement. No evaluation-set architecture selection or field ampacity validation is claimed.',
 '','The390-file archive audit finds3,419,208rows,685zero moisture values, no negative/above-one moisture values, no negative rain and no invalid hourly values. Zeros are retained in forecast evaluation. Original-mask/age and static-descriptor V4 gaps remain documented in audit/FRAMEWORK_AUDIT.json.',
 '','Physical evidence includes the completed840h convergence controls, all-material MFIV transfer and the20mm surface-grid rain case. Loam and silt discrepancies remain; sand-specific settings are not promoted to universal material properties. Original and issue-water-constrained initialization results remain separate.',
 '','Population evaluation uses the original20stratified cases:14pass common frozen/unfrozen/material input admissibility across9modes. Fixed750A trajectories cover this population; whole-horizon ratings cover a predeclared first-admissible-per-stratum subset. Unfinished prefixes are excluded from complete comparisons.',
 '',f'Completed engineering records at generation: {len(rows)}. Remaining requests continue with accepted-state journals. ACTIVE_EXECUTION.json identifies the current supervisor. Full request list: engineering_population/specs.json.',
 '','Historical expanded/expanded2 results, invalid persistence comparisons, failed two-circuit resume and prior physical formulations remain preserved. The fresh-object journal defect is fixed and regression-tested. Main remains unchanged.',
 '','Reproduce: python soilsens/scripts/framework_audit.py; python soilsens/scripts/evaluate_framework.py; python soilsens/scripts/consolidate_framework.py. Training: python soilsens/scripts/verified_training.py --out soilsens/results/framework_20261217/training (completed models skipped). Blocked folds: python soilsens/scripts/blocked_generalization.py. Resume engineering case: python soilsens/experiments/coupled/framework_engineering.py --job <job_id>.']
 (O/'RESULTS_CURRENT.md').write_text('\n'.join(report),encoding='utf8')


if __name__=='__main__':forecast_evidence();physical_evidence();engineering_status()
