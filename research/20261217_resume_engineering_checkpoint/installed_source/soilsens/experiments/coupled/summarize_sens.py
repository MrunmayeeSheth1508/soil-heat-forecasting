"""Summarise one-at-a-time sensitivity runs: change in I* relative to the matching baseline (same case & physics), bounded ranges only
(no probability distributions are claimed)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

prefix = Path(sys.argv[1])
d = pd.DataFrame([json.loads(l) for l in open(prefix.with_suffix(".jsonl")) if l.strip()])
parts = d["id"].str.split("|", expand=True)
d["case"] = parts[1] + " " + parts[2].str[:10]; d["factor"] = parts[3]; d["physics"] = parts[4]
base = d[d.factor == "base"].set_index(["case", "physics"])["I_star_A"].rename("I_base")
d = d.join(base, on=["case", "physics"])
d["dI_A"] = d["I_star_A"] - d["I_base"]
d["dI_pct"] = 100 * d["dI_A"] / d["I_base"]
d["family"] = d["factor"].str.replace(r"_.*", "", regex=True).replace({"theta": "initial_moisture(x0.8/x1.2)", "dT": "background_T(-2/+2 C)", "kscale": "thermal_conductivity(x0.85/x1.15)",
                                                                   "Kscale": "hydraulic_K(x0.1/x10)", "prior": "previous_load(150/350 A)", "dt": "time_step(1h->0.5h)",
                                                                   "mesh": "mesh(refine 1->1.5)", "resid": "forecast_error_trajectories(6 dev draws)"})
d.to_csv(prefix.with_name(prefix.stem + "_table.csv"), index=False, float_format="%.3f")
pd.set_option("display.width", 200)
x = d[(d.factor != "base") & d.status.str.startswith("ok")]
print(x.groupby(["family", "physics"]).agg(n=("dI_A", "size"), min_dI_A=("dI_A", "min"), max_dI_A=("dI_A", "max"), max_abs_pct=("dI_pct", lambda v: np.abs(v).max())).round(2).to_string())
print("\nstatus counts:", d.status.value_counts().to_dict())
print("failed:", d[~d.status.str.startswith("ok")][["id", "error"]].values.tolist())
# does the coupled-vs-thermal-only difference exceed the input sensitivities?
cmp = d[d.factor == "base"].pivot_table(index="case", columns="physics", values="I_star_A")
cmp["coupled_minus_thermal_A"] = cmp["liquid_vapour"] - cmp["thermal_only"]
print("\nbaseline coupled minus thermal-only I*:\n", cmp.round(2).to_string())
