"""Consolidate complete final-design receipts only, preserving source/fidelity scope."""
from pathlib import Path
import sys,json,hashlib,datetime
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217'


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def reference_environment_metrics():
 """Score the exact archived inputs of the fine-reference engineering case."""
 folder=OLD/'engineering_population/18_AL_Fairhope_3_NE_20201126'
 metadata=json.loads((folder/'observed_future.json').read_text())
 assert metadata['flags']['moisture_hours_invalid_or_missing_in_window']==0
 assert metadata['flags']['moisture_hours_causally_filled']==0
 with np.load(folder/'observed_future.npz') as z:observed={k:z[k].copy() for k in z.files}
 rows=[];arrays={};t=observed['t_h'];future=(t>0)&(t<=72.);past=t<=0
 assert future.sum()==72
 for mode in ['persistence','GRUr_V4','observed_future']:
  path=folder/(mode+'.npz')
  with np.load(path) as z:data={k:z[k].copy() for k in z.files}
  arrays[mode]=data
  assert np.array_equal(data['t_h'],t)
  for key in ['T','theta']:assert np.array_equal(data[key][:,past],observed[key][:,past])
  assert np.array_equal(data['rain'][past],observed['rain'][past])
  for variable,key,unit in [('temperature','T','C'),('moisture','theta','m3/m3')]:
   for depth,index in [(str(d),i) for i,d in enumerate([5,10,20,50,100])]+[('all',None)]:
    truth=observed[key][:,future] if index is None else observed[key][index,future]
    prediction=data[key][:,future] if index is None else data[key][index,future]
    error=(prediction-truth).ravel();assert np.isfinite(error).all()
    rows.append(dict(mode=mode,variable=variable,depth_cm=depth,unit=unit,n=len(error),start_lead_h=1.,end_lead_h=72.,MAE=float(abs(error).mean()),RMSE=float(np.sqrt(np.mean(error**2))),bias=float(error.mean()),peak_error=float(prediction.max()-truth.max()),source=str(path.relative_to(R)),source_sha256=digest(path),scope='One matched engineering issue; exact archived input arrays versus observed future, no filled moisture observations. Not a new independent forecasting benchmark. Rain is unavailable in forecast modes and is not scored as a predicted zero.'))
 pd.DataFrame(rows).to_csv(B/'Final_Reference_Environmental_Metrics.csv',index=False)
 fig,axes=plt.subplots(2,2,figsize=(11,6),sharex=True,layout='constrained');shown=(t>=-24)&(t<=72)
 for col,(depth,index) in enumerate([(5,0),(100,4)]):
  for row,(key,label) in enumerate([('T','Temperature (°C)'),('theta','VWC (m³/m³)')]):
   ax=axes[row,col]
   for mode,style in [('observed_future','k-'),('persistence','C0--'),('GRUr_V4','C1-')]:ax.plot(t[shown],arrays[mode][key][index,shown],style,label=mode)
   ax.axvline(0,color='gray',ls=':');ax.grid(alpha=.2);ax.set(ylabel=label,xlim=(-24,72))
   if row==0:ax.set_title(f'{depth} cm depth')
   else:ax.set_xlabel('Time from issue (h)')
 axes[0,0].legend(fontsize=8)
 fig.suptitle('Environmental inputs for the final-reference engineering case\nSame observed history; observed future is a retrospective reference, not a forecast')
 fig.savefig(B/'Final_Reference_Environmental_Inputs.png',dpi=175);fig.savefig(B/'Final_Reference_Environmental_Inputs.pdf');plt.close(fig)


def trajectory(receipt):
 data=json.loads(receipt.read_text());p=receipt.parent/'details'/data['run_id']/'trajectory_at_limit.csv'
 frame=pd.read_csv(p);assert frame.t_h.iloc[0]==0 and frame.t_h.iloc[-1]==72.,str(p)
 return data,frame


def compare(label,before,after):
 d,a=trajectory(before);e,b=trajectory(after)
 assert d['status']==e['status']=='ok'
 assert np.array_equal(a.t_h.to_numpy(),b.t_h.to_numpy()),'Matched-output times differ'
 rows=[]
 for col in ['T_conductor_max_C','theta_near_cable_mean','theta_backfill_mean','theta_native_mean']:
  if col not in a or col not in b:continue
  diff=b[col].to_numpy()-a[col].to_numpy()
  rows.append(dict(comparison=label,observable=col,n=len(a),lo_h=0.,hi_h=72.,max_abs_difference=float(abs(diff).max()),MAE=float(abs(diff).mean()),RMSE=float(np.sqrt(np.mean(diff*diff))),bias=float(diff.mean()),peak_difference=float(b[col].max()-a[col].max()),before=str(before.relative_to(R)),after=str(after.relative_to(R)),before_sha256=digest(before),after_sha256=digest(after)))
 return rows


def reference_rating_comparison(receipts):
 """Compare verified limits and their complete observed-environment replays."""
 reference='closed_reference_rain_observed_future_rating'
 if reference not in receipts:return
 observed,observed_frame=trajectory(receipts[reference]);rows=[]
 fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained');tails=[]
 for mode in ['observed_future','persistence','GRUr_V4']:
  rating_name='closed_reference_rain_'+mode+'_rating'
  replay_name=reference if mode=='observed_future' else 'reference_rain_'+mode+'_observed_replay'
  if rating_name not in receipts or replay_name not in receipts:continue
  rating,forecast_frame=trajectory(receipts[rating_name]);replay,f=trajectory(receipts[replay_name])
  assert np.array_equal(f.t_h.to_numpy(),observed_frame.t_h.to_numpy())
  assert np.array_equal(f.t_h.to_numpy(),forecast_frame.t_h.to_numpy())
  assert rating['design']['profile_id']==observed['design']['profile_id']=='sand_closed_reference_v2'
  assert replay['environment_sha256']==observed['environment_sha256']
  assert rating['pre_h']==observed['pre_h']==96. and rating['horizon_h']==observed['horizon_h']==72.
  assert all(rating['search']['verification'][k] for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
  t=f.t_h.to_numpy();temp=f.T_conductor_max_C.to_numpy();limit=rating['T_limit_C'];delta=temp-limit
  above_h=0.
  for width,a,b in zip(np.diff(t),delta[:-1],delta[1:]):
   if a>0 and b>0:above_h+=width
   elif a>0:above_h+=width*a/(a-b)
   elif b>0:above_h+=width*b/(b-a)
  lo,hi=rating['search']['refined_thermal_bracket'];error=rating['I_star_A']-observed['I_star_A']
  rows.append(dict(mode=mode,current_A=rating['I_star_A'],observed_reference_current_A=observed['I_star_A'],current_error_A=error,current_error_pct=100*error/observed['I_star_A'],refined_lower_A=lo,refined_upper_A=hi,forecast_boundary_peak_C=rating['peak_C'],observed_replay_peak_C=float(temp.max()),observed_replay_margin_C=float(limit-temp.max()),observed_replay_exceedance_C=float(max(0.,temp.max()-limit)),observed_replay_time_above_limit_h=above_h,exceedance_integration='linear crossings between 0.25h accepted output samples',replay_end_h=float(t[-1]),profile='sand_closed_reference_v2',evidence='Retrospective model reference; one matched case, not measured ampacity or field safety validation'))
  delta=forecast_frame.T_conductor_max_C.to_numpy()-temp
  rows[-1].update(same_current_temperature_MAE_C=float(abs(delta).mean()),same_current_temperature_RMSE_C=float(np.sqrt(np.mean(delta**2))),same_current_temperature_bias_C=float(delta.mean()),same_current_temperature_peak_error_C=float(forecast_frame.T_conductor_max_C.max()-temp.max()))
  for ax in axes:ax.plot(t,temp,label=f"{mode}: {rating['I_star_A']:.2f} A")
  tails.append(temp[t>=48.])
 if rows:
  pd.DataFrame(rows).to_csv(B/'Final_Reference_Rating_Comparison.csv',index=False)
  for ax in axes:
   ax.axhline(90.,color='k',ls=':',label='Conductor limit');ax.set(xlabel='Assessment time (h)',ylabel='Conductor hotspot (°C)');ax.grid(alpha=.2)
  axes[0].set(xlim=(0,72),title='Complete assessment horizon');axes[0].legend(fontsize=8)
  axes[1].set(xlim=(48,72),ylim=(min(float(x.min()) for x in tails)-.1,max(90.,max(float(x.max()) for x in tails))+.1),title='Final 24 h detail (different vertical scale)')
  fig.suptitle('Fine-reference rated currents replayed under the same observed environment\nSpecified sand installation and 96 h history; retrospective model comparison')
  fig.savefig(B/'Final_Reference_Rating_Replays.png',dpi=175);fig.savefig(B/'Final_Reference_Rating_Replays.pdf')
 plt.close(fig)


def refresh_adoption_registers():
 records=json.loads((B/'DESIGN_ADOPTION_REGISTER.json').read_text());by_id={d['id']:d for d in records}
 for d in records:
  d['evidence']='; '.join(dict.fromkeys(d['evidence'].split('; ')))
 by_id['D30']['evidence']='Full 72 h/48 h warm-up controls diagnosed a 0.208961 C thermal-buffer offset. The 233-test gate covers varying/fractional starts; both corrected full 72 h runs peak at 76.9515038666 C and all 289 temperature/moisture samples match exactly. See Final_Matched_Equivalence.csv.'
 by_id['D30']['previous_result_impact']='Affected extra-buffer initializations are superseded diagnostics. Exact-window population and 48/96/144 h warm-up sensitivity remain unchanged; the independent Darmstadt initializer is unaffected. See INITIALIZATION_EVIDENCE_IMPACT_AUDIT.csv and COMPLETED_STAGE_REUSE.json.'
 if (B/'PHYSICAL_COMPLETED.json').exists():
  by_id['D09']['evidence']='233-test production gate including dry/wet, unequal-area and mixed-material routing; complete production 840 h electrical/rainfall reference; exact full 72 h matches to all three earlier zero-demand pointwise rainfall engineering trajectories (routing/rain/initialization equivalence, not a nonzero-evaporation test). See Final_Darmstadt_Matched_Metrics.csv and Final_Matched_Equivalence.csv.'
  by_id['D09']['previous_result_impact']='Row-mean evaporation results remain superseded controls. Runtime-patched engineering outputs have complete production equivalence. The final full-duration physical rerun also refines cable, angular and timestep resolution, so its improvement is not assigned solely to evaporation.'
 if (B/'ENGINEERING_COMPLETED.json').exists():
  by_id['D13']['evidence']='45 retained screening requests/36 valid ratings/32 observed-environment replays; three new fine-reference constant-current searches and the final cyclic search, each with resolved refined thermal bracket and +1 A check. See Final_Engineering_Register.csv.'
  by_id['D28']['evidence']='233-test gate; actual registered forecaster through final API; complete corrected initialization pair; reference constant/cyclic searches and matched surface engineering. See Final_Engineering_Register.csv and Final_Matched_Equivalence.csv.'
  p=B/'engineering/cyclic_screening_fine_rating/COMPLETED.json'
  if p.exists():
   d=json.loads(p.read_text())
   if d['status']=='ok':by_id['D14']['evidence']=f"Final complete 72 h cyclic multiplier {d['multiplier']:.9g}; accepted peak {d['peak_C']:.9g} C, verified at {d['search']['verified_dt_h']} h with accepted trajectory at {d['search']['accepted_trajectory_dt_h']} h. Resolved refined bracket and conservative-envelope +1 A check; historical coarse/fine controls remain separately versioned."
 (B/'DESIGN_ADOPTION_REGISTER.json').write_text(json.dumps(records,indent=2))
 pd.DataFrame(records).to_csv(B/'DESIGN_ADOPTION_REGISTER.csv',index=False)
 impact=json.loads((B/'EVIDENCE_IMPACT_REGISTER.json').read_text())
 for d in impact:
  if d['evidence_group']=='Runtime-patched pointwise full840h and rain engineering':
   d['status']='historical_controls_with_production_revalidation'
   d['reason']='All three zero-demand engineering trajectories match production exactly (routing/rain/initialization equivalence); nonzero evaporation has manufactured verification and a complete final 840 h production rerun with explicitly finer cable/angular/time settings.'
   d['final_use']='Reuse engineering equivalence with original provenance. Keep historical physical variants as controls; use the named final reference rerun for final-design physical metrics, without isolating evaporation from simultaneous numerical refinement.'
 (B/'EVIDENCE_IMPACT_REGISTER.json').write_text(json.dumps(impact,indent=2))
 pd.DataFrame(impact).to_csv(B/'EVIDENCE_IMPACT_REGISTER.csv',index=False)


def main():
 reference_environment_metrics()
 rows=[];receipts={};frames={};sources=[]
 for p in sorted((B/'engineering').glob('*/COMPLETED.json')):
  d=json.loads(p.read_text());name=p.parent.name;receipts[name]=p
  row=dict(case=name,status=d['status'],I_star_A=d.get('I_star_A'),multiplier=d.get('multiplier'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C')),profile=d.get('design',{}).get('profile_id'),input_contract=d.get('design',{}).get('input_contract'),source=str(p.relative_to(R)),source_sha256=digest(p),error=d.get('error'))
  row.update(waveform_rms_A=None,waveform_peak_A=None)
  if d.get('multiplier') is not None:
   shape=d['load_shape'];knots=np.asarray(shape['t_h'],float);values=np.asarray(shape['values_A'],float)
   assert knots[0]<=0. and knots[-1]>=72.
   t=np.unique(np.r_[0.,knots[(knots>0.)&(knots<72.)],72.])
   if shape.get('interpolation','hold')=='hold':
    v=values[np.searchsorted(knots,t[:-1],side='right')-1];square_integral=float(np.dot(np.diff(t),v*v));peak=float(max(v.max(),values[np.searchsorted(knots,72.,side='right')-1]))
   else:
    v=np.interp(t,knots,values);square_integral=float(np.dot(np.diff(t),(v[:-1]**2+v[:-1]*v[1:]+v[1:]**2)/3.));peak=float(v.max())
   row.update(waveform_rms_A=d['multiplier']*np.sqrt(square_integral/72.),waveform_peak_A=d['multiplier']*peak)
  row['evidence_status']='superseded_thermal_buffer_diagnostic' if name in ['initialization48_full_buffer','initialization48_cropped'] else ('final_source' if 'thermal_reference_time_h' in d.get('initialization',{}) else 'verified_equivalent_exact_window')
  if d['status']=='ok':
   _,f=trajectory(p);frames[name]=f
   row.update(start_h=float(f.t_h.iloc[0]),end_h=float(f.t_h.iloc[-1]),dt_h=d.get('dt_h'),max_mass_relative=float(f.mass_residual.abs().max()),max_energy_defect_J_m=float(f.energy_residual_J_per_m.abs().max()),native_moisture_time_h=d['initialization']['native_moisture_time_h'])
   if 'search' in d:
    v=d['search']['verification'];assert all(v[k] for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
    row.update(verification_dt_h=d['search']['verified_dt_h'],accepted_dt_h=d['search']['accepted_trajectory_dt_h'],peak_plus1_C=v['peak_plus_1_C'])
   if d.get('multiplier') is not None:
    fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True,layout='constrained')
    shape=d['load_shape'];times=np.asarray(shape['t_h'],float);current=np.asarray(shape['values_A'],float)*d['multiplier']
    if shape.get('interpolation','hold')=='hold':axes[0].step(times,current,where='post')
    else:axes[0].plot(times,current)
    axes[0].set_ylabel('Current per conductor (A)');axes[1].plot(f.t_h,f.T_conductor_max_C,label='Accepted conductor hotspot');axes[1].axhline(d['T_limit_C'],color='k',ls=':',label='Temperature limit')
    axes[1].set(xlabel='Assessment time (h)',ylabel='Conductor hotspot (°C)',xlim=(0,72));axes[1].legend(fontsize=8)
    for ax in axes:ax.grid(alpha=.2)
    fig.suptitle(f"Final cyclic screening rating (4 mm/8 sectors): multiplier {d['multiplier']:.6f}, RMS {row['waveform_rms_A']:.2f} A\nVerified at {d['search']['verified_dt_h']} h; saved accepted trajectory at {d['search']['accepted_trajectory_dt_h']} h")
    fig.savefig(B/'Final_Cyclic_Revalidation.png',dpi=175);fig.savefig(B/'Final_Cyclic_Revalidation.pdf');plt.close(fig)
  rows.append(row);sources.append(dict(path=str(p.relative_to(R)),sha256=digest(p)))
 pd.DataFrame(rows).to_csv(B/'Final_Engineering_Register.csv',index=False)
 reference_rating_comparison(receipts)
 matched=[]
 old_dry=OLD/'engineering_population/runs/00_ND_Northgate_5_ESE_20210817__GRUr_V4__fixed/COMPLETED.json'
 pairs=[('closed screening new API',old_dry,'closed_screening_dry_GRU'),('operational forecast through final API',old_dry,'operational_closed_screening_dry_GRU'),('closed reference new API',OLD/'engineering_resolution/sectors32_mesh2/COMPLETED.json','closed_reference_dry_GRU')]
 for name in ['observed_with_rain','observed_without_future_rain','GRU_unavailable_future_rain']:pairs.append(('surface production '+name,OLD/'rainfall_engineering'/name/'COMPLETED.json','surface_screening_'+name))
 for label,before,after in pairs:
  if after in receipts:matched+=compare(label,before,receipts[after])
 if all(name in receipts for name in ['initialization48_full_buffer','initialization48_cropped']):matched+=compare('Diagnosed residual thermal-buffer offset before final correction',receipts['initialization48_full_buffer'],receipts['initialization48_cropped'])
 if all(name in receipts for name in ['initialization48_thermal_corrected_full_buffer','initialization48_thermal_corrected_cropped']):matched+=compare('48h final thermal and water start; unused buffer invariance',receipts['initialization48_thermal_corrected_full_buffer'],receipts['initialization48_thermal_corrected_cropped'])
 pd.DataFrame(matched).to_csv(B/'Final_Matched_Equivalence.csv',index=False)
 if all(name in receipts for name in ['surface_reference_observed_with_rain','surface_reference_GRU_unavailable_future_rain']):
  pd.DataFrame(compare('Fine surface profile: GRU minus observed-environment model',receipts['surface_reference_observed_with_rain'],receipts['surface_reference_GRU_unavailable_future_rain'])).to_csv(B/'Final_Surface_Reference_Matched.csv',index=False)
 if frames:
  fig,axes=plt.subplots(2,1,figsize=(10,7),layout='constrained')
  for name,f in frames.items():
   if name.startswith('surface_screening_'):axes[1].plot(f.t_h,f.T_conductor_max_C,label='screen: '+name.removeprefix('surface_screening_'))
   elif name.startswith('surface_reference_'):axes[1].plot(f.t_h,f.T_conductor_max_C,'--',label='reference: '+name.removeprefix('surface_reference_'))
   elif name in ['closed_screening_dry_GRU','closed_reference_dry_GRU','operational_closed_screening_dry_GRU']:axes[0].plot(f.t_h,f.T_conductor_max_C,label=name)
  for ax in axes:ax.set(xlabel='Assessment time (h)',ylabel='Conductor hotspot (°C)',xlim=(0,72));ax.grid(alpha=.2);ax.legend(fontsize=7)
  fig.suptitle('Final public implementation: complete 72 h checks; specified sand study')
  fig.savefig(B/'Final_Engineering_Revalidation.png',dpi=170);fig.savefig(B/'Final_Engineering_Revalidation.pdf');plt.close(fig)
 # Independent materials and forecasting are unchanged evidence, explicitly sourced.
 unchanged=[]
 for name in ['MFIV_Integral_Reference_Results.csv','SF_Angular_Observable_Results.csv','Forecast_Overall.csv','Original716_Updated_Baseline_Comparison.csv','Ampacity_Matched_Complete_Case_Summary.csv','Ampacity_Matched_Replay_Summary.csv']:
  p=OLD/'consolidated'/name
  if p.exists():unchanged.append(dict(path=str(p.relative_to(R)),sha256=digest(p),adoption_impact='Unchanged operators/data; preserve original configuration/evidence level. Closed benchmark supported by production equivalence; not fine-reference or field validation.'))
 physical=[];case='cass_cond_gain7_integral_rain'
 for folder in sorted((B/'physical').glob('attempt*')) if (B/'physical').exists() else []:
  p=folder/(case+'.json')
  if not p.exists():continue
  d=json.loads(p.read_text())
  if d['status']=='ok' and d['completed_end_h']==840.:physical.append((folder,p,d))
 if physical:physical_results(physical[-1])
 refresh_adoption_registers()
 (B/'FINAL_RESULTS_SCOPE.json').write_text(json.dumps(dict(generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),engineering_complete_receipts=len(rows),engineering_successful=sum(r['status']=='ok' for r in rows),physical_reference840h_complete=bool(physical),sources=sources,reused_unchanged_sources=unchanged,scope='Only complete72h/840h records scored. Separate fidelity, boundary, material, initialization and information modes; no field validation or full V4 completion claim. Earlier override replay API differed only in operational-hour normalization; its override branch and physical operators are unchanged.'),indent=2))
 print(pd.DataFrame(rows)[['case','status','peak_C','I_star_A','multiplier']].to_string(index=False) if rows else 'No completed final engineering receipts')


def physical_results(final):
 sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')]
 import reconstruct_darmstadt as D
 T,L,W,M=D.load();ts,vs=D.ser_of(T,'MF_III_CL_sheath_sand','temperature_C')
 w=M[(M.sensor_id=='MF_III_CL_VWC_sand')&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=w.elapsed_time_h.to_numpy();vm=w.volumetric_water_content_pct.to_numpy()/100
 case='cass_cond_gain7_integral_rain';folder,receipt,data=final
 cases=[('Historical: 20 mm surface, 4 mm cable, 8 sectors, 0.5 h',OLD/'physical_surface_v2/rain_ra25_y20mm'),('Pointwise: 10 mm surface, 4 mm cable, 8 sectors, 0.5 h',OLD/'local_surface_10mm_full'),('Final: 10 mm surface, 2 mm cable, 32 sectors, 0.25 h',folder)]
 fig,axes=plt.subplots(2,1,figsize=(11,7),sharex=True,layout='constrained');axes[0].plot(ts,vs,'k.',ms=.8,label='Measured sheath');axes[1].plot(tm,vm,'k.',ms=1,label='Measured probe');rows=[]
 for name,path in cases:
  d=json.loads((path/(case+'.json')).read_text());assert d['status']=='ok' and d['completed_end_h']==840.
  f=pd.read_csv(path/(case+'.csv'));assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==840.
  axes[0].plot(f.t_h,f.T_sheath_C,lw=1,label=name);axes[1].plot(f.t_h,f.theta_probe,lw=1,label=name)
  observed_drop=vm[0]-np.interp(648,tm,vm);drop=f.theta_probe.iloc[0]-np.interp(648,f.t_h,f.theta_probe)
  for window,lo,hi in [('primary',24.,648.),('rewetting',648.,840.),('full',24.,840.)]:
   row=dict(case=name,window=window,start_h=lo,end_h=hi,drying_recovery_pct=100*drop/observed_drop,rewetting_delta=float(np.interp(840,f.t_h,f.theta_probe)-np.interp(648,f.t_h,f.theta_probe)),observed_rewetting_delta=float(np.interp(840,tm,vm)-np.interp(648,tm,vm)),max_mass_relative=d['max_mass_relative'],max_energy_defect_J_m=d['max_step_energy_defect_J_m'],source=str((path/(case+'.json')).relative_to(R)))
   for variable,t,y,column in [('temperature',ts,vs,'T_sheath_C'),('moisture',tm,vm,'theta_probe')]:
    mask=(t>=lo)&(t<=hi);prediction=np.interp(t[mask],f.t_h,f[column]);error=prediction-y[mask]
    row.update({variable+'_n':int(mask.sum()),variable+'_MAE':float(abs(error).mean()),variable+'_RMSE':float(np.sqrt(np.mean(error*error))),variable+'_bias':float(error.mean()),variable+'_peak_error':float(prediction.max()-y[mask].max())})
   rows.append(row)
 axes[0].set_ylabel('Sheath temperature (°C)');axes[1].set(ylabel='Probe VWC (m³/m³)',xlabel='Time (h)',xlim=(0,840))
 for ax in axes:ax.grid(alpha=.2);ax.axvline(648,color='gray',ls=':')
 axes[0].legend(fontsize=7);fig.suptitle('MF III sand: complete 840 h electrical reconstruction, original initialization\nNumerical settings differ as labelled; differences are not attributed solely to evaporation')
 fig.savefig(B/'Final_Darmstadt_Comparison.png',dpi=170);fig.savefig(B/'Final_Darmstadt_Comparison.pdf');plt.close(fig)
 pd.DataFrame(rows).to_csv(B/'Final_Darmstadt_Matched_Metrics.csv',index=False)


if __name__=='__main__':main()
