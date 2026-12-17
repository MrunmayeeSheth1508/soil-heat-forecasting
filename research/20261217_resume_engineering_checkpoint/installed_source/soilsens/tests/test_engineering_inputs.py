import numpy as np
from soilsens.experiments.coupled.corrected_engineering import mode_environment, environment_audit


def test_persistence_and_gru_receive_distinct_forecasts_with_identical_history():
    calls=[]
    def provider(station, issue, model):
        calls.append(model)
        return dict(station=station,issue=issue,model=model,hist_T=np.full((168,5),20.),
            hist_M=np.full((168,5),.1),hist_P=np.zeros(168),
            fc_T=np.full((72,5),20. if model=='persistence' else 23.),
            fc_M=np.full((72,5),.1 if model=='persistence' else .12))
    envs={}
    for mode in ['persistence','trained_forecast']:
        envs[mode],_=mode_environment('example','2018-05-25',mode,forecast_fn=provider)
    assert calls==['persistence','GRUp_V3']
    audit=environment_audit(envs)['persistence_vs_trained']
    assert audit['identical_history'] and not audit['identical_future']
    assert audit['max_temperature_difference_C']==3.
    assert np.isclose(audit['max_moisture_difference'],.02)
    assert 'persistence forecast' in envs['persistence'].provenance['temperature']


def test_retrospective_inputs_are_not_requested_as_learned_forecast():
    calls=[]
    def provider(station, issue, model):
        calls.append(model)
        return dict(station=station,issue=issue,model=model,hist_T=np.full((168,5),20.),
            hist_M=np.full((168,5),.1),hist_P=np.zeros(168),
            recorded_T=np.full((72,5),21.),recorded_M=np.full((72,5),.11),recorded_P=np.ones(72))
    env,selected=mode_environment('example','2018-05-25','observed_future',forecast_fn=provider)
    assert selected=='persistence' and calls==['persistence']
    assert np.all(env.T[:,env.t_h>0]==21.)
    assert 'RETROSPECTIVE' in env.provenance['temperature']


def test_installation_filter_runs_selected_geometry_once():
    from soilsens.experiments.coupled.corrected_engineering import installation_selection
    specs=[('trained_forecast',arr,None,None) for arr in ['trefoil_direct','single_ducted','two_circuits']]
    selected=installation_selection(specs,'single_ducted','installations')
    assert selected==[('trained_forecast','single_ducted',None,None)]
    assert len(installation_selection(specs,'single_ducted','modes'))==3
