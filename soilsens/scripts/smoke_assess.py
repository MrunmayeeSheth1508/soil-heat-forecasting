import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pandas as pd
from soilsens.src.data.loader import load_issue_inventory
from soilsens.src.assessment import service as S

inv = load_issue_inventory()
v = inv[(inv.split == "val") & inv.init_ok & inv.past_ok & inv.out20_ok & inv.out50_ok & (inv.station == "NE_Lincoln_8_ENE")]
row = v.iloc[0]
print("issue:", row.station, row.issue)
for mode in ("fixed_reference", "persistence", "trained_forecast", "observed_future"):
    r = S.assess(row.station, row.issue, mode, model="GRU_V3")
    print(mode, r["status"], "I*=", r.get("I_star_A"), "peak", r.get("limit_peak_C"), "verif", r.get("verification"), r["runtime_s"], "s")
