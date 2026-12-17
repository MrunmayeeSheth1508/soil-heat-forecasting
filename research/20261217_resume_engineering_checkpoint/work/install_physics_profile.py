from pathlib import Path
import shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');w=Path(__file__).parent;b=r/'soilsens/results/darmstadt/continuation_20261217'
shutil.copy2(w/'physics_profiles.py',r/'soilsens/src/assessment/physics_profiles.py')
shutil.copy2(w/'test_physics_profiles.py',r/'soilsens/tests/test_physics_profiles.py')
p=r/'soilsens/src/assessment/coupled_service.py';d=b/'source_snapshots/before_named_profile/coupled_service.py';d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
s=p.read_text(encoding='utf8')
s=s.replace('env_override=None, tag="", search_checkpoint_dir=None,', 'env_override=None, tag="", physics_profile=None, search_checkpoint_dir=None,')
needle='    t0 = time.time()\n    case_kw ='
replacement='''    t0 = time.time()
    profile_metadata=None
    if physics_profile is not None:
        from .physics_profiles import resolve_physics_profile
        kw,profile_metadata=resolve_physics_profile(physics_profile,kw)
    case_kw ='''
assert needle in s;s=s.replace(needle,replacement)
s=s.replace('    try:\n        if env_override is not None:', '    if profile_metadata is not None:out["physical_profile"]=profile_metadata\n    try:\n        if env_override is not None:')
s=s.replace('        out["hydraulic_assumptions"] =', '''        active_hydraulic_names=sorted(set(mdl.hy.mat_names[mdl.hy.active].tolist()))
        out["active_hydraulic_materials"]=active_hydraulic_names
        out["unused_hydraulic_descriptors"]=sorted(set(mdl.hmat)-set(active_hydraulic_names))
        if profile_metadata is not None and active_hydraulic_names!=["sand"]:raise ValueError("Sand profile has a non-sand active hydraulic material")
        out["hydraulic_assumptions"] =''')
p.write_text(s,encoding='utf8')
p=r/'soilsens/src/physics/surface.py';d=b/'source_snapshots/before_named_profile/surface.py';shutil.copy2(p,d)
s=p.read_text(encoding='utf8').replace('Potential evaporation E_pot is a DECLARED input (default 0): the compact USCRN export holds no radiation/humidity/wind, so atmospheric demand\nis unavailable and must not be invented.', 'Potential evaporation E_pot is a DECLARED input (default 0). Historical solar radiation and humidity are available in the22-column USCRN archive,\nbut this assessment has no future atmospheric-demand/weather forecast product. An evaporation forecast must not be invented from future observations.')
p.write_text(s,encoding='utf8')
# Fix prospective metadata only; preserve original completed records untouched.
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';d=b/'source_snapshots/issue_water_v4/electrical_correction_screen.py';d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
s=p.read_text(encoding='utf8').replace('Single issue-time VWC target; uniform prehistory theta offset within physical limits and +/-0.03 fraction scenario bounds. Bounds are a sensitivity envelope, not a Gaussian sensor error or inferred true prehistory. No sheath or future target used.', 'Single issue-time VWC target; uniform prehistory theta descriptor. The explicit initial_bounds_policy and initial_state_trials define the interval. No sheath or future target used; no Gaussian sensor-error distribution or true prehistory is inferred.')
p.write_text(s,encoding='utf8')
# Nominal latest-model runners use the same recipe. Deliberate physical
# perturbations retain explicit options and their separate scenario labels.
for name in ['corrected_engineering.py','engineering_extensions.py','fixed_load_comparison.py']:
 p=r/'soilsens/experiments/coupled'/name;dest=b/'source_snapshots/before_named_profile'/name;shutil.copy2(p,dest)
 s=p.read_text(encoding='utf8')
 if name=='corrected_engineering.py':
  s=s.replace("            if scenario:\n", "            if variant=='corr' and a.angular is not None and a.angular>=8 and a.liquid_face=='integral':kw['physics_profile']='sand_study_angular_integral_v1'\n            if scenario:\n")
 elif name=='engineering_extensions.py':
  s=s.replace("columns=dict(t_h=env.t_h", "if a.case not in ['balanced','kminus15','kplus15']:kw['physics_profile']='sand_study_angular_integral_v1'\ncolumns=dict(t_h=env.t_h")
 else:
  s=s.replace(" result=S.assess_coupled", " if variant=='angular_integral':kw['physics_profile']='sand_study_angular_integral_v1'\n result=S.assess_coupled")
 p.write_text(s,encoding='utf8')
print('Installed explicit sand-only study profile; legacy defaults preserved')
