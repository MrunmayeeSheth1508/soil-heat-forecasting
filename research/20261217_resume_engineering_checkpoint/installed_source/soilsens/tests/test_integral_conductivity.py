from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.integrate import quad
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H
from soilsens.src.physics.integral_conductivity import IntegralMobility


@pytest.mark.parametrize('heads',[(-20.,-.3),(-10000.,-.8),(-.5,-.5)])
def test_integral_mobility_matches_independent_darcian_integral_and_derivatives(heads):
    m=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5);i=IntegralMobility(m);a,b=heads
    value,da,db=i.mean(np.array([a]),np.array([b]));K=lambda h:float(m.K_of(m.theta_of(h)))
    if a==b:assert value[0]==pytest.approx(K(a));return
    nodes=m.psi_tab[(m.psi_tab>a)&(m.psi_tab<b)]
    integral=quad(K,a,b,points=nodes,epsabs=1e-16,epsrel=1e-9,limit=1000)[0]
    assert value[0]*(b-a)==pytest.approx(integral,rel=1e-7,abs=1e-18)
    for endpoint,derivative in [(0,da),(1,db)]:
        eps=max(abs(heads[endpoint])*1e-5,1e-6);hi=list(heads);lo=list(heads);hi[endpoint]+=eps;lo[endpoint]-=eps
        finite=(i.mean(np.array([hi[0]]),np.array([hi[1]]))[0]-i.mean(np.array([lo[0]]),np.array([lo[1]]))[0])/(2*eps)
        np.testing.assert_allclose(derivative,finite,rtol=1e-5,atol=1e-18)

@pytest.mark.parametrize('boundary',[False,True])
def test_integral_face_full_jacobian_and_closed_mass(boundary):
    m=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5)
    g=H.HydroGrid([.02,.02],[.02],[0.,.02],np.full((1,2),'sand',object),{'sand':m},np.array([[.01,.08]]),gravity=False,vapour=True,thermal_liquid_gain=7.,liquid_face='integral')
    class Head:
        def __call__(self,y,t):return np.full_like(y,-1.)
        def temperature(self,y,t):return np.full_like(y,30.)
    if boundary:g.bnd['left']=('head',Head())
    T=np.array([[70.,40.]]);g.temperature=T.copy();u=g.u.copy();mass=g.water_content(g.theta,T);v=g._vapour_rhs(g.theta,T)
    _,J,_=g._newton_system(u,T,mass,v,0.,3600.);finite=np.zeros((2,2))
    for j in range(2):
        eps=max(abs(u.ravel()[j])*1e-5,1e-5);a=u.copy();b=u.copy();a.ravel()[j]+=eps;b.ravel()[j]-=eps
        finite[:,j]=(g._newton_system(a,T,mass,v,0.,3600.,False)[0]-g._newton_system(b,T,mass,v,0.,3600.,False)[0])/(2*eps)
    assert np.linalg.norm(J.toarray()-finite)/np.linalg.norm(finite)<1e-7
    g.bnd['left']=('closed',);before=g.total_water_m3_per_m();g.step(30.,T,30/3600)
    assert abs(g.total_water_m3_per_m()-before)<1e-12


def test_integral_coupling_preserves_phase_enthalpy_and_checkpoint_identity(tmp_path):
    from soilsens.tests.test_conductivity_convention import model
    from soilsens.src.physics import coupled as C
    from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint
    base=model('conductive_reference')
    m=C.CoupledModel(base.cfg,{'sand':'sand'},base.hmat,balanced=False,conductivity_convention='conductive_reference',thermal_liquid_gain=7.,liquid_face='integral')
    m.initialise(0.);m.step(300.,.125)
    assert abs(m.last_diagnostics['energy_residual_J_per_m'])<1e-4
    assert m.last_diagnostics['mass_residual']<1e-8
    path=tmp_path/'integral.npz';save_checkpoint(m,path);other=model('conductive_reference');other.initialise(0.)
    with pytest.raises(ValueError,match='configuration/material'):restore_checkpoint(other,path)
