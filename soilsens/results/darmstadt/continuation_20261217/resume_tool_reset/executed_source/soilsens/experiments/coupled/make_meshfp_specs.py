import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
base = json.load(open(ROOT / "soilsens/results/coupled/specs_pilot.json"))
cases = sorted({(s["station"], s["issue"]) for s in base})
specs = []
for st, iss in cases:
    for r in (0.75, 1.0, 1.5, 2.0, 3.0, 4.0):
        specs.append(dict(id=f"meshfp|{st}|{iss}|refine_{r}|thermal_only", station=st, issue=iss, mode="trained_forecast", model="GRUens_V3", physics="thermal_only",
                          kw={"refine": r, "footprint_correction": True}, group="meshfp"))
    for r in (1.0, 1.5, 2.0):
        specs.append(dict(id=f"meshfp|{st}|{iss}|refine_{r}|liquid_vapour", station=st, issue=iss, mode="trained_forecast", model="GRUens_V3", physics="liquid_vapour",
                          kw={"refine": r, "footprint_correction": True}, group="meshfp"))
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_meshfp.json", "w"), indent=1)
print(len(specs))
