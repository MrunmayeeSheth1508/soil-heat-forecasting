"""Compare mesh dependence of I* with and without the cable-footprint area correction, and check whether the coupled-minus-thermal effect persists."""
import json
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[3] / "soilsens" / "results" / "coupled"


def load(name, label):
    d = pd.DataFrame([json.loads(l) for l in open(R / f"{name}.jsonl") if l.strip()])
    p = d["id"].str.split("|", expand=True)
    return pd.DataFrame(dict(case=p[1].str[:12], refine=p[3].str.replace("refine_", "").astype(float), physics=p[4], I=d.I_star_A, variant=label))


a = pd.concat([load("mesh", "footprint_correction OFF"), load("meshfp", "footprint_correction ON")])
t = a.pivot_table(index=["variant", "case", "physics"], columns="refine", values="I").round(2)
t.to_csv(R / "mesh_footprint_comparison.csv")
print(t.to_string())
common = [1.0, 1.5, 2.0]
rows = []
for (v, c, ph), r in a.groupby(["variant", "case", "physics"]):
    x = r.set_index("refine").I
    rows.append(dict(variant=v, case=c, physics=ph, spread_A_refine_1_to_2=x.loc[common].max() - x.loc[common].min(), spread_A_all=x.max() - x.min()))
s = pd.DataFrame(rows)
print(s.round(2).to_string(index=False))
print(s.groupby(["variant", "physics"])[["spread_A_refine_1_to_2", "spread_A_all"]].mean().round(2))
eff = a[a.refine.isin(common)].pivot_table(index=["variant", "case", "refine"], columns="physics", values="I")
eff["coupled_minus_thermal_A"] = eff["liquid_vapour"] - eff["thermal_only"]
eff.round(2).to_csv(R / "coupling_effect_vs_mesh.csv")
print(eff.round(2).to_string())
