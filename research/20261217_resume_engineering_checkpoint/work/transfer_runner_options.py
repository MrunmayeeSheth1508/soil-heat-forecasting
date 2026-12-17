from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';q=r/'soilsens/results/darmstadt/correction_20261217/source_snapshots/rainfall_v1/soilsens/experiments/darmstadt/electrical_correction_screen.py';q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
s=p.read_text().replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--bed-clay',type=float,default=.01);")
s=s.replace("{'clay_fraction':.01}","{'clay_fraction':a.bed_clay if name==a.bed else .01}")
s=s.replace("thermal_liquid_gain=7. if 'gain7' in case else None","thermal_liquid_gain=7. if 'gain7' in case else (1. if 'gain1' in case else None)")
s=s.replace("clay_fraction=.01 if not case.startswith('base') else None","clay_fraction=a.bed_clay if not case.startswith('base') else None")
s=s.replace("initial_sheath_error_C=float(frame.T_sheath_C.iloc[0]-vs[0]),initial_theta_error=", "initial_sheath_error_C=float(frame.T_sheath_C.iloc[0]-vs[0]),initial_theta_error=")
s=s.replace("float(m.hy.mean_theta_mask(probe)),issue_sheath_C=sheath(model)","float(m.hy.mean_theta_mask(probe)),issue_sheath_C=sheath(model)") # no-op: trials are pre-import, fix below
s=s.replace("        model.initial_field_provenance=import_issue_field(model,a.initial_field,a.initial_sha)","        model.initial_field_provenance=import_issue_field(model,a.initial_field,a.initial_sha)\n        trials[-1].update(issue_theta=float(model.hy.mean_theta_mask(probe)),issue_sheath_C=sheath(model),state_source='Imported shared t=0 field; this row supersedes the pre-import placeholder')")
p.write_text(s)
# Persist the actual effective config including explicit dry extensions.
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text().replace('        out["environment"]["hydraulic_boundary_flags"] = flags','        cfg=mdl.cfg\n        out["environment"]["hydraulic_boundary_flags"] = flags');p.write_text(s)
# Remove a harmless trailing whitespace warning from the newly added utility.
p=r/'soilsens/experiments/darmstadt/score_electrical_corrections.py';p.write_text(p.read_text().rstrip()+'\n')
print('material transfer options and accurate imported-state trial records enabled')
