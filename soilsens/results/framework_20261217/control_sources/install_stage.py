from pathlib import Path
import shutil

R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
W=Path(__file__).parent
for name in ['verified_training.py','framework_audit.py']:
    source=W/name
    if source.exists():shutil.copy2(source,R/'soilsens/scripts'/name)

# Explicit scaler identity. Existing scaler objects are numerically identical,
# but using the right path prevents future model/scaler mixtures.
p=R/'soilsens/src/forecasting/inference.py'
s=p.read_text(encoding='utf8')
s=s.replace('def _scaler() -> D.Scaler:', 'def _scaler(purged=False) -> D.Scaler:')
s=s.replace('    if "sc" not in _cache:\n        _cache["sc"] = pickle.load(open(MODELS / "cache" / "scaler.pkl", "rb"))\n    return _cache["sc"]', '    key="sc_purged" if purged else "sc"\n    if key not in _cache:\n        _cache[key] = pickle.load(open(MODELS / ("cache_purged" if purged else "cache") / "scaler.pkl", "rb"))\n    return _cache[key]')
s=s.replace('    sc = _scaler()\n', '    sc = _scaler(purged=checkpoint_family(model)=="purged_corrected")\n')
p.write_text(s,encoding='utf8')

p=R/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py'
s=p.read_text(encoding='utf8')
if 'h_max_y_m' not in s:
    s=s.replace('    hf, hm = cs["h_fine_m"] / refine, cs["h_max_m"]', '    hf, hm = cs["h_fine_m"] / refine, cs["h_max_m"]\n    hmy = float(cs.get("h_max_y_m", hm))\n    if not np.isfinite(hmy) or hmy <= 0:\n        raise R.ConfigError("h_max_y_m must be positive and finite")')
    s=s.replace('ye = graded_edges(0.0, H, fine_y, hf, hm)', 'ye = graded_edges(0.0, H, fine_y, hf, hmy)')
p.write_text(s,encoding='utf8')
p=R/'soilsens/experiments/darmstadt/electrical_correction_screen.py'
s=p.read_text(encoding='utf8')
if "--h-max-y" not in s:
    s=s.replace("p=argparse.ArgumentParser();", "p=argparse.ArgumentParser();p.add_argument('--h-max-y',type=float);")
    s=s.replace(" cfg0['loading']['previous']", " if a.h_max_y is not None:cfg0['domain']['cross_section']['h_max_y_m']=a.h_max_y\n cfg0['loading']['previous']")
    s=s.replace("h_fine_m=a.h_fine,initial_field_provenance", "h_fine_m=a.h_fine,h_max_y_m=a.h_max_y,initial_field_provenance")
p.write_text(s,encoding='utf8')
p=R/'soilsens/experiments/darmstadt/pairwise_convergence.py'
s=p.read_text(encoding='utf8')
if "'16s_1mm_05h':" not in s:
    s=s.replace("paths={", "paths={\n '16s_1mm_05h':b/'continued_sand_angular16_h1/cass_cond_gain7_integral.csv',")
    s=s.replace("pairs=[", "pairs=[('mesh','16s_2mm_05h','16s_1mm_05h'),('sectors','16s_1mm_05h','32s_1mm_05h'),")
p.write_text(s,encoding='utf8')
print('Installed framework-stage sources and optional vertical mesh cap')
