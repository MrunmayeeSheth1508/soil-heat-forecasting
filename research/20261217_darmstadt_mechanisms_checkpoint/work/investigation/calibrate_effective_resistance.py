"""Freeze one CL-silt DC-rise parameter before separate EVU/PV evaluation."""
from pathlib import Path
import hashlib,json,math
import numpy as np
import pandas as pd
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
result=ROOT/'soilsens/results/darmstadt/mechanism_20261217'
out=result/'calibration';out.mkdir(exist_ok=False)
baseline=result/'mfiv_baseline_v2/silt_CL_baseline.csv';perturbed=result/'mfiv_contact_calibration/silt_CL_gap1mm.csv'
data=ROOT/'SoilSens_Ampacity_Dataset/02_Electricity_and_Cables/Experimental_Temperatures.csv'
obs=pd.read_csv(data,low_memory=False);obs=obs[(obs.sensor_id=='MF_IV_CL_conductor_silt')&(obs.elapsed_time_h>=24)&(obs.elapsed_time_h<=336)]
times=obs.elapsed_time_h.to_numpy();target=obs.temperature_C.to_numpy();bias=[]
for p in [baseline,perturbed]:
    f=pd.read_csv(p);difference=np.interp(times,f.t_h,f.conductor_mean_C)-target
    bias.append(float(np.trapezoid(difference,times)/(times[-1]-times[0])))
resistance=math.log1p(.001/.017)/(2*math.pi*.026)
estimate=-bias[0]*resistance/(bias[1]-bias[0])
assert estimate>=0 and np.isfinite(estimate)
record=dict(effective_R_K_m_W=estimate,calibration_experiment='MF_IV_CL_silt only',calibration_start_h=24.,calibration_end_h=336.,criterion='Zero time-integrated mean DC-temperature bias using the two declared resistance sensitivities; no MAE minimisation',baseline_bias_C=bias[0],one_mm_equivalent_bias_C=bias[1],sensitivity_R_K_m_W=resistance,calibration_status='Frozen before calibrated EVU/PV evaluation; no further adjustment from holdouts',identifiability='Effective missing thermal resistance, confounded with moisture, initial field, contact and construction; not a measurement of cable-soil contact',independent_evaluation_records=['MF_IV_EVU_silt','MF_IV_PV_silt'],provenance=[dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in [baseline,perturbed,data]])
(out/'effective_resistance.json').write_text(json.dumps(record,indent=2),encoding='utf8');print(json.dumps(record,indent=2))
