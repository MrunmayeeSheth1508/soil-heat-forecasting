def find_current_limit(model: CoupledModel, T_limit_C, prior_A, *, shape_fn=None, I_guess=400.0, tol_A=0.5,
                       tol_multiplier=0.001, horizon_h=72.0, pre_h=96.0, dt_h=1.0, verify_dt_h=0.25,
                       max_expand=8, n_bisect=24):
    """Resolve feasible AND thermally exceeded brackets at both timesteps.

    Numerical failures never establish a thermal upper bound. Values marked
    highest_feasible_tested are lower bounds, not successful maximum ratings.
    """
    started = time.time()
    out = dict(T_limit_C=T_limit_C, mode="multiplier" if shape_fn else "constant_current",
               status="solver_failure", evaluations=0, scope=COUPLED_SCOPE)
    if min(dt_h, verify_dt_h, pre_h, horizon_h, I_guess, tol_A, tol_multiplier) <= 0:
        raise ValueError("Search durations, increments, initial guess and tolerances must be positive")
    tolerance = tol_multiplier if shape_fn else tol_A
    def scale(x):
        def current(t):
            value = x * (shape_fn(t) if shape_fn else 1.0)
            if not np.isfinite(value) or value < 0:
                raise ValueError("Load shape must be finite and nonnegative")
            return value
        current.events_h = getattr(shape_fn, "events_h", ())
        return current
    cache, snapshots, warm_rows = {}, {}, {}
    try:
        for dt in dict.fromkeys([dt_h, verify_dt_h]):
            snapshots[dt], warm_rows[dt] = warm_up(model, prior_A, t0=-float(pre_h), dt_h=dt)
            initial = warm_rows[dt][-1]["T_conductor_max_C"]
            if initial > T_limit_C:
                return {**out, "status": "infeasible_initial_state_exceeds_limit", "T_conductor_at_issue_C": initial}
        out["T_conductor_at_issue_C"] = warm_rows[verify_dt_h][-1]["T_conductor_max_C"]
    except DryRangeUnsupported as e:
        return {**out, "status": "dry_range_unsupported_during_prior_load", "error": str(e)}
    except Exception as e:
        return {**out, "status": "prior_load_solver_failure", "error": repr(e),
                "note": "Numerical failure does not establish physical runaway or infeasibility."}

    def peak(x, dt):
        key = (float(x), float(dt))
        if key not in cache:
            out["evaluations"] += 1
            try:
                cache[key] = peak_for(model, snapshots[dt], scale(x), horizon_h, dt,
                                      stop_above=T_limit_C + 0.5)
            except (RuntimeError, ArithmeticError, ValueError) as e:
                cache[key] = ("dry" if isinstance(e, DryRangeUnsupported) else "fail", repr(e))
                out.setdefault("unresolved_candidates", []).append(dict(x=float(x), dt_h=dt, error=repr(e)))
        return cache[key]

    def solve_bracket(dt, guess):
        p0 = peak(0.0, dt)
        if isinstance(p0, tuple):
            return None, "dry_range_unsupported" if p0[0] == "dry" else "solver_failure"
        if p0 > T_limit_C:
            return None, "infeasible_even_without_loading"
        lo, upper, hot = 0.0, float(guess), None
        for _ in range(max_expand):
            p = peak(upper, dt)
            if isinstance(p, tuple):
                break
            if p > T_limit_C:
                hot = upper
                break
            lo, upper = upper, upper * 1.6
        else:
            out["highest_feasible_tested"] = lo
            return None, "no_upper_bracket"
        # An unresolved ceiling can be searched below, but is never a hot bound.
        for _ in range(n_bisect):
            if upper - lo <= tolerance:
                break
            mid = 0.5 * (lo + upper)
            p = peak(mid, dt)
            if isinstance(p, tuple):
                upper = mid
            elif p > T_limit_C:
                upper = hot = mid
            else:
                lo = mid
        if hot is None or hot - lo > tolerance:
            out.update(highest_feasible_tested=lo, unresolved_ceiling=upper)
            return None, "unresolved_thermal_bracket"
        points = sorted((x, v) for (x, d), v in cache.items() if d == dt and not isinstance(v, tuple) and v <= T_limit_C)
        if len(points) > 1 and np.any(np.diff([v for x, v in points]) < -0.05):
            return None, "nonmonotone_response"
        return (lo, hot), "ok"

    try:
        coarse, status = solve_bracket(dt_h, I_guess)
        if status != "ok":
            return {**out, "status": status}
        refined, status = solve_bracket(verify_dt_h, coarse[1])
        if status != "ok":
            return {**out, "status": "refined_" + status}
        candidate = refined[0]
        pk, rows = peak_for(model, snapshots[verify_dt_h], scale(candidate), horizon_h, verify_dt_h, record=True)
        if not np.isfinite(pk) or pk > T_limit_C + 1e-6:
            return {**out, "status": "refined_limit_violation", "peak_refined_C": pk}
        max_shape = max(float(shape_fn(t)) for t in np.linspace(0, horizon_h, 289)) if shape_fn else 1.0
        plus = peak(candidate + 1.0 / max(max_shape, 1e-12), verify_dt_h)
        index = int(np.argmax([r["T_conductor_max_C"] for r in rows]))
        out.update(status="ok", I_star_A=None if shape_fn else candidate,
                   multiplier=candidate if shape_fn else None, peak_C=pk, peak_refined_C=pk,
                   peak_coarse_C=peak(candidate, dt_h), min_margin_C=T_limit_C-pk,
                   t_peak_h=rows[index]["t_h"], trajectory=rows, warm_up_rows=warm_rows[verify_dt_h],
                   thermal_bracket=list(refined), coarse_thermal_bracket=list(coarse),
                   current_timestep_difference=refined[0]-coarse[0], verified_dt_h=verify_dt_h,
                   verification=dict(satisfies_limit_refined=True, resolved_thermal_upper_bracket=True,
                       plus_1_exceeds=bool(not isinstance(plus, tuple) and plus>T_limit_C),
                       peak_plus_1_C=None if isinstance(plus, tuple) else plus, refinement_shrinks=0))
    except DryRangeUnsupported as e:
        out.update(status="dry_range_unsupported", error=str(e))
    except Exception as e:
        out.update(status="solver_failure", error=repr(e))
    out["runtime_s"] = round(time.time()-started, 1)
    return out
