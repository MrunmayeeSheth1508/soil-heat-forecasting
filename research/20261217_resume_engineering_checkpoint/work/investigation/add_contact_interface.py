from pathlib import Path

root=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=root/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py'
s=p.read_text(encoding='utf8')
needle='        ct = cfg["cable_types"][cab["cable_type"]]\n        mats_c = cfg["materials"]'
replacement='''        ct = cfg["cable_types"][cab["cable_type"]]
        contact = cab.get("thermal_contact", {})
        R_contact = float(val(contact.get("resistance_K_m_per_W", 0.0)))
        if not math.isfinite(R_contact) or R_contact < 0.0:
            raise R.ConfigError("Cable contact resistance must be finite and nonnegative (K m/W)")
        mats_c = cfg["materials"]'''
assert s.count(needle)==1;s=s.replace(needle,replacement)
needle='G_surf_raw=G_surf_raw, r_eff_m=r_eff, r_s_m=r_s, R_footprint_corr=R_corr, footprint_correction=footprint_correction))'
assert s.count(needle)==1;s=s.replace(needle,'G_surf_raw=G_surf_raw, r_eff_m=r_eff, r_s_m=r_s, R_contact=R_contact, R_footprint_corr=R_corr, footprint_correction=footprint_correction))')
p.write_text(s,encoding='utf8')
p=root/'soilsens/src/physics/coupled.py';s=p.read_text(encoding='utf8').replace('FORMULATION_VERSION = "conservative_phase_enthalpy_v2"','FORMULATION_VERSION = "conservative_phase_enthalpy_v3_contact"');p.write_text(s,encoding='utf8')
p=root/'soilsens/tests/test_contact_interface.py'
p.write_text('''"""Optional massless contact: analytical series rise and unchanged ground heat."""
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
    assert abs(cond_dT(T1,m1)-cond_dT(T0,m0)-10)<1e-7
    assert np.max(abs(T1[:m1.g.N]-T0[:m0.g.N]))<1e-7
    ch=m1.chains[0]
    assert abs(ch["G_surf"]*(T1[ch["idx"][-1]]-T1[:m1.g.N][ch["foot"].ravel()].mean())-25)<1e-7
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
''',encoding='utf8')
print('Added optional static, nonnegative series contact; zero remains the default.')
