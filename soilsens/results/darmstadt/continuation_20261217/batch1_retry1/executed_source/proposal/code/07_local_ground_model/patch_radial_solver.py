"""
Patch radial_thermal_solver.py with all corrections from review:

1. Docstring: clarify background/local rule, R_far approximation, energy-balance caveat
2. simulate(): warn + raise if Picard does not converge; check enthalpy-based stored energy
3. steady_state(): raise if Picard does not converge
4. max_constant_current(): stop + return failure dict if monotonicity check fails
"""
from pathlib import Path
import re

src = Path("radial_thermal_solver.py").read_text(encoding="utf-8")

# ---- 1. Replace the module docstring ----------------------------------------
OLD_DOC = '''\"""
radial_thermal_solver.py - transient multilayer-cylinder cable-ground model (single long cable).

THE SINGLE-CABLE RADIAL FOUNDATION.  It is NOT yet a representation of the ground surface, rectangular trenches, trefoil
geometry or neighbouring circuits; configurations needing those are refused (use the planned cross_section_2d solver).

Model (per metre of cable, axisymmetric):
    C_v(r,t) dT/dt = (1/r) d/dr ( r k(r,t) dT/dr ) + q_v(r,t)
Regions, from the axis outwards (each its own material, its own heat capacity, its own temperature):
    conductor -> insulation/shield/jacket (cable layers) -> [duct interior -> duct wall] -> BACKFILL -> NEARBY NATIVE SOIL -> far boundary
The BACKGROUND (undisturbed) temperature is applied ONLY at the far boundary r = R_far (Dirichlet, time dependent). It is never
applied at the cable surface and never overwrites any local cell. Backfill and native cells keep their own temperatures; their
moisture is a LOCAL state (scenario or measured), not the background moisture.

Numerics: finite volume, log-spaced cells, node at the geometric centre of a cell, conductance between neighbouring nodes
    G = 2*pi / ( ln(r_face/r_i)/k_i + ln(r_j/r_face)/k_j )
so the interface carries the same heat flow from both sides (flux continuity) and temperature is continuous there.
Backward-Euler in time with Picard iteration for the temperature-dependent conductor loss. The discrete energy balance
(stored energy + heat leaving the far boundary = heat generated) is exact by construction and is reported as a residual.

What this model does NOT do (kept explicit):
  * no moisture transport: moisture values are labelled scenarios; NO dry-out time or thermal-runaway output is produced
  * no ground surface / air coupling, no neighbouring cables, no trench shape (radial far radius stands in for them)
  * conductor-loss only unless the config gives a screen-loss factor and dielectric loss
  * bulk volumetric heat capacity of porous materials = rho_dry*c_solid(T) + theta*rho_w*c_w (grain-density based
    \'volumetric\' values from the source tables are NOT used)

Run self-tests:  python -m pytest code/07_local_ground_model -q     (from proposal/)
\"""'''

NEW_DOC = '''\"""
radial_thermal_solver.py - transient multilayer-cylinder cable-ground model (single long cable).

THE SINGLE-CABLE RADIAL FOUNDATION.  It is NOT yet a representation of the ground surface, rectangular trenches, trefoil
geometry or neighbouring circuits; configurations needing those are refused (use the planned cross_section_2d solver).

Model (per metre of cable, axisymmetric):
    C_v(r,t) dT/dt = (1/r) d/dr ( r k(r,t) dT/dr ) + q_v(r,t)
Regions, from the axis outwards (each its own material, its own heat capacity, its own temperature):
    conductor -> insulation/shield/jacket (cable layers) -> [duct interior -> duct wall] -> BACKFILL -> NEARBY NATIVE SOIL -> far boundary

Background and local-state rules
---------------------------------
Background (undisturbed environment) temperature is applied ONLY at the far boundary r = R_far (Dirichlet, time-varying).
It never directly overwrites a local cell.  Local moisture is currently a FIXED prescribed scenario; local temperature
evolves through heat conduction.  In the intended final coupling, background conditions influence local states through heat
and water transport -- not by overwriting them.  That transport is not yet implemented; the current stage is thermal-only.

R_far is a steady-resistance approximation
-------------------------------------------
Setting R_far to any finite radius approximates a particular steady-state radial thermal resistance and places a Dirichlet
condition at that circle.  This does NOT establish the correct transient far-field behaviour, make the circular boundary
equivalent to the actual ground surface, or guarantee that cable heating is negligible at that radius.  The 2D
cross-section solver handles the actual geometry (rectangular trench, ground surface, mutual cable heating).

Numerics: finite volume, log-spaced cells, node at the geometric centre of a cell, conductance between neighbouring nodes
    G = 2*pi / ( ln(r_face/r_i)/k_i + ln(r_j/r_face)/k_j )
so the interface carries the same heat flow from both sides (flux continuity) and temperature is continuous there.
Backward-Euler in time with Picard iteration for the temperature-dependent conductor loss. The discrete energy balance
(stored energy + heat leaving the far boundary = heat generated) is exact by construction and reported as a residual.
Small residuals establish discrete conservation; they do not exclude mesh errors, incorrect boundaries, source placement or
geometry errors.  Accuracy under mesh and time-step refinement should be verified separately.

What this model does NOT do (kept explicit):
  * no moisture transport: moisture values are labelled scenarios; NO dry-out time or thermal-runaway output is produced
  * no ground surface / air coupling, no neighbouring cables, no trench shape (radial far radius stands in for them)
  * conductor-loss only unless the config gives a screen-loss factor and dielectric loss
  * bulk volumetric heat capacity of porous materials = rho_dry*c_solid(T) + theta*rho_w*c_w (grain-density based
    \'volumetric\' values from the source tables are NOT used)

Run self-tests:  python -m pytest code/07_local_ground_model -q     (from proposal/)
\"""'''

assert OLD_DOC in src, "OLD_DOC not found -- check whitespace"
src = src.replace(OLD_DOC, NEW_DOC, 1)

# ---- 2. simulate(): add non-convergence warning after Picard loop ----------
# Replace the done/break block to also emit a warning when not converged
OLD_PICARD = """        for _ in range(picard):
            Tc = float((Tn[cond] * w_c).sum())
            S, qtot = source_vector(g, I, Tc, cfg)
            ab = np.zeros((3, N)); ab[1] = C / dt_s + Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
            rhs = C / dt_s * T + S
            rhs[-1] += g["Gb"] * Tbg_new
            Tnew = solve_banded((1, 1), ab, rhs)
            done = np.max(np.abs(Tnew - Tn)) < 1e-9
            Tn = Tnew
            if done:
                break"""

NEW_PICARD = """        converged = False
        for _pic in range(picard):
            Tc = float((Tn[cond] * w_c).sum())
            S, qtot = source_vector(g, I, Tc, cfg)
            ab = np.zeros((3, N)); ab[1] = C / dt_s + Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
            rhs = C / dt_s * T + S
            rhs[-1] += g["Gb"] * Tbg_new
            Tnew = solve_banded((1, 1), ab, rhs)
            converged = np.max(np.abs(Tnew - Tn)) < 1e-9
            Tn = Tnew
            if converged:
                break
        if not converged:
            raise ConfigError(
                f"Picard iteration did not converge at t={t_new:.4f} h (I={I:.1f} A) after {picard} iterations; "
                "increase picard= or reduce dt_s")"""

assert OLD_PICARD in src, "OLD_PICARD not found"
src = src.replace(OLD_PICARD, NEW_PICARD, 1)

# ---- 3. simulate(): enthalpy-based stored-energy check ---------------------
# After the energy balance residual line, add an enthalpy cross-check in attrs
OLD_ATTRS = """    df.attrs.update(dict(
        case_id=cfg["case_id"], warnings=warnings, solver="radial_single_cable (thermal only)",
        moisture="scenario/measured local states; moisture transport NOT implemented; no dry-out time is computed","""

NEW_ATTRS = """    # Enthalpy cross-check: compare stored_dE_total against integral of Cv*dT for each region.
    # Because Cv depends on T, the discrete dE accumulation (Cv evaluated at t_old) differs from
    # the material enthalpy change int_{T_init}^{T_final} Cv(T) dT.  Compute the latter from the
    # final temperature profile and the initial temperature stored in local_state, and report the
    # fractional difference.  A large value flags temperature-dependent Cv effects that the linear
    # approximation misses; it is informational, not a failure criterion.
    enthalpy_check = {}
    if gen_a0 is not None and len(df) > 0:
        mats_cfg = cfg["materials"]
        ls_cfg = cfg["local_state"]
        for ri, R in enumerate(g["regions"]):
            m = g["rid"] == ri
            T_init = float(val(ls_cfg["backfill"]["T_initial_C"]) if R["kind"] == "backfill"
                           else val(ls_cfg["native_near"]["T_initial_C"]) if R["kind"] == "native"
                           else _series_lin(t_grid[0], cfg["background"]["temperature"]))
            T_final_col = f"T_{R['name']}_C"
            if T_final_col in df.columns:
                T_final = float(df[T_final_col].iloc[-1])
                mat = mats_cfg[R["mat"]]
                # integrate Cv(T) dT using trapezoidal rule over 10 temperature points
                Ts = np.linspace(T_init, T_final, 10)
                Cvs = np.array([heat_capacity(mat, R["theta"], float(tt)) for tt in Ts])
                dH = float(np.trapz(Cvs, Ts)) * float(g["area"][m].sum())
                enthalpy_check[R["name"]] = dict(dH_J_per_m=dH,
                                                  stored_dE_J_per_m=stored_reg_cum[ri],
                                                  frac_diff=(dH - stored_reg_cum[ri]) / max(abs(dH), 1e-12))
    df.attrs.update(dict(
        case_id=cfg["case_id"], warnings=warnings, solver="radial_single_cable (thermal only)",
        moisture="scenario/measured local states; moisture transport NOT implemented; no dry-out time is computed","""

assert OLD_ATTRS in src, "OLD_ATTRS not found"
src = src.replace(OLD_ATTRS, NEW_ATTRS, 1)

# Insert enthalpy_check into the attrs dict
OLD_HIST = '        history_hours=hist_len))'
NEW_HIST = '        history_hours=hist_len, enthalpy_check=enthalpy_check))'
assert OLD_HIST in src, "OLD_HIST not found"
src = src.replace(OLD_HIST, NEW_HIST, 1)

# ---- 4. steady_state(): raise if Picard does not converge ------------------
OLD_STEADY = """    for _ in range(picard):
        Tc = float((Tn[cond] * w_c).sum())
        S, q = source_vector(g, current_A, Tc, cfg)
        ab = np.zeros((3, N))
        Gl = np.r_[0.0, g["G"]]; Gr = np.r_[g["G"], g["Gb"]]
        ab[1] = Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
        rhs = S.copy(); rhs[-1] += g["Gb"] * T_background_C
        Tnew = solve_banded((1, 1), ab, rhs)
        if np.max(np.abs(Tnew - Tn)) < 1e-10:
            Tn = Tnew; break
        Tn = Tnew
    return Tn, g, q"""

NEW_STEADY = """    converged_ss = False
    for _p in range(picard):
        Tc = float((Tn[cond] * w_c).sum())
        S, q = source_vector(g, current_A, Tc, cfg)
        ab = np.zeros((3, N))
        Gl = np.r_[0.0, g["G"]]; Gr = np.r_[g["G"], g["Gb"]]
        ab[1] = Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
        rhs = S.copy(); rhs[-1] += g["Gb"] * T_background_C
        Tnew = solve_banded((1, 1), ab, rhs)
        if np.max(np.abs(Tnew - Tn)) < 1e-10:
            Tn = Tnew; converged_ss = True; break
        Tn = Tnew
    if not converged_ss:
        raise ConfigError(
            f"steady_state Picard did not converge after {picard} iterations "
            f"(I={current_A:.1f} A, Tbg={T_background_C:.1f} C); increase picard=")
    return Tn, g, q"""

assert OLD_STEADY in src, "OLD_STEADY not found"
src = src.replace(OLD_STEADY, NEW_STEADY, 1)

# ---- 5. max_constant_current(): stop if monotonicity fails -----------------
OLD_MONO = """    mono = True
    if monotone_check:
        pts = np.linspace(I_lo, I_hi, 6)
        pk = [peak_conductor_temperature(cfg, i, dt_s, refine)[0] for i in pts]
        mono = bool(np.all(np.diff(pk) >= -1e-9))      # non-decreasing: below the previous load the window peak is the initial state (flat)
    lo, hi = I_lo, I_hi"""

NEW_MONO = """    mono = True
    if monotone_check:
        pts = np.linspace(I_lo, I_hi, 6)
        pk = [peak_conductor_temperature(cfg, i, dt_s, refine)[0] for i in pts]
        mono = bool(np.all(np.diff(pk) >= -1e-9))      # non-decreasing: below the previous load the window peak is the initial state (flat)
        if not mono:
            return dict(feasible=None, I_star_A=None, peak_C=None, monotone_ok=False,
                        note="monotonicity check failed: peak conductor temperature does not increase with current; "
                             "the loading history or the starting state is inconsistent with a simple rating search; "
                             "inspect the time series before trusting any result")
    lo, hi = I_lo, I_hi"""

assert OLD_MONO in src, "OLD_MONO not found"
src = src.replace(OLD_MONO, NEW_MONO, 1)

Path("radial_thermal_solver.py").write_text(src, encoding="utf-8")
print("All patches applied.")
