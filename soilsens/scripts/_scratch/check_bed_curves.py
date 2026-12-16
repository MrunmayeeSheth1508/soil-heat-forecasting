import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\proposal\code\07_local_ground_model")
import numpy as np, pandas as pd
import radial_thermal_solver as R
import reconstruct_darmstadt as D
rows = []
for bed in ("sand", "silt", "loam", "fbf"):
    M = D.MATS[bed]
    for th in (0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.28, 0.30, 0.35):
        try:
            rows.append(dict(bed=bed, theta=th, k=R.conductivity(M, th)))
        except Exception as e:
            rows.append(dict(bed=bed, theta=th, k=np.nan))
print(pd.DataFrame(rows).pivot(index="theta", columns="bed", values="k").round(3).to_string())
T, L, W, Mo = D.load()
for bed in ("sand", "silt", "loam"):
    v = Mo[Mo.sensor_id == f"MF_III_CL_VWC_{bed}"].volumetric_water_content_pct.describe()
    u = Mo[Mo.sensor_id == f"MF_III_CL_VWC_{bed}_undisturbed"].volumetric_water_content_pct.describe()
    print(bed, "near-cable VWC% mean/min/max", round(v["mean"], 1), v["min"], v["max"], "| undisturbed mean", round(u["mean"], 1))
for bed in ("sand", "silt", "loam"):
    t, y = D.ser_of(T, f"MF_III_CL_sheath_{bed}", "temperature_C")
    print(bed, "measured sheath T at h=24,100,300,600:", [round(float(np.interp(h, t, y)), 1) for h in (24, 100, 300, 600)])
