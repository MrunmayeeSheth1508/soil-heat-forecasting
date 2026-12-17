import numpy as np
import pytest
from soilsens.src.forecasting.development_residuals import development_residuals


def fixture_files(root):
    c=root/'soilsens/models/cache';c.mkdir(parents=True)
    p=root/'soilsens/results/forecast/purged';p.mkdir(parents=True)
    shape=(3,72,5)
    mask=np.ones(shape,bool);mask[1,0,0]=False
    np.savez(c/'val.npz',time=np.array(['2017-01-01','2017-12-25','2017-12-30'],dtype='datetime64[ns]'),
             station=np.array(['a','b','c']),yT=np.ones(shape)*3,yM=np.ones(shape)*.2,
             mT=mask,mM=np.ones(shape,bool),SM0_persist=np.ones((3,5))*.15)
    np.savez(p/'pred_gru_V3_val.npz',dT=np.ones((2,72,5)),M=np.ones((2,72,5))*.1)


def test_residual_pool_uses_purged_predictions_and_excludes_incomplete_and_future_targets(tmp_path):
    fixture_files(tmp_path)
    t,m,idx,data,meta=development_residuals(root=tmp_path)
    assert t.shape==(1,72,5) and np.all(t==2.)
    assert np.allclose(m,.1) and idx.tolist()==[0]
    assert meta['removed_boundary_rows']==1
    assert meta['n_target_rows']==2 and meta['n_complete']==1
    assert all('multiseed' not in p for p in meta['source_sha256'])


def test_residual_pool_matches_persistence_moisture_variant_and_refuses_protocol_mismatch(tmp_path):
    fixture_files(tmp_path)
    _,m,_,_,meta=development_residuals('GRUp_V3+PM',root=tmp_path)
    assert np.allclose(m,.05)
    with pytest.raises(ValueError,match='protocol'):
        development_residuals(protocol='unpurged',root=tmp_path)
    with pytest.raises(ValueError,match='match'):
        development_residuals('GRUens_V3',root=tmp_path)


def test_residual_pool_refuses_inconsistent_prediction_length(tmp_path):
    fixture_files(tmp_path)
    p=tmp_path/'soilsens/results/forecast/purged/pred_gru_V3_val.npz'
    np.savez(p,dT=np.zeros((3,72,5)),M=np.zeros((3,72,5)))
    with pytest.raises(ValueError,match='alignment'):
        development_residuals(root=tmp_path)
