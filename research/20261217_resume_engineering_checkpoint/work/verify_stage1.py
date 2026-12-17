from pathlib import Path
import sys, json, pickle, builtins, runpy
import numpy as np
import pandas as pd

R=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
O=Path.cwd()/'work'
sys.path.insert(0,str(R))

if len(sys.argv)>1 and sys.argv[1]=='baseline':
    real_open=builtins.open
    def redirected(file,mode='r',*args,**kw):
        if 'w' in mode and str(file).endswith('forecast_verification_out.txt'):
            file=O/'fresh_forecast_verification.txt'
        return real_open(file,mode,*args,**kw)
    builtins.open=redirected
    runpy.run_path(str(R/'scripts/08_forecast_benchmark/55_forecast_verification.py'),run_name='__main__')
    raise SystemExit

C=R/'soilsens/models/cache'
PC=R/'soilsens/models/cache_purged'
e=np.load(PC/'eval_all.npz',allow_pickle=True)
yT,yM=e['yT'],e['yM']
mT=e['mT']; mM=e['mM'] & np.isfinite(e['SM0_persist'])[:,None,:]
results=[]
for arch in ['gru','lgbm']:
    for v in ['V1','V2','V3','V4']:
        p=np.load(R/f'soilsens/results/forecast/purged/pred_{arch}_{v}_eval_all.npz')
        for var,key,y,m in [('temperature','dT',yT,mT),('moisture','M',yM,mM)]:
            pred=p[key]; err=(pred-y)[m]
            row=dict(arch=arch,variant=v,variable=var,n_valid=int(m.sum()),MAE=float(np.abs(err).mean()),RMSE=float(np.sqrt((err**2).mean())))
            if var=='moisture':row.update(negative_predictions=int((pred[m]<0).sum()),nonpositive_predictions=int((pred[m]<=0).sum()),min_prediction=float(pred[m].min()))
            results.append(row)
        p.close()
print('RECOMPUTED SAVED-PREDICTION METRICS',json.dumps(results,indent=1))
splits={}
for cache in [C,PC]:
    splits[cache.name]={}
    for nm in ['train','val','eval_all','eval_spell']:
        with np.load(cache/f'{nm}.npz',allow_pickle=True) as d:
            t=pd.to_datetime(d['time'])
            splits[cache.name][nm]=dict(n=len(t),min_issue=str(t.min()),max_issue=str(t.max()))
print('ACTUAL CACHE TIME SPANS',json.dumps(splits,indent=1))
s0=pickle.load(open(C/'scaler.pkl','rb'));s1=pickle.load(open(PC/'scaler.pkl','rb'))
sd={k:float(np.max(np.abs(np.asarray(getattr(s0,k))-np.asarray(getattr(s1,k))))) for k in s0.__dict__}
print('SCALER DIFFERENCES',sd)

M=pd.read_csv(R/'SoilSens_Ampacity_Dataset/01_Soil_and_Climate/Darmstadt_Soil_Moisture.csv')
neg=M[(M.sensor_id=='MF_III_CL_VWC_sand') & (M.elapsed_time_h>=24) & (M.elapsed_time_h<=648) & (M.volumetric_water_content_pct<0)]
print('NEGATIVE SAND TARGET ROWS IN SCORE WINDOW',len(neg))
json.dump(dict(metrics=results,cache_spans=splits,scaler_difference=sd,negative_sand_target_rows=len(neg)),open('outputs/stage1_verification.json','w'),indent=2)
