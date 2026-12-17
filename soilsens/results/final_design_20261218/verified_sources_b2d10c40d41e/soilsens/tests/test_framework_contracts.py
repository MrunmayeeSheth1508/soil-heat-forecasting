"""Framework-stage regressions: provenance, delivered inference and mesh controls."""
import numpy as np
import pytest
import pandas as pd
import torch
from soilsens.src.forecasting import inference as I,train as T,data as D
from soilsens.scripts import verified_training as V
from test_coupled import small_cfg
import cross_section_thermal_solver as X


def test_operational_purged_matches_saved_batch_prediction():
    path=T.RES/'purged/pred_gru_V3_eval_spell.npz'
    b=dict(np.load(T.CACHE/'eval_spell.npz',allow_pickle=True))
    eligible=np.flatnonzero(b['T0_ok'].all(1))
    k=int(eligible[len(eligible)//2])
    f=I.forecast_issue(str(b['station'][k]),b['time'][k],'GRUp_V3')
    saved=np.load(path)
    np.testing.assert_allclose(f['fc_T'],b['T0'][k]+saved['dT'][k],atol=1e-5)
    np.testing.assert_allclose(f['fc_M'],saved['M'][k],atol=1e-6)


def test_scaler_families_are_loaded_separately():
    assert I._scaler(True) is not I._scaler(False)
    assert I._scaler(True) is I._scaler(True)


def test_validation_uses_valid_counts_not_batch_size():
    class Zero(torch.nn.Module):
        def forward(self,x):return torch.zeros_like(x),torch.zeros_like(x)
    x=torch.tensor([[[1.]],[[100.]],[[3.]]]);mask=torch.tensor([[[1.]],[[0.]],[[1.]]])
    b=(x,x,x,mask,mask)
    assert V.validation(Zero(),b,batch=1)==V.validation(Zero(),b,batch=2)==(4.,2.,2.)


def test_epoch_restart_restores_optimizer_and_rng_exactly(tmp_path):
    torch.set_num_threads(1)
    rng=np.random.default_rng(50);nf=len(D.feature_names('V1'))
    b=(torch.tensor(rng.normal(size=(5,168,nf)),dtype=torch.float32),
       torch.tensor(rng.normal(size=(5,72,5)),dtype=torch.float32),
       torch.tensor(rng.normal(size=(5,72,5)),dtype=torch.float32),torch.ones((5,72,5)),torch.ones((5,72,5)))
    config=dict(epochs=4,patience=8,batch=3)
    a=tmp_path/'a';c=tmp_path/'c';a.mkdir();c.mkdir()
    full,h1=V.fit('V1',71,b,b,config,a)
    V.fit('V1',71,b,b,config,c,stop_after=2)
    resumed,h2=V.fit('V1',71,b,b,config,c)
    for key,value in full.state_dict().items():assert torch.equal(value,resumed.state_dict()[key])
    assert [h['val_loss'] for h in h1]==[h['val_loss'] for h in h2]
    with pytest.raises(ValueError,match='mismatch'):V.fit('V1',71,b,b,dict(config,epochs=5),c)


def test_optional_vertical_cap_resolves_surface_without_changing_x_grid():
    cfg=small_cfg();a=X.build_model(cfg)
    cfg['domain']['cross_section']['h_max_y_m']=.02;b=X.build_model(cfg)
    assert np.max(np.diff(b.g.ye))<=.0200000001
    assert np.array_equal(a.g.xe,b.g.xe)
    cfg['domain']['cross_section']['h_max_y_m']=0
    with pytest.raises(ValueError):X.build_model(cfg)


def test_missing_persistence_does_not_borrow_scoring_population():
    from soilsens.src.forecasting.baselines import persistence
    b=dict(yT=np.zeros((2,72,5)),SM0_persist=np.array([[np.nan]*5,[.3]*5]))
    _,m,valid=persistence(b)
    assert np.isnan(m[0]).all() and not valid[0].any()
    np.testing.assert_equal(m[1],np.full((72,5),.3,dtype=np.float32))


def test_incompatible_pierre_proxy_refused_before_current_search(monkeypatch):
    from soilsens.src.assessment import coupled_service as S
    from soilsens.src.physics.environment import Environment
    from soilsens.src.physics import coupled as C
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.399),np.zeros(len(t)),'observed_future')
    def unexpected(*a,**k):raise AssertionError('Current search must not run for incompatible material')
    monkeypatch.setattr(C,'find_current_limit',unexpected)
    out=S.assess_coupled('SD_Pierre_24_S','2020-08-23','observed_future',env_override=env,save=False,physics_profile='sand_study_angular_integral_v1')
    assert out['status']=='material_environment_incompatible' and 'clipped' in out['error']
    assert out.get('I_star_A') is None


def test_nested_work_limit_is_shared_and_restores_accepted_state(monkeypatch):
    from test_coupled import model
    from soilsens.src.physics import hydro as H
    m=model(balanced=False);m.initialise(0.);snap=m.snapshot();original=m.hy._newton_system;calls=[]
    def fails(*a,**k):
        calls.append(1);original(*a,**k)
        raise H.HydroConvergenceError('Manufactured difficulty')
    monkeypatch.setattr(m.hy,'_newton_system',fails)
    with pytest.raises(H.HydroWorkLimit):m.step(300.,1.,max_hydraulic_evaluations=2)
    assert len(calls)==3 and m.t_h==snap.t_h and m.hy._work_remaining is None
    np.testing.assert_array_equal(m.th.T,snap.T)
    np.testing.assert_array_equal(m.hy.theta,snap.theta)
    np.testing.assert_array_equal(m.hy.u,snap.u)
