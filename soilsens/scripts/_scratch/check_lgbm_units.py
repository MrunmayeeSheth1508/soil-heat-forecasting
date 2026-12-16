import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
import numpy as np, pandas as pd
from soilsens.src.forecasting import inference as I
cache = r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\models\cache\eval_all.npz"
e = np.load(cache, allow_pickle=True)
st, tm = e["station"], pd.to_datetime(e["time"])
j = int(np.where((st == "AL_Fairhope_3_NE") & (tm == pd.Timestamp("2019-02-22 08:00")))[0][0]) if ((st == "AL_Fairhope_3_NE") & (tm == pd.Timestamp("2019-02-22 08:00"))).any() else int(np.where(st == "AL_Fairhope_3_NE")[0][5])
iss = tm[j]
p = np.load(r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\results\forecast\pred_lgbm_V3_eval_all.npz")
print("stored LGBM dT lead72", np.round(p["dT"][j, 71], 3), "M lead72", np.round(p["M"][j, 71], 3))
print("truth dT lead72", np.round(e["yT"][j, 71], 3), "M", np.round(e["yM"][j, 71], 3), "persist M", np.round(e["SM0_persist"][j], 3))
f = I.forecast_issue("AL_Fairhope_3_NE", iss, "LGBM_V3")
print("inference dT lead72", np.round(f["fc_T"][71] - f["fc_T"][0] * 0 - e["T0"][j], 3), "M", np.round(f["fc_M"][71], 3))
