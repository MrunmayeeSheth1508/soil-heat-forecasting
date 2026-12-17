"""Summarise matched assessment results: I* by environment mode (per case and physics), signed/absolute error vs the observed-future
model reference (NOT a measured ampacity), peak and margin, convergence and runtime.  Usage: python summarize_matched.py <prefix> [group]"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

prefix = Path(sys.argv[1])
rows = [json.loads(l) for l in open(prefix.with_suffix(".jsonl")) if l.strip()]
d = pd.DataFrame(rows)
d["env"] = np.where(d["mode"] == "trained_forecast", "trained:" + d["model"].fillna(""), d["mode"])
d["case"] = d["station"] + " " + d["issue"].str[:10]
key = ["case", "physics"] + (["variant"] if "variant" in d else [])
ref = d[d["mode"] == "observed_future"].set_index(key)["I_star_A"].rename("I_ref")
d = d.join(ref, on=key)
d["err_A"] = d["I_star_A"] - d["I_ref"]
d["abs_err_A"] = d["err_A"].abs()
cols = ["case", "physics", "env", "status", "I_star_A", "I_ref", "err_A", "peak_C", "min_margin_C", "evaluations", "n_unresolved", "runtime_s"]
out = prefix.with_name(prefix.stem + "_table.csv")
d[cols].sort_values(["case", "physics", "env"]).to_csv(out, index=False, float_format="%.3f")
pd.set_option("display.width", 220)
print(d[cols].sort_values(["case", "physics", "env"]).round(2).to_string(index=False))
ok = d[(d.status.str.startswith("ok")) & (d["mode"] != "observed_future")]
print("\nBy environment mode (vs observed-future model reference):")
print(ok.groupby(["physics", "env"]).agg(n=("err_A", "size"), mean_signed_A=("err_A", "mean"), mean_abs_A=("abs_err_A", "mean"), max_abs_A=("abs_err_A", "max")).round(2).to_string())
print("\nstatus counts:", d.status.value_counts().to_dict(), "| rows with unresolved candidates:", int((d.n_unresolved.fillna(0) > 0).sum()))
