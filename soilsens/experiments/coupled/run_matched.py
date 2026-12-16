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

PHYSICS = {
    "thermal_only": dict(transport=False),
    "liquid": dict(transport=True, vapour=False, vapour_storage=False),
    "liquid_vapour": dict(transport=True, vapour=True, vapour_storage=True),
}


def work(spec):
    import warnings
    warnings.filterwarnings("ignore")
    from soilsens.src.assessment.coupled_service import assess_coupled
    kw = dict(PHYSICS[spec.get("physics", "liquid_vapour")])
    kw.update(spec.get("kw", {}))
    t0 = time.time()
    try:
        o = assess_coupled(spec["station"], spec["issue"], spec["mode"], spec.get("model", "GRUens_V3"), T_limit_C=spec.get("T_limit_C", 90.0),
                           prior_A=spec.get("prior_A", 250.0), proposed_A=spec.get("prior_A", 250.0), search=True, save=False, I_guess=spec.get("I_guess", 550.0),
                           dt_h=spec.get("dt_h", 1.0), tag=spec["id"], **kw)
        s = o.get("search", {})
        row = dict(id=spec["id"], station=spec["station"], issue=spec["issue"], mode=spec["mode"], model=spec.get("model") if spec["mode"] == "trained_forecast" else None,
                   physics=spec.get("physics", "liquid_vapour"), status=o["status"], I_star_A=o.get("I_star_A", o.get("multiplier")), peak_C=o.get("peak_C"),
                   min_margin_C=o.get("min_margin_C"), t_peak_h=o.get("t_peak_h"), evaluations=s.get("evaluations"), runtime_s=o.get("runtime_s"),
                   n_unresolved=len(s.get("unresolved_candidates", [])), T_cond_issue_C=s.get("T_conductor_at_issue_C"),
                   plus1_exceeds=(s.get("verification") or {}).get("plus_1_exceeds"), error=o.get("error") or s.get("error"),
                   cells=(o.get("grid") or {}).get("cells"), tag_kw=spec.get("kw"), group=spec.get("group"))
    except Exception as e:                       # keep the failure
        row = dict(id=spec["id"], status="exception", error=repr(e), runtime_s=round(time.time() - t0, 1), group=spec.get("group"))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    specs = json.load(open(a.specs))
    out = Path(a.out).with_suffix(".jsonl"); out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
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
