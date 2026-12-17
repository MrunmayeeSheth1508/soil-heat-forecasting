from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
(R/'soilsens/src/physics/loading.py').write_bytes((W/'final_loading.py').read_bytes())
(R/'soilsens/src/assessment/final_design.py').write_bytes((W/'final_design_api.py').read_bytes())
p=R/'soilsens/src/assessment/physics_profiles.py';s=p.read_text();needle='def resolve_physics_profile(name,overrides):';assert s.count(needle)==1
s=s.replace(needle,(W/'final_profile_extension.py').read_text()+'\n\n'+needle)
s=s.replace("    if name!=PROFILE_NAME:raise ValueError('Unknown physical study profile: '+str(name))\n    options=dict(_OPTIONS)","    if name!=PROFILE_NAME and name not in _FINAL_PROFILES:raise ValueError('Unknown physical study profile: '+str(name))\n    base=_OPTIONS if name==PROFILE_NAME else _FINAL_PROFILES[name]\n    options=dict(base)")
s=s.replace("0<float(value)<=.004","0<float(value)<=base['h_fine_m']").replace("value<8","value<base['angular_sectors']")
needle="        elif key in options and value!=options[key]:";assert s.count(needle)==1
s=s.replace(needle,"        elif key=='h_max_y_m' and key in base:\n            if not 0<float(value)<=base[key]:raise ValueError('Surface vertical spacing must meet the selected profile cap')\n"+needle)
s=s.replace("metadata=dict(name=name,definition_sha256=_SOURCE_SHA256,","metadata=dict(name=name,definition_sha256=_SOURCE_SHA256,resolved_options=dict(options),design_version=FINAL_PROFILE_VERSION if name in _FINAL_PROFILES else 'legacy_study_v1',")
p.write_text(s)
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
old='search_checkpoint_dir=None, I_guess=500.0, dt_h=1.0, pre_h=PRE_H, horizon_h=HORIZON_H, **kw):';assert s.count(old)==1
s=s.replace(old,'search_checkpoint_dir=None, I_guess=500.0, dt_h=1.0, pre_h=PRE_H, horizon_h=HORIZON_H, verification_dt_h=.25, design_metadata=None, **kw):')
needle='    if profile_metadata is not None:out["physical_profile"]=profile_metadata';assert s.count(needle)==1
s=s.replace(needle,needle+'\n    if design_metadata is not None:out["design"]=copy.deepcopy(design_metadata)')
needle='    try:\n        if shape_fn is not None and not search:';assert s.count(needle)==1
s=s.replace(needle,'    try:\n        if search and (not np.isfinite(verification_dt_h) or not 0<verification_dt_h<=dt_h):raise ValueError("Verification timestep must be positive and no larger than search timestep")\n        if shape_fn is not None and not search:')
old='pre_h=pre_h, horizon_h=horizon_h, checkpoint_store=store)';assert s.count(old)==1
s=s.replace(old,'pre_h=pre_h, horizon_h=horizon_h, verify_dt_h=verification_dt_h, checkpoint_store=store)')
s=s.replace('out["surface"] = dict(infiltrated_m=sf.infiltrated_m, runoff_m=sf.runoff_m, evaporated_m=sf.evaporated_m)','out["surface"] = dict(infiltrated_m=sf.infiltrated_m, runoff_m=sf.runoff_m, evaporated_m=sf.evaporated_m,exchange_version=sf.exchange_version,top_hydraulic_materials=sorted(set(sf.material_names)),counter_window_h=[-float(pre_h),float(horizon_h)])')
p.write_text(s)
# Preserve public historical experiment imports, centralizing actual waveform validation.
p=R/'soilsens/experiments/coupled/run_matched.py';s=p.read_text();start=s.index('class UnsupportedLoadShape(ValueError):');end=s.index('\ndef work(spec):',start)
s=s[:start]+'from soilsens.src.physics.loading import UnsupportedLoadShape,load_shape\n\n'+s[end:];p.write_text(s)
(R/'soilsens/src/assessment/__init__.py').write_text('"""SoilSens assessment interfaces; recommended final design is explicit."""\nfrom .final_design import assess_final,design_manifest\n')
print('FINAL_PROFILES_AND_RECOMMENDED_API_INSTALLED')
