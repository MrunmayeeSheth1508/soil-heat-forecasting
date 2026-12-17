"""Recover a completed trajectory after report-path failure; never invent ledgers."""
from pathlib import Path
import hashlib,json,sys
import numpy as np,pandas as pd
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';old=b/'locked_temperature';out=b/'locked_baseline_recovered';out.mkdir(exist_ok=False)
sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H,coupled as C
import reconstruct_darmstadt as D
p=old/'baseline_accepted_state.npz';sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha=='6fa1ab6d2bebff79903361ad11c8076a2c49c873ec3c31c59ba92b83bfdeb2de'
field=r/'soilsens/results/darmstadt/mechanism_20261217/locked_temperature/temperature_field.npz'
with np.load(p) as z:state={k:z[k].copy() for k in z.files}
with np.load(field) as z:data={k:z[k].copy() for k in z.files}
assert float(state['t_h'])==648. and str(state['temperature_field_sha256'])==hashlib.sha256(field.read_bytes()).hexdigest()
frame=pd.read_csv(old/'baseline_accepted_progress.csv');assert len(frame)==648 and frame.t_h.iloc[-1]==648
names=data['names'].astype(object);names[names=='']=None;mat=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5)
g=H.HydroGrid(data['dx'],data['dy'],data['y_edges'],names,{'sand':mat},data['theta_initial'],vapour=True,vapour_storage=True,gravity=True)
g.temperature=data['T_C'][0].copy();initial_water=g.total_water_m3_per_m();probe=(np.hypot(data['x_m'],data['depth_m']-.723)<=.03)&g.active;initial_probe=g.mean_theta_mask(probe)
assert state['theta'].shape==g.theta.shape and np.max(abs(g.theta_of_psi(state['u'])[g.active]-state['theta'][g.active]))<2e-10
g.theta=state['theta'];g.u=state['u'];g.temperature=state['T_C'];assert abs(g.mean_theta_mask(probe)-frame.theta_probe.iloc[-1])<1e-12
targets=D.load()[3];targets=targets[(targets.sensor_id=='MF_III_CL_VWC_sand')&(targets.volumetric_water_content_pct>0)&(targets.elapsed_time_h>=24)&(targets.elapsed_time_h<=648)]
result=dict(mode='baseline',status='ok_recovered_trajectory',completed_end_h=648.,requested_end_h=648.,dt_h=1.,formulation=C.FORMULATION_VERSION,model_drying_drop=float(initial_probe-frame.theta_probe.iloc[-1]),theta_probe_end=float(frame.theta_probe.iloc[-1]),theta_min_end=float(g.theta[g.active].min()),conditional_moisture_MAE=float(abs(np.interp(targets.elapsed_time_h,frame.t_h,frame.theta_probe)-targets.volumetric_water_content_pct/100).mean()),water_mass_defect_max_m3_m=float(frame.mass_defect_m3_m.max()),water_final_defect_m3_m=float(g.total_water_m3_per_m()-initial_water),water_local_defect_max_m3_m=None,region_flux_ledger=None,energy_ledger_defect_max_J_m=None,thermostat_heat_net_J_m=None,scope='Full 648 h temperature-constrained trajectory and saved state recovered after report-only relative-path exception; unavailable phase/energy accumulators are not invented; conditional unmeasured soil temperature history, not field validation',parent_state_sha256=sha,temperature_field_sha256=hashlib.sha256(field.read_bytes()).hexdigest(),source_sha256=json.loads((old/'source_sha256.json').read_text()),recovery_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
frame.to_csv(out/'baseline.csv',index=False);(out/'baseline.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result),flush=True)
# This is a source-path correction only; the executed version is archived already.
helper=r/'soilsens/experiments/darmstadt/locked_temperature_hydraulics.py';s=helper.read_text(encoding='utf8').replace("    path=a.field if a.field is not None else field(a.out)","    path=a.field.resolve() if a.field is not None else field(a.out).resolve()")
helper.write_text(s,encoding='utf8')
