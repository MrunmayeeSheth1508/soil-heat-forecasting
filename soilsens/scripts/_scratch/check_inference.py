import sys, numpy as np
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
from soilsens.src.forecasting import inference as I
print(I.available_models())
for m in ['persistence', 'GRU_V3', 'GRUens_V3', 'LGBM_V3', 'GRUs_V3_s20260002']:
    f = I.forecast_issue('AL_Fairhope_3_NE', '2019-02-22 08:00', m)
    print(m, np.round(f['fc_T'][[0, 71]], 2).tolist(), np.round(f['fc_M'][[0, 71]], 3).tolist())
print('recorded', np.round(f['recorded_T'][[0, 71]], 2).tolist(), np.round(f['recorded_M'][[0, 71]], 3).tolist())
