from pathlib import Path
import shutil

r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=r/'soilsens/experiments/coupled/run_matched.py'
dest=r/'soilsens/results/darmstadt/continuation_20261217/source_snapshots/before_uncertainty_fix/run_matched.py'
dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text()
start=s.index('def residual_pool(');end=s.index('\n\nclass UnsupportedLoadShape',start)
s=s[:start]+'''def residual_pool(variant="V3", seed=20260001, *, protocol="purged", model=None):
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
'''+s[end:]
s=s.replace('    t0 = time.time()\n    try:', '    t0 = time.time()\n    residual_metadata = None\n    try:')
old='''            rT, rM, _, _, _ = residual_pool()
            j = int(np.random.default_rng(spec["residual"]["seed"]).integers(len(rT)))
            env_override = E.with_residual(E.build_environment(forecast_issue(spec["station"], spec["issue"], spec.get("model", "GRUens_V3")), "trained_forecast"), rT[j], rM[j])'''
new='''            from soilsens.src.forecasting.development_residuals import development_residuals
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
            env_override.provenance["residual_source"] = residual_metadata'''
assert old in s;s=s.replace(old,new)
s=s.replace('    row["physics_version"]=FORMULATION_VERSION', '    row["residual_provenance"]=residual_metadata\n    row["physics_version"]=FORMULATION_VERSION')
p.write_text(s)
