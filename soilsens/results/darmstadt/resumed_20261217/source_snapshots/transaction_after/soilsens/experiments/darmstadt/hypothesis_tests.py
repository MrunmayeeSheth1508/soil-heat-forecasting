"""Targeted hypothesis tests for the Darmstadt MF_III temperature deficit (thermal-only model, one parameter per hypothesis).

Protocol (no tuning to hide errors): each hypothesis has ONE free parameter. It is selected ONLY by sheath MAE on the CALIBRATION window
(hours 24-336); the VALIDATION window (336-648 h, never used for selection) then scores it. Silt, sand and loam are fitted independently and
the fitted values are compared for physical plausibility (a mechanism that is real should give a plausible, bed-consistent parameter).
Hypotheses: H1 cable-surface contact resistance (K m/W); H2 loss multiplier (heat generation beyond conductor I^2R: screen/armour/dielectric
losses are not in the base model); H3 dry crust: conductivity multiplier within 5 cm of the cables.
Output: soilsens/results/darmstadt/hypothesis_grid.csv and hypothesis_summary.csv"""
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "soilsens" / "experiments" / "darmstadt"))
GRID = {"H1_contact_R_Km_per_W": ("CONTACT_R", [0.0, 0.05, 0.1, 0.2, 0.4, 0.8, 1.6]),
        "H2_loss_multiplier": ("LOSS_MULT", [1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0]),
        "H3_dry_crust_k_multiplier_5cm": ("DRY_MULT", [1.0, 0.7, 0.5, 0.35, 0.25, 0.15, 0.08])}


def work(task):
    import mf_iii_coupled as M
    bed, hyp, key, val = task
    M.CONTACT_R, M.LOSS_MULT, M.DRY_MULT = 0.0, 1.0, 1.0          # worker processes are reused: reset EVERY hypothesis parameter first
    setattr(M, key, val)
    s = M.run_one(bed, "thermal_only", 648.0, 0.25, 0.006, "hyp")
    return dict(bed=bed, hypothesis=hyp, param=key, value=val, MAE_all=s.get("sheath_MAE_C"), MAE_cal=s.get("sheath_MAE_cal_C"), bias_cal=s.get("sheath_bias_cal_C"),
                MAE_val=s.get("sheath_MAE_val_C"), bias_val=s.get("sheath_bias_val_C"), status=s["status"])


if __name__ == "__main__":
    tasks = [(b, h, k, v) for b in ("sand", "silt", "loam") for h, (k, vs) in GRID.items() for v in vs]
    with Pool(6) as p:
        res = p.map(work, tasks)
    g = pd.DataFrame(res)
    out = ROOT / "soilsens" / "results" / "darmstadt"
    g.to_csv(out / "hypothesis_grid.csv", index=False, float_format="%.4f")
    best = g.loc[g.groupby(["bed", "hypothesis"]).MAE_cal.idxmin()].copy()
    base = g[(g.hypothesis == "H1_contact_R_Km_per_W") & (g.value == 0)].set_index("bed")
    best["MAE_cal_base"] = best.bed.map(base.MAE_cal); best["MAE_val_base"] = best.bed.map(base.MAE_val)
    best.to_csv(out / "hypothesis_summary.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 220)
    print(best[["bed", "hypothesis", "value", "MAE_cal_base", "MAE_cal", "MAE_val_base", "MAE_val", "bias_val"]].round(2).to_string(index=False))
