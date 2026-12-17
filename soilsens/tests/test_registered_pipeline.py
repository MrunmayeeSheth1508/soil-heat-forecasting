import numpy as np
import pandas as pd
from soilsens.src.forecasting import inference as I,data as D,train as T
from soilsens.src.forecasting.registered_models import entry,moisture_blend


def test_replicated_operational_and_saved_gpu_predictions_agree():
    from pathlib import Path
    root=Path(__file__).resolve().parents[2];metadata=entry('GRUr_V4')
    z=np.load(root/metadata['predictions']['eval_spell']);k=0
    f=I.forecast_issue(str(z['station'][k]),z['time'][k],'GRUr_V4')
    st=D.load_arrays(str(z['station'][k]));i=st.index.get_loc(pd.Timestamp(z['time'][k]))
    np.testing.assert_allclose(f['fc_T'],st.ST[i][None,:]+z['dT'][k],atol=2e-5,rtol=1e-5)
    np.testing.assert_allclose(f['fc_M'],np.maximum(z['M'][k],0),atol=2e-6,rtol=1e-5)
    g=I.forecast_issue(str(z['station'][k]),z['time'][k],'GRUr_V4+VM')
    p=I.forecast_issue(str(z['station'][k]),z['time'][k],'persistence')
    np.testing.assert_array_equal(g['fc_T'],f['fc_T'])
    np.testing.assert_allclose(g['fc_M'],moisture_blend('GRUr_V4',f['fc_M'],p['fc_M']))
    assert I.checkpoint_family('GRUr_V4+VM')=='purged_replicated_v2'


def test_operational_baselines_ignore_future_changes(monkeypatch):
    import copy
    station='ND_Northgate_5_ESE';issue=pd.Timestamp('2018-05-25 08:00')
    st=D.load_arrays(station);i=st.index.get_loc(issue)
    altered=copy.deepcopy(st);altered.ST[i+1:]=77;altered.SM[i+1:]=.9;altered.CTX[i+1:]=999;altered.P[i+1:]=99
    for model in ['STAT_DIURNAL','COND_GLOBAL']:
        monkeypatch.setattr(D,'load_arrays',lambda name:st);a=I.forecast_issue(station,issue,model)
        monkeypatch.setattr(D,'load_arrays',lambda name:altered);b=I.forecast_issue(station,issue,model)
        np.testing.assert_array_equal(a['fc_T'],b['fc_T']);np.testing.assert_array_equal(a['fc_M'],b['fc_M'])


def test_fixed_current_journal_reuses_completed_warmup_and_forecast(tmp_path):
    from soilsens.src.physics.environment import Environment
    from soilsens.src.assessment.coupled_service import assess_coupled
    t=np.arange(-1.,3.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.1),np.zeros(len(t)),'persistence')
    kw=dict(env_override=env,search=False,save=False,physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',
            pre_h=1,horizon_h=2,proposed_A=300.,dt_h=.5,search_checkpoint_dir=tmp_path/'journal')
    a=assess_coupled('manufactured','2020-01-01','persistence',**kw)
    b=assess_coupled('manufactured','2020-01-01','persistence',**kw)
    assert a['status']==b['status']=='ok'
    assert a['peak_C_at_proposed']==b['peak_C_at_proposed']
    assert len(b['search_checkpoint_reused'])==2
