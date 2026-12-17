from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
for source,destination in [('final_loading.py','soilsens/src/physics/loading.py'),('final_design_api.py','soilsens/src/assessment/final_design.py')]:
 (R/destination).write_bytes((W/source).read_bytes())
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
needle='    profile_metadata=None';assert s.count(needle)==1
s=s.replace(needle,needle+'\n    if "e_pot_mm_h" in kw:\n        demand=np.asarray(kw["e_pot_mm_h"],float)\n        kw["e_pot_mm_h"]=float(demand) if demand.ndim==0 else demand.tolist()')
old='physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"]))';assert s.count(old)==2
new='physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"],design_metadata=design_metadata,waveform_source_sha256=getattr(shape_fn,"implementation_sha256",None)))'
s=s.replace(old,new);p.write_text(s)
print('FINAL_API_NUMERICAL_DEFAULTS_AND_PROVENANCE_BOUND')
