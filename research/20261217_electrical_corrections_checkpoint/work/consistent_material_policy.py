from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
for rel in ['soilsens/src/physics/coupled.py','soilsens/src/assessment/coupled_service.py','soilsens/experiments/coupled/corrected_engineering.py']:
 p=r/rel;q=b/'source_snapshots/before_material_policy'/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text().replace('thermal_liquid_gain=None, dry_endpoint_head_m=None):','thermal_liquid_gain=None, dry_endpoint_head_m=None, measured_gap_policy="error"):')
s=s.replace('    if dry_endpoint_head_m is not None:\n        cfg=copy.deepcopy(cfg)','''    if measured_gap_policy not in ("error","interpolate_labelled"):raise ValueError("Unknown measured-property gap policy")
    cfg=copy.deepcopy(cfg)
    for name in hmap:
        conductivity=cfg["materials"][name]["conductivity"]
        if conductivity["type"]=="measured_curve":
            conductivity["gap_policy"]=measured_gap_policy
    if dry_endpoint_head_m is not None:''')
s=s.replace('"liquid_viscosity", "stefan", "thermal_liquid_gain", "dry_endpoint_head_m")}','"liquid_viscosity", "stefan", "thermal_liquid_gain", "dry_endpoint_head_m", "measured_gap_policy")}')
s=s.replace('        out["active_physical_options"]=mdl.physical_options','''        out["active_physical_options"]=mdl.physical_options
        out["measured_property_policy"]={name:material["conductivity"] for name,material in mdl.cfg["materials"].items() if material.get("conductivity",{}).get("type")=="measured_curve"}''');p.write_text(s)
p=r/'soilsens/src/physics/coupled.py';s=p.read_text().replace('        dry_cells=0','        dry_cells=gap_cells=0')
s=s.replace('        diag["thermal_dry_extension_cell_seconds"]=dry_cells*dt_s','''            if closure.get("type")=="measured_curve" and closure.get("gap_policy")=="interpolate_labelled":
                xs,_=R.measured_curve(closure["dataset_material_id"])
                theta=self.hy.theta[(self.th.mat==name)&self.ground]
                j=np.clip(np.searchsorted(xs,theta),1,len(xs)-1)
                gap_cells+=int(((theta>xs[j-1])&(theta<xs[j])&(np.diff(xs)[j-1]>R.GAP_PTS)).sum())
        diag["thermal_interpolated_gap_cell_seconds"]=gap_cells*dt_s
        diag["thermal_dry_extension_cell_seconds"]=dry_cells*dt_s''');p.write_text(s)
p=r/'soilsens/experiments/coupled/corrected_engineering.py';s=p.read_text().replace("balanced=False,transport=True,dry_endpoint_head_m=-1e5)","balanced=False,transport=True,dry_endpoint_head_m=-1e5,measured_gap_policy='interpolate_labelled')");p.write_text(s)
print('assessment can explicitly carry the same interpolated measured-curve policy as verified Darmstadt runs; strict default and guards preserved; exposure counted')
