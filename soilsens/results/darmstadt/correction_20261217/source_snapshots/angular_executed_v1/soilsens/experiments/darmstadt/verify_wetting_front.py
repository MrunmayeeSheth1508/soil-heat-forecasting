"""Independent Gardner test: exponential K and retention give linear horizontal diffusion."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np,pandas as pd
from scipy.special import erfc
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=a.root.resolve();a.out.mkdir(exist_ok=False,parents=True);sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H

class Gardner(H.HydraulicMaterial):
 def __init__(self):
    self.dry_endpoint_head_m=None;self.name='gardner';self.phi=self.theta_s=self.theta_max=.4;self.theta_r=.001;self.psi_max=0.;self.psi_tab=np.linspace(-10.,0.,121);self.th_tab=self.theta_of(self.psi_tab);self.K_tab=self.K_of(self.th_tab);self.liquid_viscosity=self.stefan=False;self._identity=object();self.measured_K_range=None;self.measured_retention_range=(self.th_tab[0],.4)
 def _smooth(self):return self._identity
 def theta_of(self,h):return .001+.399*np.exp(2*np.asarray(h))
 def psi_of(self,theta):return np.log((np.asarray(theta)-.001)/.399)/2
 def C_of(self,h):return 2*.399*np.exp(2*np.asarray(h))
 def K_of(self,theta):return 1e-6*(np.asarray(theta)-.001)/.399
 def dK_of(self,theta):return np.full_like(np.asarray(theta),1e-6/.399)

m=Gardner();D=1e-6/(2*.399);initial=.0011;wet=.30;end_s=900.;dt=5.;rows=[]
for method in ['harmonic','integral']:
 for dx in [.02,.01,.005]:
  nx=round(.6/dx);g=H.HydroGrid(np.full(nx,dx),[1.],[0.,1.],np.full((1,nx),'gardner',object),{'gardner':m},np.full((1,nx),initial),vapour=False,vapour_storage=False,gravity=False,liquid_face=method)
  g.bnd['left']=('head',lambda y,t:np.full_like(y,float(m.psi_of(wet))));T=np.full((1,nx),20.);g.temperature=T.copy();before=g.total_water_m3_per_m();maxres=0.
  for step in range(round(end_s/dt)):
   result=g.step(dt,T,(step+1)*dt/3600);maxres=max(maxres,result.mass_residual_rel)
  x=(np.arange(nx)+.5)*dx;exact=initial+(wet-initial)*erfc(x/(2*np.sqrt(D*end_s)))
  water=g.total_water_m3_per_m()-before;exactwater=2*(wet-initial)*np.sqrt(D*end_s/np.pi)
  row=dict(method=method,dx_m=dx,dt_s=dt,end_s=end_s,L1_water_content=float(np.mean(abs(g.theta[0]-exact))),integrated_water_error=float(water-exactwater),max_mass_relative=maxres)
  pd.DataFrame(dict(x_m=x,theta_model=g.theta[0],theta_analytic=exact)).to_csv(a.out/f'{method}_{dx}.csv',index=False);rows.append(row);print(row,flush=True)
pd.DataFrame(rows).to_csv(a.out/'metrics.csv',index=False)
(a.out/'provenance.json').write_text(json.dumps(dict(scope='Semi-infinite horizontal diffusion analytic erfc solution; far boundary 0.6m has negligible analytic perturbation by900s. D=Ks/[alpha(theta_s-theta_r)], no fitted field parameters.',source_sha256={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [r/'soilsens/src/physics/hydro.py',r/'soilsens/src/physics/integral_conductivity.py',Path(__file__).resolve()]}),indent=2))

