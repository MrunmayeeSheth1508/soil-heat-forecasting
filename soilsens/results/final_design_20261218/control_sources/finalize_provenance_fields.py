from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
needle='    if profile_metadata is not None:out["physical_profile"]=profile_metadata'
assert needle in s;s=s.replace(needle,'    out["dt_h"]=dt_h;out["verification_dt_h"]=verification_dt_h if search else None\n'+needle)
old='out.get("environment_sha256"), tag],';new='out.get("environment_sha256"), verification_dt_h if search else None, design_metadata, getattr(shape_fn,"implementation_sha256",None), tag],'
assert old in s;s=s.replace(old,new);p.write_text(s)
print('FINAL_NUMERICAL_SETTINGS_AND_API_IDENTITY_IN_RESULT_HASH')
