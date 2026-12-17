"""Compare only complete840h surface variants on identical observation masks."""
from pathlib import Path
import json,sys,hashlib
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')]
import reconstruct_darmstadt as D
B=R/'soilsens/results/framework_20261217';O=B/'consolidated';case='cass_cond_gain7_integral_rain'


def main():
 T,L,W,M=D.load();ts,vs=D.ser_of(T,'MF_III_CL_sheath_sand','temperature_C')
 w=M[(M.sensor_id=='MF_III_CL_VWC_sand')&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=w.elapsed_time_h.to_numpy();vm=w.volumetric_water_content_pct.to_numpy()/100
 folders=[('20mm row-mean stress',B/'physical_surface_v2/rain_ra25_y20mm'),('20mm cellwise stress',B/'local_surface_20mm_full'),('10mm cellwise stress',B/'local_surface_10mm_full'),('20mm cellwise15min',B/'local_surface_20mm_quarter')]
 fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,layout='constrained');axes[0].plot(ts,vs,'k.',ms=1,label='Measured sheath');axes[1].plot(tm,vm,'k.',ms=1,label='Measured probe');rows=[];complete=[]
 for label,folder in folders:
  p=folder/(case+'.json')
  if not p.exists():continue
  d=json.loads(p.read_text())
  if d['status']!='ok' or d['completed_end_h']<839.999:continue
  f=pd.read_csv(folder/(case+'.csv'));complete.append((label,f))
  for ax,column in [(axes[0],'T_sheath_C'),(axes[1],'theta_probe')]:ax.plot(f.t_h,f[column],label=label,lw=1.4)
  dry=float(f.theta_probe.iloc[0]-np.interp(648,f.t_h,f.theta_probe));observed=float(vm[0]-np.interp(648,tm,vm))
  for window,lo,hi in [('primary',24,648),('rewetting',648,840),('full',24,840)]:
   row=dict(case=label,window=window,lo_h=lo,hi_h=hi,drying_recovery_pct=100*dry/observed,rewetting_delta=float(np.interp(840,f.t_h,f.theta_probe)-np.interp(648,f.t_h,f.theta_probe)),observed_rewetting_delta=float(np.interp(840,tm,vm)-np.interp(648,tm,vm)),max_mass_relative=d['max_mass_relative'],max_energy_defect_J_m=d['max_step_energy_defect_J_m'],source=str(p.relative_to(R)))
   for name,t,y,col in [('temperature',ts,vs,'T_sheath_C'),('moisture',tm,vm,'theta_probe')]:
    k=(t>=lo)&(t<=hi);pred=np.interp(t[k],f.t_h,f[col]);e=pred-y[k]
    row.update({name+'_n':int(k.sum()),name+'_MAE':float(abs(e).mean()),name+'_RMSE':float(np.sqrt(np.mean(e*e))),name+'_bias':float(e.mean()),name+'_peak_error':float(pred.max()-y[k].max())})
   rows.append(row)
 axes[0].set_ylabel('Sheath temperature (°C)');axes[1].set_ylabel('Probe VWC (m³/m³)');axes[1].set_xlabel('Time (h)');axes[0].legend(fontsize=8)
 for ax in axes:ax.set_xlim(0,840);ax.grid(alpha=.2);ax.axvline(648,c='gray',ls=':')
 fig.suptitle('MF III sand: complete840h surface runs, original initialization; no parameter fitting')
 fig.savefig(O/'Cellwise_Surface_Comparison.png',dpi=160,bbox_inches='tight');fig.savefig(O/'Cellwise_Surface_Comparison.pdf',bbox_inches='tight');plt.close(fig)
 pd.DataFrame(rows).to_csv(O/'Cellwise_Surface_Matched.csv',index=False)
 results=dict(complete);pairs=[]
 for kind,coarse,fine in [('vertical mesh','20mm cellwise stress','10mm cellwise stress'),('timestep','20mm cellwise stress','20mm cellwise15min')]:
  if coarse not in results or fine not in results:continue
  a,b=results[coarse],results[fine]
  for window,lo,hi in [('primary',24,648),('rewetting',648,840),('full',0,840)]:
   t=np.unique(np.r_[a.t_h[(a.t_h>=lo)&(a.t_h<=hi)],b.t_h[(b.t_h>=lo)&(b.t_h<=hi)],lo,hi])
   for column in ['T_sheath_C','T_conductor_max_C','theta_probe']:
    if column not in a or column not in b:continue
    va=np.interp(t,a.t_h,a[column]);vb=np.interp(t,b.t_h,b[column]);error=vb-va
    pairs.append(dict(kind=kind,coarser=coarse,finer=fine,window=window,observable=column,
     max_abs_difference=float(abs(error).max()),time_mean_abs_difference=float(np.trapezoid(abs(error),t)/(hi-lo)),
     bias=float(np.trapezoid(error,t)/(hi-lo)),final_difference=float(error[-1]),peak_difference=float(vb.max()-va.max())))
 pd.DataFrame(pairs).to_csv(O/'Cellwise_Surface_Convergence.csv',index=False)
 sourcecheck=[]
 for label,folder in folders[1:]:
  manifest=folder.with_name(folder.name+'_provenance')/'INTERVENTION.json';snapshot=manifest.parent/'runtime_patch_at_start.py'
  if manifest.exists() and snapshot.exists():
   m=json.loads(manifest.read_text());sourcecheck.append(dict(case=label,runtime_patch_sha_matches=hashlib.sha256(snapshot.read_bytes()).hexdigest()==m['runtime_patch_sha256']))
 (O/'Cellwise_Surface_Scope.json').write_text(json.dumps(dict(complete_cases=[name for name,_ in complete],source_snapshot_checks=sourcecheck,
  scope='Pointwise version of existing beta law, same parameters/forcing; timestep named explicitly; area-integrated diagnostics conserve accepted water/energy. Constitutive/atmospheric adequacy remains uncertain.1cm/2cm convergence is assessed only after both840h runs complete. Unfinished or failed prefixes excluded.'),indent=2))
 print(pd.DataFrame(rows)[['case','window','temperature_MAE','moisture_MAE','drying_recovery_pct']].to_string(index=False))


if __name__=='__main__':main()
