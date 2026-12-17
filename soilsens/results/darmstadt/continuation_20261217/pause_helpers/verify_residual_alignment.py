from pathlib import Path
import json,sys
import numpy as np
import torch
torch.set_num_threads(1)
r=Path.cwd();sys.path.insert(0,str(r))
from soilsens.src.forecasting.development_residuals import development_residuals
from soilsens.src.forecasting.inference import forecast_issue
t,m,indices,data,meta=development_residuals(root=r)
pred=np.load(r/'soilsens/results/forecast/purged/pred_gru_V3_val.npz');rows=[]
for j in [0,len(indices)//2,len(indices)-1]:
 i=int(indices[j]);station=str(data['station'][i]);issue=data['time'][i]
 f=forecast_issue(station,issue,'GRUp_V3')
 dt=f['fc_T']-f['hist_T'][-1]
 rows.append(dict(target_row=i,station=station,issue=str(issue),
     max_T_difference_C=float(abs(dt-pred['dT'][i]).max()),
     max_moisture_difference=float(abs(f['fc_M']-pred['M'][i]).max())))
assert max(x['max_T_difference_C'] for x in rows)<1e-4,rows
assert max(x['max_moisture_difference'] for x in rows)<1e-5,rows
(r/'soilsens/results/darmstadt/continuation_20261217/RESIDUAL_ALIGNMENT_VERIFICATION.json').write_text(json.dumps(dict(pool=meta,independent_reinference=rows),indent=2))
print(rows)
