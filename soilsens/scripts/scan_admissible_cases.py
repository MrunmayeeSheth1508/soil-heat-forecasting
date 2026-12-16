import sys, time, collections
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from soilsens.src.data import loader as L
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E

iss = L.load_issue_inventory()
iss = iss[(iss.split == "val") & iss.init_ok & iss.past_ok]
print("val issues with init_ok&past_ok:", len(iss), "stations", iss.station.nunique())
rows, why = [], collections.Counter()
t0 = time.time()
for r in iss.itertuples():
    try:
        fc = forecast_issue(r.station, r.issue, "persistence")
        E.build_environment(fc, "persistence")
        ok, reason = True, ""
    except Exception as e:
        ok, reason = False, str(e)[:90]
    rows.append(dict(station=r.station, issue=r.issue, admissible=ok, reason=reason)); why[reason or "OK"] += 1
print("time %.0fs" % (time.time() - t0))
df = pd.DataFrame(rows)
out = "soilsens/results/coupled"
import os; os.makedirs(out, exist_ok=True)
df.to_csv(out + "/case_admissibility.csv", index=False)
print(why.most_common(8))
print(df[df.admissible].groupby("station").size().sort_values(ascending=False).head(12))
