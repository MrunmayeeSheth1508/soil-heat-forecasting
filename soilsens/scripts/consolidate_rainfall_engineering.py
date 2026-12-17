"""Complete-only surface-enabled rainfall comparisons; not measured validation."""
from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';O=B/'consolidated';P=B/'rainfall_engineering'


def main():
 if not (P/'protocol.json').exists() or not list(P.glob('*/COMPLETED.json')):return
 protocol=json.loads((P/'protocol.json').read_text());rows=[];frames={}
 fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,layout='constrained')
 for path in P.glob('*/COMPLETED.json'):
  d=json.loads(path.read_text());name=d['request']['id'];row=dict(case=name,status=d['status'],error=d.get('error'),future_rain_mm=d['input_future_rain_mm'],source=str(path.relative_to(R)))
  if d['status']=='ok':
   f=pd.read_csv(path.parent/'details'/d['run_id']/'trajectory_at_limit.csv');assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==72.
   frames[name]=f;axes[0].plot(f.t_h,f.T_conductor_max_C,label=name);axes[1].plot(f.t_h,f.theta_near_cable_mean,label=name)
   row.update(peak_C=float(f.T_conductor_max_C.max()),final_near_cable_theta=float(f.theta_near_cable_mean.iloc[-1]),max_mass_relative=float(f.mass_residual.abs().max()),max_energy_defect_J_m=float(f.energy_residual_J_per_m.abs().max()))
  rows.append(row)
 axes[0].axhline(90,c='gray',ls=':');axes[0].set_ylabel('Conductor hotspot (°C)');axes[1].set_ylabel('Near-cable mean VWC (m³/m³)');axes[1].set_xlabel('Assessment horizon (h)')
 for ax in axes:
  ax.grid(alpha=.2);ax.set_xlim(0,72)
  if frames:ax.legend(fontsize=8)
 fig.suptitle('Surface-enabled model-reference scenarios;750A; future rain unavailable in GRU mode')
 fig.savefig(O/'Rainfall_Engineering.png',dpi=160);fig.savefig(O/'Rainfall_Engineering.pdf');plt.close(fig)
 pd.DataFrame(rows).to_csv(O/'Rainfall_Engineering_Register.csv',index=False)
 comparisons=[]
 for a,b,meaning in [('observed_without_future_rain','observed_with_rain','Future rain information only; same observed futureT/theta'),('GRU_unavailable_future_rain','observed_with_rain','Combined forecast/background/rain information difference; not pure forecastT skill')]:
  if a not in frames or b not in frames:continue
  f,g=frames[a],frames[b];t=np.union1d(f.t_h,g.t_h)
  for column in ['T_conductor_max_C','theta_near_cable_mean']:
   x=np.interp(t,f.t_h,f[column]);y=np.interp(t,g.t_h,g[column]);error=y-x
   comparisons.append(dict(reference=b,comparison=a,observable=column,reference_minus_comparison_peak=float(y.max()-x.max()),max_abs_difference=float(abs(error).max()),time_mean_abs_difference=float(np.trapezoid(abs(error),t)/72.),final_difference=float(error[-1]),meaning=meaning))
 pd.DataFrame(comparisons,columns=['reference','comparison','observable','reference_minus_comparison_peak','max_abs_difference','time_mean_abs_difference','final_difference','meaning']).to_csv(O/'Rainfall_Engineering_Matched.csv',index=False)
 (O/'Rainfall_Engineering_Scope.json').write_text(json.dumps(dict(completed=len(rows),successful=sum(r['status']=='ok' for r in rows),protocol=protocol,
  scope='Only full72h successful trajectories enter comparisons. Surface infiltration/evaporation use the existing conservative contracts;Epot0explicitly excludes atmospheric-demand forecasting. Main closed-surface population is not used as an unmatched causal rainfall comparator. Failed cases remain in register.'),indent=2))
 print('RAIN_COMPLETE',len(rows),'SUCCESS',sum(r['status']=='ok' for r in rows))


if __name__=='__main__':main()
