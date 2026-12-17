"""Summarise the expanded matched experiments (expanded.jsonl = historical unpurged checkpoints, expanded2.jsonl = purged/corrected + persistence-moisture
controls).  Reference = the OBSERVED-FUTURE model run (a model-reference diagnostic, NOT a measured ampacity).  Positive signed error = I* higher than the
reference = the forecast environment would permit more current than the observed one would (the unsafe direction).
Writes soilsens/results/coupled/expanded_table.csv, expanded_by_env.csv, expanded_by_stratum.csv, expanded_contrasts.csv, expanded_coupling_effect.csv."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
R = ROOT / "soilsens" / "results" / "coupled"


def parse_envname(env_str: str) -> str:
    parts = str(env_str).split(":", 1)
    if len(parts) == 1 or parts[1] in ("None", "", "nan"):
        return parts[0]
    if parts[0] in ("fixed_reference", "persistence", "observed_future"):
        return parts[0]
    return parts[1]


def family(envname: str) -> str:
    b = str(envname).split("+")[0]
    if b in ("fixed_reference", "persistence", "observed_future", "None", "nan"):
        return "reference_or_baseline"
    return "purged_corrected" if b.startswith(("GRUp_", "LGBMp_")) else "unpurged_historical"


rows = []
for name in ("expanded", "expanded2"):
    f = R / f"{name}.jsonl"
    if f.exists():
        rows += [dict(json.loads(l), source=name) for l in open(f) if l.strip()]
d = pd.DataFrame(rows)
p = d["id"].str.split("|", expand=True)
d["stratum"], d["station"], d["issue"], d["env"], d["physics"] = p[1], p[2], p[3], p[4], p[5]
d["envname"] = [parse_envname(e) for e in d["env"]]
d["checkpoint_family"] = [family(m) for m in d["envname"]]
d["case"] = d["station"] + " " + d["issue"].str[:10]
# keep latest ok record if retried
d["_ok_rank"] = d.status.fillna("").str.startswith("ok").astype(int)
d = d.sort_values("_ok_rank").drop_duplicates("id", keep="last").drop(columns=["_ok_rank"]).reset_index(drop=True)

ok = d.status.fillna("").str.startswith("ok")
ref = d[d.envname == "observed_future"]
ref = ref[ref.status.fillna("").str.startswith("ok")].drop_duplicates(["case", "physics"]).set_index(["case", "physics"])["I_star_A"].rename("I_ref")
d = d.join(ref, on=["case", "physics"])
d["err_A"] = d.I_star_A - d.I_ref
d["abs_err_A"] = d.err_A.abs()
d["overestimates_gt_0p5A"] = d.err_A > 0.5
d["overestimates_gt_0A"] = d.err_A > 0.0
d.drop(columns=["tag_kw", "unresolved_errors"], errors="ignore").to_csv(R / "expanded_table.csv", index=False, float_format="%.3f")

x = d[ok & (d.envname != "observed_future") & d.I_ref.notna()].copy()
g = x.groupby(["physics", "checkpoint_family", "envname"])
by_env = g.agg(
    n=("err_A", "size"),
    mean_I_star_A=("I_star_A", "mean"),
    mean_signed_err_A=("err_A", "mean"),
    mean_abs_err_A=("abs_err_A", "mean"),
    median_abs_err_A=("abs_err_A", "median"),
    max_abs_err_A=("abs_err_A", "max"),
    max_overestimate_A=("err_A", lambda s: float(np.maximum(s.max(), 0.0))),
    frac_overestimate_gt0p5A=("overestimates_gt_0p5A", "mean"),
    frac_overestimate_gt0A=("overestimates_gt_0A", "mean"),
    mean_runtime_s=("runtime_s", "mean"),
).round(3)
by_env.to_csv(R / "expanded_by_env.csv")
print(by_env.to_string())

by_s = x.groupby(["physics", "stratum", "checkpoint_family", "envname"]).agg(
    n=("err_A", "size"),
    mean_signed_err_A=("err_A", "mean"),
    mean_abs_err_A=("abs_err_A", "mean"),
    max_abs_err_A=("abs_err_A", "max"),
    frac_overestimate_gt0p5A=("overestimates_gt_0p5A", "mean"),
).round(3)
by_s.to_csv(R / "expanded_by_stratum.csv")

print("\nstatus counts:", d.status.value_counts().to_dict(), "| non-ok count:", int((~ok).sum()))
if (~ok).any():
    print("non-ok rows:\n", d[~ok][["id", "status", "error"]].to_string(index=False))

# Paired contrasts on identical cases (positive mean_abs_err_a_minus_b_A => model b has LOWER ampacity error than model a)
CONTRAST_PAIRS = [
    ("fixed_reference", "GRUp_V3", "fixed climatology minus purged GRU V3"),
    ("fixed_reference", "GRUp_V3+PM", "fixed climatology minus purged GRU V3+PM"),
    ("persistence", "GRUp_V3", "persistence minus purged GRU V3"),
    ("persistence", "GRUp_V3+PM", "persistence minus purged GRU V3+PM"),
    ("persistence", "LGBMp_V3", "persistence minus purged LGBM V3"),
    ("LGBMp_V3", "GRUp_V3", "purged LGBM V3 minus purged GRU V3"),
    ("LGBMp_V4", "GRUp_V4", "purged LGBM V4 minus purged GRU V4"),
    ("GRUp_V3", "GRUp_V3+PM", "joint T+M minus T + persistence M (purged V3)"),
    ("GRUp_V4", "GRUp_V4+PM", "joint T+M minus T + persistence M (purged V4)"),
    ("GRUens_V3", "GRUens_V3+PM", "joint T+M minus T + persistence M (historical 3-seed ens V3)"),
    ("GRUens_V4", "GRUens_V4+PM", "joint T+M minus T + persistence M (historical 3-seed ens V4)"),
    ("GRUp_V1", "GRUp_V2", "purged V1 -> V2 (added rainfall)"),
    ("GRUp_V2", "GRUp_V3", "purged V2 -> V3 (added current moisture)"),
    ("GRUp_V3", "GRUp_V4", "purged V3 -> V4 (added moisture history)"),
    ("GRUens_V1", "GRUens_V2", "historical ens V1 -> V2 (added rainfall)"),
    ("GRUens_V2", "GRUens_V3", "historical ens V2 -> V3 (added current moisture)"),
    ("GRUens_V3", "GRUens_V4", "historical ens V3 -> V4 (added moisture history)"),
    ("GRUens_V3", "GRUp_V3", "historical 3-seed ens V3 minus purged 1-seed V3"),
    ("fixed_reference", "GRUens_V3", "fixed climatology minus historical GRUens V3"),
    ("persistence", "GRUens_V3", "persistence minus historical GRUens V3"),
]
con = []
for phys in ("liquid_vapour", "thermal_only"):
    piv = x[x.physics == phys].pivot_table(index="case", columns="envname", values="abs_err_A")
    for a, b, lab in CONTRAST_PAIRS:
        if a in piv and b in piv:
            dd = (piv[a] - piv[b]).dropna()
            if len(dd) >= 3:
                rng = np.random.default_rng(42)
                idx_arr = dd.to_numpy()
                bs = [float(idx_arr[rng.integers(0, len(idx_arr), len(idx_arr))].mean()) for _ in range(2000)]
                con.append(dict(
                    physics=phys, contrast=lab, model_a=a, model_b=b, n_cases=len(dd),
                    mean_abs_err_a_A=float(piv.loc[dd.index, a].mean()),
                    mean_abs_err_b_A=float(piv.loc[dd.index, b].mean()),
                    mean_abs_err_a_minus_b_A=float(dd.mean()),
                    median_abs_err_a_minus_b_A=float(dd.median()),
                    ci95_low=float(np.quantile(bs, 0.025)),
                    ci95_high=float(np.quantile(bs, 0.975)),
                    share_b_better=float((dd > 0).mean()),
                ))
c = pd.DataFrame(con).round(4)
c.to_csv(R / "expanded_contrasts.csv", index=False)
print("\n", c[c.physics == "liquid_vapour"].to_string(index=False))

# Coupling effect across cases: I*(liquid_vapour) - I*(thermal_only) under matched environment
ok_d = d[ok].copy()
cpiv = ok_d.pivot_table(index=["stratum", "case", "checkpoint_family", "envname"], columns="physics", values="I_star_A").dropna()
if "liquid_vapour" in cpiv and "thermal_only" in cpiv:
    cpiv["delta_coupled_minus_thermal_A"] = cpiv["liquid_vapour"] - cpiv["thermal_only"]
    cpiv.reset_index().to_csv(R / "expanded_coupling_effect.csv", index=False, float_format="%.3f")
    csum = cpiv.reset_index().groupby(["checkpoint_family", "envname"])["delta_coupled_minus_thermal_A"].agg(["count", "mean", "std", "min", "max"]).round(3)
    csum.to_csv(R / "expanded_coupling_effect_summary.csv")
    print("\nCoupling effect (liquid_vapour minus thermal_only, A):\n", csum.to_string())
