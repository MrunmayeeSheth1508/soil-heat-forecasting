"""Mesh-convergence specs (thermal-only is cheap; coupled at selected refinements) for the 3 pilot cases, persistence environment."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
base = json.load(open(ROOT / "soilsens/results/coupled/specs_pilot.json"))
cases = sorted({(s["station"], s["issue"]) for s in base})
specs = []
for st, iss in cases:
    for r in (0.75, 1.0, 1.5, 2.0, 3.0):
        specs.append(dict(id=f"mesh|{st}|{iss}|refine_{r}|thermal_only", station=st, issue=iss, mode="trained_forecast", model="GRUens_V3", physics="thermal_only", kw={"refine": r}, group="mesh"))
    for r in (1.0, 1.5, 2.0):
        specs.append(dict(id=f"mesh|{st}|{iss}|refine_{r}|liquid_vapour", station=st, issue=iss, mode="trained_forecast", model="GRUens_V3", physics="liquid_vapour", kw={"refine": r}, group="mesh"))
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_mesh.json", "w"), indent=1)
print(len(specs))
