"""Regenerate complete-record comparisons; never promote a truncated prefix."""
from pathlib import Path
import argparse,json,sys
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve()
b=r/'soilsens/results/darmstadt/continuation_20261217';out=b/'matched_evaluation';out.mkdir(exist_ok=True)
sys.path.insert(0,str(r/'proposal/code/07_local_ground_model'));import reconstruct_darmstadt as D
T,L,W,M=D.load();rows=[];engine=[];register=[]
def score(t,y,df,col,lo,hi):
 s=(t>=lo)&(t<=hi)&np.isfinite(y);v=np.interp(t[s],df.t_h,df[col]);e=v-y[s]
 return dict(n=int(s.sum()),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean()),peak_error=float(v.max()-y[s].max()),peak_time_error_h=float(t[s][np.argmax(v)]-t[s][np.argmax(y[s])]),transient_delta_error=float((v[-1]-v[0])-(y[s][-1]-y[s][0])))
for path in b.glob('*/*.json'):
 try:d=json.loads(path.read_text())
 except Exception:continue
 if not isinstance(d,dict):continue
 if 'status' in d and ('completed_end_h'in d or 'runtime_s'in d):register.append(dict(path=str(path.relative_to(r)),status=d['status'],end_h=d.get('completed_end_h'),requested_h=d.get('requested_end_h'),error=d.get('error')))
 if 'I_star_A'in d or ('search'in d and 'status'in d):
  engine.append(dict(source=str(path.relative_to(r)),case=path.parent.name,tag=d.get('tag'),status=d['status'],mode=d.get('mode'),model=d.get('model'),I_star_A=d.get('I_star_A'),multiplier=d.get('multiplier'),peak_C=d.get('peak_C'),initial_conductor_C=d.get('search',{}).get('T_conductor_at_issue_C'),plus_1_exceeds=d.get('search',{}).get('verification',{}).get('plus_1_exceeds'),coarse_dt_difference_A=d.get('search',{}).get('current_timestep_difference'),error=d.get('error') or d.get('search',{}).get('error')))
 dfpath=path.with_suffix('.csv')
 if not dfpath.exists() or d.get('status')!='ok' or d.get('completed_end_h',-1)<d.get('requested_end_h',1e10)-1e-6:continue
 df=pd.read_csv(dfpath)
 if 'T_sheath_C' in df:
  bed=json.loads((path.parent/'request.json').read_text())['bed'];ts,ys=D.ser_of(T,'MF_III_CL_sheath_'+bed,'temperature_C');mo=M[(M.sensor_id=='MF_III_CL_VWC_'+bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=mo.elapsed_time_h.to_numpy();ym=mo.volumetric_water_content_pct.to_numpy()/100
  if df.t_h.max()<839.99:continue
  for window,lo,hi in [('primary',24,648),('rewetting',648,840),('full',24,840)]:
   row=dict(source=str(dfpath.relative_to(r)),case=path.parent.name,bed=bed,window=window,numerical_budget_scope=d.get('numerical_budget_scope','Complete run'),evaluation_class='Issue-water-assimilated electrical hindcast' if d.get('initial_water_assimilated') else 'Electrical hindcast with declared initial state',initial_conditioned=d.get('initial_state_conditioning',False),warm_mode=d.get('warm_mode'),warm_h=d.get('warm_h'),h_fine_m=d.get('h_fine_m'),dt_h=d.get('dt_h'),angular_sectors=d.get('physical_options',{}).get('cable_angular_sectors'))
   row.update({'temperature_'+k:v for k,v in score(ts,ys,df,'T_sheath_C',lo,hi).items()});row.update({'moisture_'+k:v for k,v in score(tm,ym,df,'theta_probe',lo,hi).items()})
   row.update(drying_recovery_pct=100*(df.theta_probe.iloc[0]-np.interp(648,df.t_h,df.theta_probe))/(ym[0]-np.interp(648,tm,ym)),rewetting_648_840=float(df.theta_probe.iloc[-1]-np.interp(648,df.t_h,df.theta_probe)),observed_rewetting_648_840=float(np.interp(840,tm,ym)-np.interp(648,tm,ym)),max_mass_relative=d.get('max_mass_relative'),max_energy_defect_J_m=d.get('max_step_energy_defect_J_m'))
   rows.append(row)
pd.DataFrame(register).to_csv(out/'case_register.csv',index=False)
pd.DataFrame(engine).drop_duplicates(subset=['source']).to_csv(out/'engineering.csv',index=False)
table=pd.DataFrame(rows)
legacy_path=r/'soilsens/results/darmstadt/correction_20261217/matched_evaluation/matched_metrics.csv'
legacy=pd.read_csv(legacy_path)
chosen=legacy['case'].str.split('/').str[0].isin(['transaction_verified_default4','transaction_verified_cass4','full_angular8','full_angular8_integral','full_angular8_integral_ra25'])
chosen |= legacy['case'].isin(['transfer_silt/base','transfer_silt/base_cond_gain1','transfer_loam/base','transfer_loam/base_cond_gain1'])
historical=legacy[chosen].copy();historical['version']='Preserved cc54921 reference'
historical=historical.rename(columns={'temperature_delta_change_error':'temperature_transient_delta_error','moisture_delta_change_error':'moisture_transient_delta_error'})
table['version']='Current continuation'
table=pd.concat([historical,table],ignore_index=True)
table.to_csv(out/'mfiii_matched.csv',index=False)
trans=[]
old=r/'soilsens/results/darmstadt/correction_20261217'
for directory in [old/'transfer_mfiv',*b.glob('mfiv_*'),*b.glob('continued_mfiv_*')]:
 for path in directory.glob('mfiv_*.json'):
  if any(x in path.stem for x in ['config']):continue
  d=json.loads(path.read_text())
  if d.get('status')!='ok' or d.get('completed_end_h',-1)<d.get('requested_end_h',1e10)-1e-6:continue
  series='MF_IV_'+d['loading']+'_conductor_'+('fluidized_backfill' if d['bed']=='fbf' else d['bed'])
  ts,ys=D.ser_of(T,series,'temperature_C');frame=pd.read_csv(path.with_suffix('.csv'))
  d['conductor']=score(ts,ys,frame,'T_conductor_mean_C',24.,d['requested_end_h'])
  trans.append(dict(source=str(path.relative_to(r)),case=directory.name,bed=d['bed'],loading=d['loading'],variant=d['variant'],**{'conductor_'+k:v for k,v in d['conductor'].items()},max_mass_relative=d['max_mass_relative'],max_energy_defect_J_m=d['max_energy_defect_J_m']))
tf=pd.DataFrame(trans);tf.to_csv(out/'mfiv_matched.csv',index=False)
if len(tf):
 fig,axs=plt.subplots(1,3,figsize=(13,4))
 for ax,load in zip(axs,['CL','EVU','PV']):
  group=tf[tf.loading==load].copy();group['label']=np.where(group['case']=='transfer_mfiv',np.where(group.variant=='base','Original baseline','Previous radial correction'),np.where(group['case'].str.contains('harmonic'),'Angular8 + harmonic','Angular8 + integral'));group=group.drop_duplicates(['bed','loading','label'])
  pivot=group.pivot_table(index='bed',columns='label',values='conductor_MAE',aggfunc='first');pivot.plot.bar(ax=ax);ax.set_title(load+' conductor');ax.set_ylabel('MAE (C)');ax.legend(fontsize=5)
 fig.tight_layout();fig.savefig(out/'MFIV_Transfer.png',dpi=150);plt.close(fig)
if len(table):
 for bed in table.bed.unique():
  ts,ys=D.ser_of(T,'MF_III_CL_sheath_'+bed,'temperature_C');mo=M[(M.sensor_id=='MF_III_CL_VWC_'+bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h')
  fig,axs=plt.subplots(2,1,figsize=(12,7),sharex=True);axs[0].plot(ts,ys,'k',label='Measured sheath');axs[1].plot(mo.elapsed_time_h,mo.volumetric_water_content_pct/100,'k',label='Measured near-cable water')
  for row in table[(table.bed==bed)&(table.window=='primary')].itertuples():
   df=pd.read_csv(r/row.source);tc=next(c for c in ['T_sheath_C','sheath_mean_C','T_sheath_model_C'] if c in df);mc=next(c for c in ['theta_probe','theta_probe_mean','theta_probe_model'] if c in df);axs[0].plot(df.t_h,df[tc],label=row.case);axs[1].plot(df.t_h,df[mc])
  axs[0].legend(fontsize=6,ncol=2);axs[0].set_ylabel('Sheath (C)');axs[1].set_ylabel('Water volume fraction');axs[1].set_xlabel('Elapsed h')
  for ax in axs:ax.axvline(648,color='gray',ls=':');ax.grid(alpha=.2)
  fig.tight_layout();fig.savefig(out/(bed+'_Convergence_Prehistory.png'),dpi=150);plt.close(fig)
# Convergence is assessed on identical simulation timestamps over the full run.
ref=old/'full_angular8_integral/cass_cond_gain7_integral.csv';convergence=[]
if ref.exists():
 refdf=pd.read_csv(ref)
 for path in b.glob('sand_angular*/*.csv'):
  if path.stem!='cass_cond_gain7_integral' or 'prehistory'in path.parent.name:continue
  d=pd.read_csv(path)
  if d.t_h.max()<839.99:continue
  row=dict(case=path.parent.name,reference=str(ref.relative_to(r)))
  for col in ['T_sheath_C','theta_probe','T_conductor_max_C']:
   delta=np.interp(refdf.t_h,d.t_h,d[col])-refdf[col];row[col+'_max_abs_difference']=float(abs(delta).max());row[col+'_mean_abs_difference']=float(abs(delta).mean())
  convergence.append(row)
pd.DataFrame(convergence).to_csv(out/'convergence_full_840h.csv',index=False)
print('complete MFIII windows',len(rows),'MFIV cases',len(trans),'engineering results',len(engine),flush=True)
