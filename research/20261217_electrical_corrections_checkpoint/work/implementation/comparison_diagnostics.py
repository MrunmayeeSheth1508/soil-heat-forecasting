from pathlib import Path
import argparse,sys,json,math
from unittest.mock import patch
import numpy as np
a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path,required=True);args=a.parse_args()
sys.path[:0]=[str(args.root),str(args.root/'proposal/code/07_local_ground_model'),str(args.root/'soilsens/tests')]
from soilsens.src.physics import coupled as C,hydro as H
import radial_thermal_solver as R
from test_radial_thermal_solver import simple_cfg
M=H.HydraulicMaterial('sand','DARM_SAND',.391)
def grid(nx=2):
    return H.HydroGrid(np.full(nx,.02),np.array([.02]),np.array([0.,.02]),np.full((1,nx),'sand',object),{'sand':M},np.full((1,nx),.06),vapour=True,vapour_storage=False,gravity=False)
out={}
g=grid();r=g.step(60,np.array([[80.,20.]]),1/60)
out['closed_energy_defect_J_per_m']=float(r.heat_source_W_per_m.sum()*60)
g=grid(1);g.vapour_storage=True;g.temperature=np.array([[20.]])
def mass(T):return float(((g.theta+np.maximum(g.phi-g.theta,0.)*M.rho_v(g.theta,T)/H.RHO_W)*g.V).sum())
w0=mass(np.array([[20.]]));g.step(60,np.array([[80.]]),1/60)
out['sealed_heating_total_water_error_m3_per_m']=mass(np.array([[80.]]))-w0
def warm(*a,**kw):return object(),[{'T_conductor_max_C':20.}]
def peak(model,snap,fn,horizon_h=72,dt_h=1,record=False,**kw):
    I=fn(0)
    if I>100:raise RuntimeError('Numerical failure below physical limit')
    p=20+.001*I*I
    return (p,[dict(t_h=0.,T_conductor_max_C=20.),dict(t_h=72.,T_conductor_max_C=p)]) if record else p
with patch.object(C,'warm_up',side_effect=warm),patch.object(C,'peak_for',side_effect=peak):res=C.find_current_limit(object(),90,0,I_guess=150)
out['failure_frontier_search']={k:res.get(k) for k in ['status','I_star_A','highest_feasible_tested']}
d=R.simulate(simple_cfg(hist_h=24,fut_h=1,I=300,bg=15),dt_s=600)
out['radial_constant_capacity_max_enthalpy_fraction_error']=max(abs(x['frac_diff']) for x in d.attrs['enthalpy_check'].values())
g=grid();g.vapour_storage=True;T=np.array([[70.,40.]])
g.theta=np.array([[.008,.02]]);g.u=g.psi_of_theta(g.theta);u=g.u.copy();m=g._fields(g.theta,u,T)[3];v=g._vapour_rhs(g.theta,T)
_,J,_=g._newton_system(u,T,m,v,0,3600);fd=np.zeros((2,2))
for j in range(2):
    eps=max(abs(u.ravel()[j])*1e-5,1e-5);up=u.copy();um=u.copy();up.ravel()[j]+=eps;um.ravel()[j]-=eps
    fd[:,j]=(g._newton_system(up,T,m,v,0,3600,False)[0]-g._newton_system(um,T,m,v,0,3600,False)[0])/(2*eps)
out['vapour_jacobian_relative_error']=float(np.linalg.norm(J.toarray()-fd)/np.linalg.norm(fd))
args.out.parent.mkdir(exist_ok=True,parents=True);args.out.write_text(json.dumps(out,indent=2),encoding='utf8');print(json.dumps(out,indent=2))
