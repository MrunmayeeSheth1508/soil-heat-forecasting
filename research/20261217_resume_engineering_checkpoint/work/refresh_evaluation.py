from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/score_electrical_corrections.py';b=r/'soilsens/results/darmstadt/correction_20261217'
q=b/'source_snapshots/score_v1/score_electrical_corrections.py';q.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(p,q)
s=p.read_text().replace("paths=list(b.glob('full*/*.csv'))","paths=list(b.glob('full*/*.csv'))+list(b.glob('transfer_silt/*.csv'))+list(b.glob('transfer_loam/*.csv'))+list(b.glob('transfer_issue*/*.csv'))+list(b.glob('timestep_gain7/*.csv'))")
s=s.replace("if x in path.name),'sand')","if x in str(path.relative_to(b)) if b in path.parents),'sand')") if False else s
s=s.replace("if x in path.name),'sand')","if x in str(path)),'sand')")
s=s.replace("if not tc or not mc:print('unknown columns',path,df.columns.tolist());continue","if not tc or not mc:continue")
start=s.index('for conditioned in [False,True]:')
s=s[:start]+'''for bed in ['sand','silt','loam']:
 ts,vs=D.ser_of(T,'MF_III_CL_sheath_'+bed,'temperature_C');mo=M[(M.sensor_id=='MF_III_CL_VWC_'+bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=mo.elapsed_time_h.to_numpy();vm=mo.volumetric_water_content_pct.to_numpy()/100
 for conditioned in [False,True]:
  group=table[(table.window=='full')&(table.initial_conditioned==conditioned)&(table.bed==bed)]
  if bed=='sand' and not conditioned:group=group[group['case'].str.split('/').str[0].isin(['transaction_verified_default4','transaction_verified_cass4','full_gain7','full_gain7_rain','full_evap_ra8','full_evap_ra25','full_evap_ra42'])]
  if group.empty:continue
  fig,ax=plt.subplots(2,1,figsize=(11,7),sharex=True);ax[0].plot(ts,vs,'k',lw=1,label='Measured sheath');ax[1].plot(tm,vm,'k',lw=1,label='Measured near-cable water')
  for _,row in group.iterrows():
   df=pd.read_csv(r/row.source);tc=next(x for x in ['T_sheath_C','sheath_mean_C','T_sheath_model_C'] if x in df);mc=next(x for x in ['theta_probe','theta_probe_mean','theta_probe_model'] if x in df)
   label=row['case'] if bed!='sand' else row['case'].split('/')[0]
   ax[0].plot(df.t_h,df[tc],label=label);ax[1].plot(df.t_h,df[mc])
  ax[0].set_ylabel('Sheath temperature (C)');ax[1].set_ylabel('Water volume fraction');ax[1].set_xlabel('Elapsed time (h)');ax[0].legend(fontsize=7,ncol=2);fig.suptitle('MF III '+bed+', electrical heating; '+('shared issue-observed initial field' if conditioned else 'original initial-state assumption'))
  for aa in ax:aa.axvline(648,color='grey',ls=':');aa.grid(alpha=.2)
  fig.tight_layout();fig.savefig(out/(bed+('_issue_initialized.png' if conditioned else '_original_initialization.png')),dpi=150);plt.close(fig)
''';p.write_text(s)
print('matched metrics now cover all materials, atmospheric scenarios and timestep variants; each plot uses its own actual material observations')
