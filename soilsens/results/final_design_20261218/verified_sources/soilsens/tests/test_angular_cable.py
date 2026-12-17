from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.sparse.linalg import spsolve
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics.environment import Environment
from soilsens.src.assessment import coupled_service as S
from soilsens.src.physics import coupled as C
import cross_section_thermal_solver as X


def build(sectors=None):
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.10),np.zeros(len(t)),'persistence')
    cfg,mapping=S.build_case(env,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.0025)
    return X.build_model(cfg,footprint_correction=False,angular_sectors=sectors)


def fixed_environment_steady(m,localized=False):
    from scipy.ndimage import binary_dilation
    outside=~m.cable_footprint_mask;m.fixed|=outside
    m.fixed_T={'environment':(outside,dict(t_h=[-1.,1.],values=[20.,20.],unit='C',basis='scenario',source='Uniform analytic boundary'))}
    m.k[outside]=1e6 if not localized else .026
    if localized:
        ch=m.chains[0];cx=ch['cable']['position']['x_m']['value'];cy=ch['cable']['position']['depth_m']['value']
        patch=outside&binary_dilation(ch['foot'])&(m.g.Y>cy)&(abs(m.g.X-cx)<.006)
        assert patch.any();m.k[patch]=1e6
    X._assemble(m);m.initialise(0.);q=np.zeros(m.Ntot)
    for ch in m.chains:q[ch['idx'][ch['is_cond']]]=20.*ch['area'][ch['is_cond']]/ch['area'][ch['is_cond']].sum()
    fixed=X._fixed_values(m,0.);rhs=q[m.free]-(m.K_FD@fixed)
    m.T[m.free]=spsolve(m.K_FF,rhs);m.T[m.fixed_idx]=fixed
    return m.conductor_temperatures()[m.chains[0]['cable']['cable_id']]


def test_angular_uniform_boundary_recovers_radial_mode_and_preserves_material_inventory():
    a=build(1);b=build(8);ta=fixed_environment_steady(a);tb=fixed_environment_steady(b)
    assert ta==pytest.approx(tb,abs=2e-5)
    assert a.chains[0]['C'].sum()==pytest.approx(b.chains[0]['C'].sum(),rel=1e-14)
    assert a.chains[0]['area'].sum()==pytest.approx(b.chains[0]['area'].sum(),rel=1e-14)
    assert np.max(abs((b.K-b.K.T).data),initial=0.)<1e-9
    row_sum=np.asarray(b.K.sum(axis=1)).ravel();row_scale=np.asarray(abs(b.K).sum(axis=1)).ravel()
    assert np.all(abs(row_sum)<=16*np.finfo(float).eps*np.maximum(row_scale,1.))
    assert np.isfinite(b.T_field()).all()


def test_resolving_angular_spreading_increases_resistance_for_localized_heat_sink():
    legacy=build();angular=build(16)
    baseline=fixed_environment_steady(legacy,True);resolved=fixed_environment_steady(angular,True)
    assert resolved>baseline+.1
    assert max(angular.conductor_hotspot_temperatures().values())>=max(angular.conductor_temperatures().values())


def test_angular_coupled_step_conserves_heat_and_water():
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.10),np.zeros(len(t)),'persistence')
    cfg,mapping=S.build_case(env,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.0025)
    model,_,_=S.make_model(env,cfg,mapping,balanced=False,angular_sectors=8)
    model.initialise(0.);model.step(300.,.125)
    assert abs(model.last_diagnostics['energy_residual_J_per_m'])<1e-4
    assert model.last_diagnostics['mass_residual']<1e-8
    assert np.isfinite(model.th.T_field()).all()


def test_service_source_identity_does_not_reread_edited_module_files(monkeypatch):
    from unittest.mock import patch
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.10),np.zeros(len(t)),'persistence')
    original=Path.read_bytes
    def guarded(path):
        if path.name in ['coupled.py','hydro.py','angular_cable.py']:raise AssertionError('Late on-disk source fingerprint would misidentify imported code')
        return original(path)
    monkeypatch.setattr(Path,'read_bytes',guarded)
    with patch.object(C,'warm_up',return_value=(object(),[])),patch.object(C,'peak_for',return_value=(20.,[])):
        result=S.assess_coupled('test','2020-01-01','persistence',env_override=env,search=False,save=False,transport=False)
    assert result['status']=='ok'
    assert result['physics_source_sha256']==S._LOADED_PHYSICS_SOURCE_SHA256


def test_issue_initialization_rejects_changed_angular_geometry(tmp_path):
    from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,file_sha
    from soilsens.src.physics.initialization import import_issue_field
    from soilsens.tests.test_conductivity_convention import model
    source=model();source.initialise(0.);path=tmp_path/'issue.npz';save_checkpoint(source,path)
    target=C.CoupledModel(source.cfg,{'sand':'sand'},source.hmat,balanced=False,angular_sectors=1);target.initialise(0.)
    with pytest.raises(ValueError,match='angular geometry'):import_issue_field(target,path,file_sha(path))
