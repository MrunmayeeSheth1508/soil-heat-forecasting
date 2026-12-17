from pathlib import Path
import json,sys
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/tests/test_framework_contracts.py'
p.write_text('''"""Framework-stage regressions: provenance, delivered inference and mesh controls."""
import numpy as np
import pytest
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
''',encoding='utf8')
b=R/'soilsens/results/framework_20261217/physical_surface';b.mkdir(parents=True,exist_ok=True)
jobs=[]
for spacing in [.02,.01]:
 name='rain_ra25_y'+str(int(spacing*1000))+'mm'
 jobs.append(dict(id=name,args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(b/name),
   '--angular','8','--h-fine','.004','--h-max-y',str(spacing),'--dt','.5','--warm-mode','thermal','--cases','cass_cond_gain7_integral_rain','--evap-ra','25','--end','840']))
(b/'jobs.json').write_text(json.dumps(jobs,indent=2))
print('Created framework verification and surface-resolution experiment requests')
