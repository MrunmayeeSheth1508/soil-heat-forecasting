"""Resumable parallel runner for matched coupled/thermal ampacity assessments.

A *spec* is a dict: id, station, issue, mode (fixed_reference|persistence|trained_forecast|observed_future), model (forecast model id,
only used when mode == trained_forecast), kw (extra assess_coupled kwargs: physics flags, case kwargs, scenario ...), T_limit_C, prior_A, I_guess.
Results are appended to <out>.jsonl (one JSON per line, includes failures); finished ids are skipped on restart.
Usage: python run_matched.py --specs specs.json --out results/coupled/pilot --workers 4
"""
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from soilsens.src.physics.coupled import FORMULATION_VERSION

PHYSICS = {
    "thermal_only": dict(transport=False),
    "liquid": dict(transport=True, vapour=False, vapour_storage=False),
    "liquid_vapour": dict(transport=True, vapour=True, vapour_storage=True),
}


_RES = {}


def residual_pool(variant="V3", seed=20260001, *, protocol="purged", model=None):
    """Explicitly matched purged development pool; historical mixing is refused."""
    from soilsens.src.forecasting.development_residuals import development_residuals
    if seed != 20260001:
        raise ValueError("Only the saved purged single-seed model has matching residual predictions")
    selected = model or "GRUp_" + variant
    key = (selected, protocol)
    if key not in _RES:
        t, m, idx, data, metadata = development_residuals(selected, protocol=protocol, root=ROOT)
        _RES[key] = (t, m, idx, len(idx), metadata["n_target_rows"])
    return _RES[key]


class UnsupportedLoadShape(ValueError):
    pass


def load_shape(spec):
    """Explicit waveform only: historical named shapes have no stored definition."""
    if spec is None:return None
    if not isinstance(spec,dict):
        raise UnsupportedLoadShape(f"No authoritative waveform is supplied for {spec!r}; provide t_h, values_A and interpolation")
    import numpy as np
    times=np.asarray(spec["t_h"],float);values=np.asarray(spec["values_A"],float)
    kind=spec.get("interpolation","hold")
    if len(times)!=len(values) or len(times)<2 or not np.isfinite(times).all() or not np.isfinite(values).all() or np.any(np.diff(times)<=0) or np.any(values<0) or kind not in ("hold","linear"):
        raise UnsupportedLoadShape("Invalid explicit loading waveform")
    def current(t):
        if t<times[0] or t>times[-1]:raise UnsupportedLoadShape("Load shape does not cover requested horizon")
        return float(np.interp(t,times,values)) if kind=="linear" else float(values[max(0,np.searchsorted(times,t,side="right")-1)])
    current.events_h=times.tolist();current.spec=spec
    return current


def work(spec):
    import warnings
    warnings.filterwarnings("ignore")
    from soilsens.src.assessment.coupled_service import assess_coupled
    kw = dict(PHYSICS[spec.get("physics", "liquid_vapour")])
    kw.update(spec.get("kw", {}))
    t0 = time.time()
    residual_metadata = None
    try:
        env_override = None
        shape_fn=load_shape(spec.get("shape"))
        if spec.get("residual") is not None:
            import numpy as np
            from soilsens.src.forecasting.inference import forecast_issue
            from soilsens.src.physics import environment as E
            from soilsens.src.forecasting.development_residuals import development_residuals
            model = spec.get("model", "GRUp_V3")
            residual = spec["residual"]
            if residual.get("variant") and ("_" + residual["variant"]) not in model:
                raise ValueError("Requested residual variant differs from assessment model")
            rT, rM, indices, development, residual_metadata = development_residuals(
                model, protocol=residual.get("protocol", "purged"), root=ROOT)
            j = int(np.random.default_rng(residual["seed"]).integers(len(rT)))
            original = int(indices[j])
            residual_metadata = dict(residual_metadata, draw_seed=residual["seed"], pool_index=j,
                target_row=original, source_station=str(development["station"][original]),
                source_issue=str(development["time"][original]))
            env_override = E.with_residual(E.build_environment(forecast_issue(spec["station"], spec["issue"], model),
                "trained_forecast", pre_h=spec.get("pre_h", 96)), rT[j], rM[j])
            env_override.provenance["residual_source"] = residual_metadata
        o = assess_coupled(spec["station"], spec["issue"], spec["mode"], spec.get("model", "GRUens_V3"), T_limit_C=spec.get("T_limit_C", 90.0),
                           prior_A=spec.get("prior_A", 250.0), proposed_A=spec.get("prior_A", 250.0), search=True, save=False, I_guess=spec.get("I_guess", 550.0),
                           dt_h=spec.get("dt_h", 1.0), pre_h=spec.get("pre_h",96), shape_fn=shape_fn, tag=spec["id"], env_override=env_override, **kw)
        s = o.get("search", {})
        row = dict(id=spec["id"], station=spec["station"], issue=spec["issue"], mode=spec["mode"], model=spec.get("model") if spec["mode"] == "trained_forecast" else None,
                   physics=spec.get("physics", "liquid_vapour"), status=o["status"], I_star_A=o.get("I_star_A", o.get("multiplier")), peak_C=o.get("peak_C"),
                   min_margin_C=o.get("min_margin_C"), t_peak_h=o.get("t_peak_h"), evaluations=s.get("evaluations"), runtime_s=o.get("runtime_s"),
                   n_unresolved=len(s.get("unresolved_candidates", [])),
                   unresolved_min_x=(min(u["x"] for u in s["unresolved_candidates"]) if s.get("unresolved_candidates") else None),
                   unresolved_errors=sorted({u["error"][:60] for u in s.get("unresolved_candidates", [])}) or None,
                   T_cond_issue_C=s.get("T_conductor_at_issue_C"),
                   plus1_exceeds=(s.get("verification") or {}).get("plus_1_exceeds"), error=o.get("error") or s.get("error"),
                   cells=(o.get("grid") or {}).get("cells"), tag_kw=spec.get("kw"), group=spec.get("group"))
    except UnsupportedLoadShape as e:
        row=dict(id=spec["id"],status="unsupported_load_shape",error=str(e),group=spec.get("group"))
    except Exception as e:                       # keep the failure
        row = dict(id=spec["id"], status="exception", error=repr(e), runtime_s=round(time.time() - t0, 1), group=spec.get("group"))
    row["residual_provenance"]=residual_metadata
    row["physics_version"]=FORMULATION_VERSION
    return row


def check_resume_version(path):
    """Keep old results intact; require a new output path for another formulation."""
    if not path.exists():return
    for line in path.read_text(encoding="utf8").splitlines():
        if line.strip() and json.loads(line).get("physics_version")!=FORMULATION_VERSION:
            raise ValueError("Existing results use another or unrecorded physics formulation. Choose a new output path; old results are preserved.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--retry-failed", dest="retry_failed", action="store_true")
    a = ap.parse_args()
    specs = json.load(open(a.specs))
    out = Path(a.out).with_suffix(".jsonl"); out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    check_resume_version(out)
    if out.exists() and a.retry_failed:
        keep, hist = [], []
        for ln in open(out):
            if ln.strip():
                (keep if json.loads(ln)["status"] == "ok" else hist).append(ln)
        if hist:
            with open(out.with_name(out.stem + "_failed_history.jsonl"), "a") as fh:
                fh.writelines(hist)
        open(out, "w").writelines(keep)
        print(f"retry-failed: archived {len(hist)} failed rows to {out.stem}_failed_history.jsonl", flush=True)
    if out.exists():
        for ln in open(out):
            if ln.strip():
                done.add(json.loads(ln)["id"])
    todo = [s for s in specs if s["id"] not in done]
    print(f"{len(specs)} specs, {len(done)} done, {len(todo)} to run, {a.workers} workers", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex, open(out, "a") as f:
        futs = {ex.submit(work, s): s["id"] for s in todo}
        for i, fu in enumerate(as_completed(futs), 1):
            r = fu.result()
            f.write(json.dumps(r, default=str) + "\n"); f.flush()
            print(f"[{i}/{len(todo)}] {r['id']} {r['status']} I*={r.get('I_star_A')} {r.get('runtime_s')}s (elapsed {time.time()-t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
