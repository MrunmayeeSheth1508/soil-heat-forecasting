"""
Follow-up patch: raise picard default and fix trapz deprecation.
"""
from pathlib import Path

src = Path("radial_thermal_solver.py").read_text(encoding="utf-8")

# 1. Raise default picard from 6 to 20 in simulate()
old = 'def simulate(cfg, dt_s=600.0, refine=1, future_current_A=None, include_history=False, picard=6, validate=True):'
new = 'def simulate(cfg, dt_s=600.0, refine=1, future_current_A=None, include_history=False, picard=20, validate=True):'
assert old in src, "simulate signature not found"
src = src.replace(old, new, 1)

# 2. Fix np.trapz -> np.trapezoid
old2 = 'dH = float(np.trapz(Cvs, Ts)) * float(g["area"][m].sum())'
new2 = 'dH = float(np.trapezoid(Cvs, Ts)) * float(g["area"][m].sum())'
assert old2 in src, "trapz line not found"
src = src.replace(old2, new2, 1)

Path("radial_thermal_solver.py").write_text(src, encoding="utf-8")
print("Done.")
