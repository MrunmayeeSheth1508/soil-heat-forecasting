"""One-at-a-time Darmstadt MF_III sensitivity studies (each variant changes exactly ONE declared assumption relative to the base).
Writes soilsens/results/darmstadt/mf_iii_summary_<tag>.csv per variant and a combined mf_iii_sensitivity.csv. Resumable."""
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "soilsens" / "results" / "darmstadt"
PY = sys.executable
SCRIPT = str(ROOT / "soilsens/experiments/darmstadt/mf_iii_coupled.py")
TH = "thermal_only"
VARIANTS = [
    # name, extra args, modes
    ("base2", [], "thermal_only,liquid,liquid_vapour"),           # base re-run on the FINAL hydraulic tables (isotonic capacity bound)
    ("gap_0p03", ["--set", "CLEAR_GAP=0.03"], TH), ("gap_0p15", ["--set", "CLEAR_GAP=0.15"], TH),
    ("depth_0p55", ["--set", "AXIS_DEPTH=0.55"], TH), ("depth_0p70", ["--set", "AXIS_DEPTH=0.70"], TH),
    ("warm_24", ["--set", "WARM_H=24"], TH), ("warm_288", ["--set", "WARM_H=288"], TH),
    ("domain_4p5", ["--set", "DOMAIN_H=4.5"], TH), ("section_2p0", ["--set", "SECTION_W=2.0"], TH), ("section_6p0", ["--set", "SECTION_W=6.0"], TH),
    ("bed_1p5", ["--set", "BED_H=1.5"], TH),
    ("mesh_fine", ["--hfine", "0.003"], TH), ("mesh_coarse", ["--hfine", "0.012"], TH),
    ("dt_0p125", ["--dt", "0.125"], TH), ("dt_0p5", ["--dt", "0.5"], TH),
    ("theta_near", ["--theta-init", "near"], "thermal_only,liquid_vapour"),
]
for name, extra, modes in VARIANTS:
    f = OUT / f"mf_iii_summary_{name}.csv"
    if f.exists() and len(pd.read_csv(f)) >= 3 * len(modes.split(",")):
        print("skip", name, flush=True); continue
    print("run", name, flush=True)
    subprocess.run([PY, "-W", "ignore", SCRIPT, "--tag", name, "--modes", modes] + extra, check=False)
parts = []
for name, _, _ in VARIANTS:
    f = OUT / f"mf_iii_summary_{name}.csv"
    if f.exists():
        parts.append(pd.read_csv(f).assign(variant=name))
allv = pd.concat(parts, ignore_index=True)
allv.to_csv(OUT / "mf_iii_sensitivity.csv", index=False)
base = allv[(allv.variant == "base2")].set_index(["bed", "mode"])["sheath_MAE_C"]
t = allv[allv["mode"] == "thermal_only"].copy()
t["d_MAE_vs_base_C"] = [r.sheath_MAE_C - base.get((r.bed, r["mode"] if False else r.mode), float("nan")) for r in t.itertuples()]
print(t.pivot_table(index="variant", columns="bed", values="sheath_MAE_C").round(2).to_string())
print("DONE")
