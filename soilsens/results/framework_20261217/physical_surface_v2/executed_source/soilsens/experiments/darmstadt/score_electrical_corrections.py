from pathlib import Path
import argparse,json,sys
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve();b=r/'soilsens/results/darmstadt/correction_20261217';out=b/'matched_evaluation';out.mkdir(exist_ok=True)
sys.path.insert(0,str(r/'proposal/code/07_local_ground_model'));import reconstruct_darmstadt as D
T,L,W,M=D.load();rows=[]
paths=list(b.glob('full*/*.csv'))+list(b.glob('transfer_silt/*.csv'))+list(b.glob('transfer_loam/*.csv'))+list(b.glob('transfer_issue*/*.csv'))+list(b.glob('timestep_gain7/*.csv'))
paths += list((r/'soilsens/results/darmstadt/resumed_20261217').glob('transaction_verified*/*.csv'))
def stats(obs_t,obs,df,col,lo,hi):
 s=(obs_t>=lo)&(obs_t<=hi)&np.isfinite(obs);t=obs_t[s];y=obs[s];v=np.interp(t,df.t_h,df[col]);e=v-y
 return dict(n=len(t),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean()),peak_error=float(v.max()-y.max()),delta_change_error=float((v[-1]-v[0])-(y[-1]-y[0])))
for path in paths:
 if any(x in path.stem for x in ['summary','progress']):continue
 df=pd.read_csv(path)
 if 't_h' not in df or df.t_h.max()<839.99:continue
 bed=next((x for x in ['silt','loam'] if x in str(path)),'sand')
 tc=next((x for x in ['T_sheath_C','sheath_mean_C','T_sheath_model_C'] if x in df),None);mc=next((x for x in ['theta_probe','theta_probe_mean','theta_probe_model'] if x in df),None)
 if not tc or not mc:continue
 ts,vs=D.ser_of(T,'MF_III_CL_sheath_'+bed,'temperature_C');mo=M[(M.sensor_id=='MF_III_CL_VWC_'+bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=mo.elapsed_time_h.to_numpy();vm=mo.volumetric_water_content_pct.to_numpy()/100
 for label,lo,hi in [('primary',24.,648.),('rewetting',648.,840.),('full',24.,840.)]:
  row=dict(case=path.parent.name+'/'+path.stem,bed=bed,window=label,lo_h=lo,hi_h=hi,source=path.relative_to(r).as_posix(),initial_conditioned='issue' in path.stem)
  row.update({'temperature_'+k:v for k,v in stats(ts,vs,df,tc,lo,hi).items()});row.update({'moisture_'+k:v for k,v in stats(tm,vm,df,mc,lo,hi).items()})
  row.update(drying_0_648=float(np.interp(0,df.t_h,df[mc])-np.interp(648,df.t_h,df[mc])),observed_drying_0_648=float(np.interp(0,tm,vm)-np.interp(648,tm,vm)),rewetting_648_840=float(np.interp(840,df.t_h,df[mc])-np.interp(648,df.t_h,df[mc])),observed_rewetting_648_840=float(np.interp(840,tm,vm)-np.interp(648,tm,vm)))
  row['drying_recovery_pct']=100*row['drying_0_648']/row['observed_drying_0_648'];rows.append(row)
table=pd.DataFrame(rows);table.to_csv(out/'matched_metrics.csv',index=False)
print(table[table.window=='primary'][['case','temperature_MAE','temperature_RMSE','temperature_bias','temperature_peak_error','drying_recovery_pct']].to_string(index=False))
for bed in ['sand','silt','loam']:
 ts,vs=D.ser_of(T,'MF_III_CL_sheath_'+bed,'temperature_C');mo=M[(M.sensor_id=='MF_III_CL_VWC_'+bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=mo.elapsed_time_h.to_numpy();vm=mo.volumetric_water_content_pct.to_numpy()/100
 for conditioned in [False,True]:
  group=table[(table.window=='full')&(table.initial_conditioned==conditioned)&(table.bed==bed)]
  if bed=='silt':group=group[group['case']!='transfer_silt/cass_cond_gain1']
  if bed=='sand' and not conditioned:group=group[group['case'].str.split('/').str[0].isin(['transaction_verified_default4','transaction_verified_cass4','full_gain7','full_angular8','full_angular8_integral','full_angular8_integral_ra25'])]
  if group.empty:continue
  fig,ax=plt.subplots(2,1,figsize=(11,7),sharex=True);ax[0].plot(ts,vs,'k',lw=1,label='Measured sheath');ax[1].plot(tm,vm,'k',lw=1,label='Measured near-cable water')
  for _,row in group.iterrows():
   df=pd.read_csv(r/row.source);tc=next(x for x in ['T_sheath_C','sheath_mean_C','T_sheath_model_C'] if x in df);mc=next(x for x in ['theta_probe','theta_probe_mean','theta_probe_model'] if x in df)
   label=row['case'] if bed!='sand' else row['case'].split('/')[0]
   ax[0].plot(df.t_h,df[tc],label=label);ax[1].plot(df.t_h,df[mc])
  ax[0].set_ylabel('Sheath temperature (C)');ax[1].set_ylabel('Water volume fraction');ax[1].set_xlabel('Elapsed time (h)');ax[0].legend(fontsize=7,ncol=2);fig.suptitle('MF III '+bed+', electrical heating; '+('shared issue-observed initial field' if conditioned else 'original initial-state assumption'))
  for aa in ax:aa.axvline(648,color='grey',ls=':');aa.grid(alpha=.2)
  fig.tight_layout();fig.savefig(out/(bed+('_issue_initialized.png' if conditioned else '_original_initialization.png')),dpi=150);plt.close(fig)
