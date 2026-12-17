from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218'
p=R/'soilsens/src/assessment/final_design.py';s=p.read_text();needle='    try:\n        if material_profile'
assert needle in s;s=s.replace(needle,"    try:\n        if env_override is None:\n            if not float(pre_h).is_integer() or not float(horizon_h).is_integer():raise ValueError('Registered environmental forecasts require whole-hour warm-up and horizon values; fractional research windows need an explicit environment')\n            pre_h,horizon_h=int(pre_h),int(horizon_h)\n        if material_profile");p.write_text(s)
p=R/'soilsens/tests/test_final_design.py';s=p.read_text();s+=r'''


def test_final_operational_defaults_build_registered_environment(monkeypatch):
 from soilsens.src.forecasting import inference as I
 fc=I.forecast_issue('ND_Northgate_5_ESE','2021-08-17 08:00','GRUr_V4')
 seen=[]
 monkeypatch.setattr(F.S,'forecast_issue',lambda station,issue,model:seen.append(model) or fc)
 monkeypatch.setattr(F.S.C,'warm_up',lambda *a,**kw:(object(),[]))
 monkeypatch.setattr(F.S.C,'peak_for',lambda *a,**kw:(50.,[]))
 result=F.assess_final('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast',material_profile='darmstadt_sand_study',water_boundary='closed',fidelity='screening',arrangement='single_direct',search=False,proposed_A=750.,save=False)
 assert result['status']=='ok' and seen==['GRUr_V4']
 assert result['design']['input_contract']=='registered_forecasting_service'
 assert result['initialization']['native_moisture_time_h']==-96.
 refused=F.assess_final('test','2020-01-01','persistence',material_profile='darmstadt_sand_study',water_boundary='closed',pre_h=1.5,save=False)
 assert refused['status']=='unsupported_final_design' and 'whole-hour' in refused['error']
''';p.write_text(s)
print('OPERATIONAL_HOUR_CONTRACT_CORRECTED')
