"""Optional massless contact: analytical series rise and unchanged ground heat."""
import copy
import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"proposal/code/07_local_ground_model"))
import cross_section_thermal_solver as X
import radial_thermal_solver as R
from test_cross_section_solver import cfg2d,cond_dT

def test_contact_steady_rise_equals_heat_times_resistance():
    cfg=cfg2d(X_half=2,H=2,h_fine=.004,h_max=.2,q=25)
    T0,m0=X.steady_state(cfg,[300.])
    cfg["cables"][0]["thermal_contact"]={"resistance_K_m_per_W":{"value":.4,"unit":"K m/W","basis":"analytical test"}}
    T1,m1=X.steady_state(cfg,[300.])
    assert abs(cond_dT(T1,m1)-cond_dT(T0,m0)-10)<1e-6
    assert np.max(abs(T1[:m1.g.N]-T0[:m0.g.N]))<1e-6
    ch=m1.chains[0]
    assert abs(ch["G_surf"]*(T1[ch["idx"][-1]]-T1[:m1.g.N][ch["foot"].ravel()].mean())-25)<1e-6
    # Property reassembly must retain, rather than erase, the contact interface.
    G=ch["G_surf"];X._assemble(m1);assert ch["G_surf"]==G

def test_zero_contact_matches_existing_formulation():
    cfg=cfg2d(X_half=2,H=2,h_fine=.004,h_max=.2)
    T0,m0=X.steady_state(cfg,[300.])
    cfg["cables"][0]["thermal_contact"]={"resistance_K_m_per_W":0.}
    T1,m1=X.steady_state(cfg,[300.])
    np.testing.assert_array_equal(T0,T1)

@pytest.mark.parametrize("bad",[-.1,float("inf"),float("nan")])
def test_invalid_contact_rejected(bad):
    cfg=cfg2d(X_half=2,H=2,h_fine=.004,h_max=.2)
    cfg["cables"][0]["thermal_contact"]={"resistance_K_m_per_W":bad}
    with pytest.raises(R.ConfigError,match="contact resistance"):
        X.build_model(cfg)


def test_models_own_mutable_hydraulic_materials():
    from soilsens.src.physics import coupled as C,hydro as H
    cfg=cfg2d(X_half=2,H=2,h_fine=.004,h_max=.2)
    material=H.HydraulicMaterial('sand','DARM_SAND',.391)
    shared={'sand':material};mapping={'soil':'sand','soil2':'sand'}
    first=C.CoupledModel(copy.deepcopy(cfg),mapping,shared,transport=False)
    second=C.CoupledModel(copy.deepcopy(cfg),mapping,shared,transport=False)
    original=material.K_tab.copy()
    first.hmat['sand'].beta=0.
    first.hmat['sand'].K_tab[:]=1e-22
    assert second.hmat['sand'].beta==material.beta==4.
    np.testing.assert_array_equal(second.hmat['sand'].K_tab,original)
    np.testing.assert_array_equal(material.K_tab,original)
    assert first.hy.materials['sand'] is first.hmat['sand']
