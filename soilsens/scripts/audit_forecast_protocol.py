"""Forecasting protocol audit (V4 15.6 / the 'AI evaluation and refinement' list):
  1. chronological split boundaries: do target windows cross into the next split?
  2. causal input construction: perturbation test (everything after the issue is altered; inputs must not change)
  3. validity masks: coverage of valid targets by variable/depth/split, invalid (<=0) moisture counts, issue-time temperature masks
  4. identical-event bookkeeping against the original 716-issue inventory
Writes soilsens/results/forecast/protocol_audit.json. Nothing is retrained.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from soilsens.src.data import loader as L                       # noqa: E402
from soilsens.src.forecasting import data as D, train as TR     # noqa: E402

sets, sc = TR.load_sets()
audit = {}

# ---------------------------------------------------------------- 1. split boundaries
bounds = {"train": (2012, 2015), "val": (2016, 2017), "eval_all": (2018, 2021)}
nxt = {"train": "2016-01-01", "val": "2018-01-01"}
rows = {}
for nm, s in sets.items():
    t = pd.to_datetime(s["time"])
    end = t + pd.Timedelta(hours=D.HORIZON)
    r = dict(n=int(len(t)), first_issue=str(t.min()), last_issue=str(t.max()))
    if nm in nxt:
        cross = end >= pd.Timestamp(nxt[nm])
        r["targets_crossing_into_next_split"] = int(cross.sum())
        r["fraction"] = float(cross.mean())
        r["note"] = ("targets of these issues lie partly in the next split; for 'val' this means 2018 observations (the retrospective "
                     "evaluation period) enter early stopping through the last <=3 days of 2017" if nm == "val" else
                     "targets reach into the validation years; harmless for evaluation, but a purge gap is the cleaner protocol")
    rows[nm] = r
audit["split_boundaries"] = rows

# ---------------------------------------------------------------- 2. causal perturbation test
rng = np.random.RandomState(7)
worst = 0.0; n_checked = 0
for stn in ("NE_Lincoln_8_ENE", "AL_Fairhope_3_NE", "CO_Cortez_8_SE"):
    st = D.load_arrays(stn)
    ii_all = D.issue_indices(st, (2014, 2019), stride_days=1)
    pick = rng.choice(ii_all, size=12, replace=False)
    for i in pick:
        b0 = D.build(st, np.array([i]), sc, "V4")
        st2 = D.StationArrays(st.name, st.index, st.ST.copy(), st.SM.copy(), st.P.copy(), st.CTX.copy())
        st2.ST[i + 1:] += 37.0; st2.SM[i + 1:] += 0.3; st2.P[i + 1:] = 999.0; st2.CTX[i + 1:] += 50.0
        b1 = D.build(st2, np.array([i]), sc, "V4")
        worst = max(worst, float(np.abs(b0["X"] - b1["X"]).max())); n_checked += 1
audit["causal_perturbation_test"] = dict(issues_checked=n_checked, max_abs_difference_in_inputs=worst,
                                         passed=bool(worst == 0.0),
                                         perturbation="ST+37 C, SM+0.3, rain=999 mm/h, air/solar/RH +50 for every hour after the issue")

# ---------------------------------------------------------------- 3. validity masks
cov = {}
for nm, s in sets.items():
    cov[nm] = {}
    for d, dep in enumerate(D.DEPTHS_CM):
        cov[nm][f"T{dep}"] = float(s["mT"][:, :, d].mean()); cov[nm][f"M{dep}"] = float(s["mM"][:, :, d].mean())
    cov[nm]["issue_time_T_valid_all_depths"] = float(s["T0_ok"].all(1).mean())
audit["valid_target_fraction"] = cov
raw_bad = {}
for stn in L.available_stations():
    st = D.load_arrays(stn)
    raw_bad[stn] = int((st.SM <= 0).sum())
audit["raw_moisture_nonpositive_readings_total"] = int(sum(raw_bad.values()))
audit["raw_moisture_nonpositive_top5_stations"] = dict(sorted(raw_bad.items(), key=lambda kv: -kv[1])[:5])

# ---------------------------------------------------------------- 4. original 716-event bookkeeping
inv = L.load_issue_inventory(); inv = inv[inv.split == "val"]
es = pd.DataFrame({"station": sets["eval_spell"]["station"], "issue": pd.to_datetime(sets["eval_spell"]["time"])})
key_inv = set(zip(inv.station, pd.to_datetime(inv.issue)))
key_es = set(zip(es.station, es.issue))
audit["eval_spell_vs_original_inventory"] = dict(inventory_val_issues=int(len(inv)), eval_spell_issues=int(len(es)), in_both=int(len(key_inv & key_es)),
                                                 only_in_inventory=int(len(key_inv - key_es)), only_in_eval_spell=int(len(key_es - key_inv)))
out = ROOT / "soilsens" / "results" / "forecast" / "protocol_audit.json"
json.dump(audit, open(out, "w"), indent=1)
print(json.dumps({k: audit[k] for k in ("split_boundaries", "causal_perturbation_test", "eval_spell_vs_original_inventory")}, indent=1))
