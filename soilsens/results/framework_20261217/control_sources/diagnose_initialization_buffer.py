"""Controlled check: unused older observations must not change a fixed warmup."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217'


def main():
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 t=np.arange(-4.,3.);theta=np.array([.06,.08,.10,.11,.12,.12,.12])
 full=Environment(t,np.full((5,len(t)),20.),np.tile(theta,(5,1)),np.zeros(len(t)),'persistence')
 short=Environment(t[2:],full.T[:,2:].copy(),full.theta[:,2:].copy(),np.zeros(len(t)-2),'persistence')
 original=S.C.warm_up;starts=[]
 def capture(m,*a,**kw):
  mask=m.kinds=='native';starts.append(dict(requested_t0_h=kw['t0'],native_theta0_mean=float(m.theta0[mask].mean()),native_theta0_min=float(m.theta0[mask].min())))
  return original(m,*a,**kw)
 S.C.warm_up=capture;rows=[]
 try:
  for label,env in [('extra_older_buffer',full),('exact_used_window',short)]:
   d=S.assess_coupled('diagnostic','2020-01-01','persistence',env_override=env,physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',
    prior_A=250.,proposed_A=500.,search=False,save=False,dt_h=.5,pre_h=2.,horizon_h=2.)
   assert d['status']=='ok';rows.append(dict(label=label,peak_C=d['peak_C_at_proposed'],**starts[-1]))
 finally:S.C.warm_up=original
 difference=rows[0]['peak_C']-rows[1]['peak_C'];corrected=abs(difference)<1e-10
 result=dict(service_sha256=hashlib.sha256(Path(S.__file__).read_bytes()).hexdigest(),cases=rows,peak_difference_C=difference,
  requested_initial_theta=.10,correction_verified=corrected,diagnosis=('Declared-start moisture sampling makes unused older history invariant.' if corrected else 'make_model samples native theta0 at env.t_h[0], while warm_up starts at -pre_h. An extended override can therefore initialize water at an unused older time.'),
  primary_scope='Frozen primary population, waveform and current engineering-resolution studies all use env.t_h[0]==-pre_h and are unaffected by this particular discrepancy.',
  correction_pending=None if corrected else 'Apply explicit declared initialization time or exact interval crop, with a buffer-invariance regression. Active public-service source-bound studies must first finish or be explicitly pinned; no journal identities are weakened.')
 (B/'INITIALIZATION_BUFFER_DIAGNOSTIC.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))


if __name__=='__main__':main()
