import copy,sys
from pathlib import Path
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint
from test_cross_section_solver import cfg2d

def model():
    cfg=cfg2d(X_half=1.,H=2.,h_fine=.006,h_max=.2)
    cfg['installation']['backfill']['width_m']['value']=.08
    m=C.CoupledModel(cfg,{'soil':'sand','soil2':'sand'},{'sand':H.HydraulicMaterial('sand','DARM_SAND',.391)},gravity=True,balanced=True)
    m.initialise(-1.);return m

def test_restored_state_reproduces_next_conserved_step(tmp_path):
    first=model();first.step(100.,.25)
    path=tmp_path/'state.npz';receipt=save_checkpoint(first,path,accumulators={'accepted_steps':1})
    second=model();second.hy.balance[:]=0.
    info=restore_checkpoint(second,path,expected_sha=receipt['sha256'])
    assert info['accumulators']['accepted_steps']==1
    np.testing.assert_array_equal(second.hy.balance,first.hy.balance)
    np.testing.assert_array_equal(second.hy.temperature,first.hy.temperature)
    first.step(150.,.125);second.step(150.,.125)
    np.testing.assert_allclose(second.th.T,first.th.T,rtol=0,atol=1e-10)
    np.testing.assert_allclose(second.hy.theta,first.hy.theta,rtol=0,atol=1e-12)
    assert abs(second.hy.total_water_m3_per_m()-first.hy.total_water_m3_per_m())<1e-12

def test_hash_or_physical_parameter_mismatch_refuses_restore(tmp_path):
    m=model();path=tmp_path/'state.npz';save_checkpoint(m,path)
    with pytest.raises(ValueError,match='SHA256'):restore_checkpoint(m,path,expected_sha='0'*64)
    original=m.th.T.copy();m.hmat['sand'].beta=1.
    with pytest.raises(ValueError,match='configuration/material'):restore_checkpoint(m,path)
    np.testing.assert_array_equal(m.th.T,original)

def test_legacy_state_requires_explicit_checked_migration(tmp_path):
    m=model();p=tmp_path/'old.npz'
    np.savez_compressed(p,T=m.th.T,theta=m.hy.theta,u=m.hy.u,t_h=m.t_h,water_in=0.)
    with pytest.raises(ValueError,match='Legacy'):restore_checkpoint(m,p)


def test_nonphysical_checkpoint_restore_is_transactional(tmp_path):
    m=model();m.step(100.,.25);original=m.snapshot();balance=m.hy.balance.copy()
    p=tmp_path/'bad_temperature.npz';save_checkpoint(m,p)
    with np.load(p) as archive:data={k:archive[k].copy() for k in archive.files}
    data['T'][:]=600.;data['balance'][:]=17.
    np.savez_compressed(p,**data)
    with pytest.raises(C.CoupledInstability):restore_checkpoint(m,p)
    np.testing.assert_array_equal(m.th.T,original.T)
    np.testing.assert_array_equal(m.hy.theta,original.theta)
    np.testing.assert_array_equal(m.hy.temperature,m.th.T_field())
    np.testing.assert_array_equal(m.hy.balance,balance)
    assert m.t_h==original.t_h and m.hy.total_boundary_inflow==original.water_in
