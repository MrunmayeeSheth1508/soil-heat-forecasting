"""Complete-horizon waveform and engineering-resolution evidence."""
from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';O=B/'consolidated'


def trajectory(path,data):
 f=pd.read_csv(path.parent/'details'/data['run_id']/'trajectory_at_limit.csv')
 assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==72. and (np.diff(f.t_h)>0).all()
 return f


def above_limit(t,y,limit=90.):
 a=np.asarray(y[:-1])-limit;b=np.asarray(y[1:])-limit;dt=np.diff(t)
 fraction=np.where((a>0)&(b>0),1.,0.)
 rising=(a<=0)&(b>0);falling=(a>0)&(b<=0)
 fraction[rising]=b[rising]/(b[rising]-a[rising]);fraction[falling]=a[falling]/(a[falling]-b[falling])
 return float(np.dot(dt,fraction))


def main():
 rows=[];sources=[];fig,axes=plt.subplots(3,1,figsize=(10,9),sharex=True,layout='constrained')
 for path in sorted((B/'fixed_waveform_engineering').glob('*/COMPLETED.json')):
  d=json.loads(path.read_text())
  if d['status']!='ok':continue
  f=trajectory(path,d);spec=d['request']['shape'];times=np.asarray(spec['t_h']);amps=np.asarray(spec['values_A']);assert spec['interpolation']=='hold'
  current_rms=float(np.sqrt(np.dot(np.diff(times),amps[:-1]**2)/72.))
  assert abs(current_rms-750.)<1e-10
  name=d['request']['id'];axes[0].step(times,amps,where='post',label=name)
  axes[1].plot(f.t_h,f.T_conductor_max_C,label=name);axes[2].plot(f.t_h,f.theta_backfill_mean,label=name)
  rows.append(dict(case=name,current_RMS_A=current_rms,peak_C=float(f.T_conductor_max_C.max()),
   peak_time_h=float(f.t_h.iloc[f.T_conductor_max_C.argmax()]),time_above90_linear_h=above_limit(f.t_h.to_numpy(),f.T_conductor_max_C.to_numpy()),
   final_theta_backfill=float(f.theta_backfill_mean.iloc[-1]),max_mass_relative=float(f.mass_residual.abs().max()),max_energy_defect_J_m=float(f.energy_residual_J_per_m.abs().max()),
   source=str(path.relative_to(R)),service_sha256=d['assessment_source_sha256']))
  sources.append(dict(path=str(path.relative_to(R)),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 rating=B/'waveform_current_search/COMPLETED.json';rated=None
 if rating.exists():
  rated=json.loads(rating.read_text())
  if rated['status']=='ok':
   f=trajectory(rating,rated);axes[1].plot(f.t_h,f.T_conductor_max_C,'k--',label='Permissible cyclic multiplier')
   rating_summary={k:rated.get(k) for k in ['status','multiplier','permissible_RMS_A','permissible_peak_current_A','peak_C','min_margin_C','search']}
   post=B/'waveform_fine_postverification/COMPLETED.json'
   if post.exists():rating_summary['finer_timestep_postverification']=json.loads(post.read_text())
   (O/'Cyclic_Rating_Summary.json').write_text(json.dumps(rating_summary,indent=2))
 axes[0].set_ylabel('Current per conductor (A)');axes[1].set_ylabel('Conductor hotspot (°C)');axes[2].set_ylabel('Mean backfill VWC (m³/m³)');axes[2].set_xlabel('Forecast horizon (h)');axes[1].axhline(90.,c='gray',ls=':')
 for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=8);ax.set_xlim(0,72)
 fig.suptitle('Same750A RMS / same forecast and prior loading; equal I²dt does not imply equal Joule heat')
 fig.savefig(O/'Fixed_Waveform_Engineering.png',dpi=160);fig.savefig(O/'Fixed_Waveform_Engineering.pdf');plt.close(fig)
 pd.DataFrame(rows).to_csv(O/'Fixed_Waveform_Engineering_Metrics.csv',index=False)
 baseline=B/'engineering_population/runs/00_ND_Northgate_5_ESE_20210817__GRUr_V4__fixed/COMPLETED.json';base_data=json.loads(baseline.read_text());frames={'sectors8_mesh4':trajectory(baseline,base_data)}
 for path in (B/'engineering_resolution').glob('*/COMPLETED.json'):
  d=json.loads(path.read_text())
  if d['status']=='ok':frames[d['request']['id']]=trajectory(path,d)
 comparisons=[]
 for name,a,b in [('angular8to16','sectors8_mesh4','sectors16_mesh4'),('mesh4to2mm_at16','sectors16_mesh4','sectors16_mesh2'),('angular16to32_at2mm','sectors16_mesh2','sectors32_mesh2')]:
  if a not in frames or b not in frames:continue
  f,g=frames[a],frames[b];t=np.union1d(f.t_h,g.t_h)
  for column in ['T_conductor_max_C','theta_near_cable_mean']:
   va=np.interp(t,f.t_h,f[column]);vb=np.interp(t,g.t_h,g[column]);e=vb-va
   comparisons.append(dict(comparison=name,coarser=a,finer=b,observable=column,max_abs_difference=float(abs(e).max()),time_mean_abs_difference=float(np.trapezoid(abs(e),t)/72.),initial_difference=float(e[0]),peak_difference=float(vb.max()-va.max()),final_difference=float(e[-1])))
 pd.DataFrame(comparisons).to_csv(O/'Engineering_Resolution_Matched.csv',index=False)
 fine_rating=B/'engineering_resolution_rating/COMPLETED.json'
 if fine_rating.exists():
  d=json.loads(fine_rating.read_text());summary={k:d.get(k) for k in ['status','I_star_A','peak_C','coarser_reference_I_star_A','current_resolution_difference_A','search']}
  summary['scope']='One-case current-resolution control, not a universal error bound. Fixed-current mesh/sector effects are reported separately to expose cancellation.'
  (O/'Engineering_Resolution_Rating.json').write_text(json.dumps(summary,indent=2))
 (O/'Execution_Followup_Scope.json').write_text(json.dumps(dict(completed_fixed_waveforms=len(rows),completed_resolution_cases=list(frames),waveform_rating_status=None if rated is None else rated['status'],sources=sources,
  current_meaning='Waveform values are actual supplied amperes. Corresponding current search returns a multiplier, not an I_star_A constant.',
  exceedance_duration='Linearly interpolated threshold crossings between accepted numerical records; distinct from raw sampled-indicator duration in the original runner summary.',
  limits='One frozen sand installation/environment. Source identity and material assumptions explicit; these are numerical model assessments, not measured cable or ampacity validation.'),indent=2))
 print(pd.DataFrame(rows).to_string(index=False));print('RESOLUTION_PAIRS',len(comparisons))


if __name__=='__main__':main()
