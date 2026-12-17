"""Expanded matched-experiment population, chosen by PREDEFINED eligibility and stratification rules (not by outcome).

Pool: issues in soilsens/results/coupled/case_admissibility.csv flagged admissible (complete moisture & temperature history, 2018-2021 heat-spell
issues of the original inventory).  For every pool case the OBSERVED future (retrospective only) and the issue-time state are summarised:
   rain_mm   = sum of recorded precipitation over the 72 h after the issue
   hot       = mean recorded 5 cm soil temperature over the 72 h after the issue
   wet20     = mean 20 cm moisture over the 24 h before the issue
Strata (applied in this order; a case is assigned to the first that fits):
   rain      rain_mm >= 10
   hot       hot >= 75th percentile of the remaining pool
   dry       wet20 <= 25th percentile of the remaining pool
   moist     wet20 >= 75th percentile of the remaining pool
   ordinary  everything else
Within each stratum N_PER cases are drawn with seed 42, at most one per station (then repeated stations only if the stratum is short).
Environments per case: fixed_reference, persistence, observed_future, trained GRUens_V1..V4, LGBM_V3, LGBM_V4; physics: thermal_only and liquid_vapour.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from soilsens.src.forecasting.inference import forecast_issue   # noqa: E402

N_PER = int(sys.argv[1]) if len(sys.argv) > 1 else 4
pool = pd.read_csv(ROOT / "soilsens/results/coupled/case_admissibility.csv"); pool = pool[pool.admissible].reset_index(drop=True)
feat = ROOT / "soilsens/results/coupled/case_features.csv"
if feat.exists():
    F = pd.read_csv(feat)
else:
    rows = []
    for i, r in pool.iterrows():
        try:
            f = forecast_issue(r.station, r.issue, "persistence")
            rows.append(dict(station=r.station, issue=r.issue, rain_mm=float(np.nansum(f["recorded_P"])), hot=float(np.nanmean(f["recorded_T"][:, 0])),
                             wet20=float(np.nanmean(f["hist_M"][-24:, 2])), month=int(pd.Timestamp(r.issue).month)))
        except Exception as e:
            rows.append(dict(station=r.station, issue=r.issue, error=repr(e)))
    F = pd.DataFrame(rows); F.to_csv(feat, index=False)
F = F.dropna(subset=["rain_mm", "hot", "wet20"]).reset_index(drop=True)
F["stratum"] = ""
rest = np.ones(len(F), bool)
m = F.rain_mm >= 10; F.loc[m, "stratum"] = "rain"; rest &= ~m
q = F.loc[rest, "hot"].quantile(0.75); m = rest & (F.hot >= q); F.loc[m, "stratum"] = "hot"; rest &= ~m
q = F.loc[rest, "wet20"].quantile(0.25); m = rest & (F.wet20 <= q); F.loc[m, "stratum"] = "dry"; rest &= ~m
q = F.loc[rest, "wet20"].quantile(0.75); m = rest & (F.wet20 >= q); F.loc[m, "stratum"] = "moist"; rest &= ~m
F.loc[rest, "stratum"] = "ordinary"
rng = np.random.default_rng(42)
pick = []
for s, g in F.groupby("stratum"):
    g = g.sample(frac=1.0, random_state=int(rng.integers(1 << 30)))
    first = g.drop_duplicates("station")
    take = pd.concat([first, g.drop(first.index)]).head(N_PER)
    pick.append(take)
P = pd.concat(pick).reset_index(drop=True)
P.to_csv(ROOT / "soilsens/results/coupled/case_strata.csv", index=False)
print(F.stratum.value_counts().to_dict()); print(P[["stratum", "station", "issue", "rain_mm", "hot", "wet20"]].round(2).to_string())

ENVS = [("fixed_reference", None), ("persistence", None), ("observed_future", None)] + [("trained_forecast", f"GRUens_V{v}") for v in (1, 2, 3, 4)] + [("trained_forecast", "LGBM_V3"), ("trained_forecast", "LGBM_V4")]
specs = []
for _, c in P.iterrows():
    for mode, model in ENVS:
        for ph in ("thermal_only", "liquid_vapour"):
            specs.append(dict(id=f"exp|{c.stratum}|{c.station}|{c.issue}|{mode}:{model}|{ph}", station=c.station, issue=str(c.issue), mode=mode, model=model or "GRUens_V3",
                              physics=ph, group="expanded", stratum=c.stratum))
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_expanded.json", "w"), indent=1)
print(len(specs), "specs")
