"""Verify geometry/operator and water contracts of the radial limiting study."""
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import RadialWaterGrid,change_K,H

def test_log_radius_flow_is_constant_and_conservative():
    material=H.HydraulicMaterial('sand','DARM_SAND',.391)
    material.K_of=lambda theta:np.full_like(np.asarray(theta,float),1e-8)
    material.dK_of=lambda theta:np.zeros_like(np.asarray(theta,float))
    g=RadialWaterGrid(np.geomspace(.017,.5,25),material,.2,vapour=False,vapour_storage=False)
    u=1.-.5*np.log(g.radius/.017)/math.log(.5/.017)
    g.u=u[None,:];g.theta=material.theta_of(g.u)
    g.bnd['left']=('head',lambda y,t:1.);g.bnd['right']=('head',lambda y,t:.5)
    temperature=np.full_like(g.theta,20.)
    Kl=np.full_like(g.theta,1e-8)
    q=g._face_G(Kl,'x')*(u[g.xb]-u[g.xa])
    expected=-math.pi*1e-8/math.log(.5/.017)
    np.testing.assert_allclose(q,expected,rtol=1e-12)
    residual,_,_=g._newton_system(g.u,temperature,g.water_content(g.theta,temperature),np.zeros(g.N),0.,60.)
    assert abs(residual).max()<1e-16
    assert abs(g.V.sum()-math.pi*(.5**2-.017**2))<1e-15

def test_closed_radial_heating_retains_total_water_and_internal_phase_energy():
    material=H.HydraulicMaterial('sand','DARM_SAND',.391)
    g=RadialWaterGrid([.017,.03,.05,.1],material,.08,vapour=True,vapour_storage=True)
    g.temperature=np.full_like(g.theta,20.);w=g.total_water_m3_per_m()
    T=np.array([[70.,40.,20.]])
    old_vapour_energy=float((g.vapour_enthalpy(g.theta,g.temperature)*g.V).sum())
    result=g.step(60.,T,1/60)
    assert abs(g.total_water_m3_per_m()-w)<1e-12
    change=float((g.vapour_enthalpy(g.theta,T)*g.V).sum())-old_vapour_energy
    assert abs(result.heat_source_W_per_m.sum()*60+change)<1e-8

def test_retention_integral_changes_only_dry_tabulated_conductivity():
    material=H.HydraulicMaterial('sand','DARM_SAND',.391);original=material.K_tab.copy()
    change_K(material,'retention_mualem')
    supported=material.th_tab>=material.measured_K_range[0]
    np.testing.assert_array_equal(material.K_tab[supported],original[supported])
    assert np.isfinite(material.K_tab).all() and np.all(material.K_tab>0)
    assert np.any(material.K_tab[~supported]!=original[~supported])
