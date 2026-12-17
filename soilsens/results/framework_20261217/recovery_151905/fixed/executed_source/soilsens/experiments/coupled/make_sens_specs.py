"""P0.4 initial sensitivity/uncertainty specs on the 3 pilot cases (trained forecast GRUens_V3 as the baseline environment).
One factor at a time; every spec differs from the matching baseline spec in exactly one declared quantity."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
base = json.load(open(ROOT / "soilsens/results/coupled/specs_pilot.json"))
cases = sorted({(s["station"], s["issue"]) for s in base})
F = [  # name, spec fields, physics list
    ("base", {}, ("thermal_only", "liquid_vapour")),
    ("theta_x0.8", {"kw": {"scenario": {"theta_scale": 0.8}}}, ("thermal_only", "liquid_vapour")),
    ("theta_x1.2", {"kw": {"scenario": {"theta_scale": 1.2}}}, ("thermal_only", "liquid_vapour")),
    ("dT_-2", {"kw": {"scenario": {"dT": -2.0}}}, ("thermal_only", "liquid_vapour")),
    ("dT_+2", {"kw": {"scenario": {"dT": 2.0}}}, ("thermal_only", "liquid_vapour")),
    ("kscale_0.85", {"kw": {"k_scale": 0.85}}, ("thermal_only", "liquid_vapour")),
    ("kscale_1.15", {"kw": {"k_scale": 1.15}}, ("thermal_only", "liquid_vapour")),
    ("Kscale_0.1", {"kw": {"K_scale": 0.1}}, ("liquid_vapour",)),
    ("Kscale_10", {"kw": {"K_scale": 10.0}}, ("liquid_vapour",)),
    ("prior_150A", {"prior_A": 150.0}, ("thermal_only", "liquid_vapour")),
    ("prior_350A", {"prior_A": 350.0}, ("thermal_only", "liquid_vapour")),
    ("dt_0.5h", {"dt_h": 0.5}, ("thermal_only", "liquid_vapour")),
    ("mesh_refine_1.5", {"kw": {"refine": 1.5}}, ("thermal_only", "liquid_vapour")),
]
F += [(f"resid_{i}", {"residual": {"seed": 100 + i}}, ("thermal_only", "liquid_vapour")) for i in range(6)]
specs = []
for st, iss in cases:
    for name, fields, physics in F:
        for ph in physics:
            specs.append(dict(id=f"sens|{st}|{iss}|{name}|{ph}", station=st, issue=iss, mode="trained_forecast", model="GRUens_V3", physics=ph,
                              group="sens", factor=name, **fields))
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_sens.json", "w"), indent=1)
print(len(specs), "specs")
