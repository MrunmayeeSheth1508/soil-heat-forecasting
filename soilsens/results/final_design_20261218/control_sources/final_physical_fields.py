"""Rebuild exact experimental geometry and verify state signatures before plotting."""
from pathlib import Path
import sys,json,hashlib,copy,os,argparse
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')]


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--check-state',type=Path);args=parser.parse_args()
 marker=B/'PHYSICAL_COMPLETED.json'
 case='cass_cond_gain7_integral_rain'
 if args.check_state:
  folder=args.check_state.resolve().parent
  with np.load(args.check_state,allow_pickle=False) as z:context=json.loads(str(z['metadata_json'].item()))['context']
  sources=context.get('source_sha256',context.get('sources',{}))
 else:
  if not marker.exists():print('WAITING_FOR_COMPLETE840H');return
  final=json.loads(marker.read_text());folder=R/final['folder'];d=json.loads((folder/(case+'.json')).read_text())
  if d['status']!='ok' or d['completed_end_h']!=840.:print('NO_COMPLETE_VALID_STATE');return
  sources=d['source_sha256']
 for p,h in sources.items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h,'Final state source changed: '+p
 from soilsens.src.physics import coupled as C,hydro as H,surface as SF
 from soilsens.experiments.darmstadt.checkpoint_io import restore_checkpoint,signatures
 import reconstruct_darmstadt as D
 T,L,W,M=D.load();cfg=json.loads((R/'soilsens/results/darmstadt/resumed_20261217/full_mfiii/sand_reconciled_liquid_vapour_config.json').read_text())
 cfg['domain']['cross_section'].update(h_fine_m=.002,h_max_y_m=.01);cfg['loading']['previous']['current_A']['t_h'][0]=-98.
 cfg['materials']['sand']['conductivity']['dry_extension']='constant_to_zero'
 mats={'sand':H.CassSaitoMaterial('sand','DARM_SAND',.391,clay_fraction=.01,liquid_viscosity=False,stefan=False,dry_endpoint_head_m=-1e5)}
 model=C.CoupledModel(cfg,{'sand':'sand'},mats,transport=True,vapour=True,vapour_storage=True,thermal_liquid=False,thermal_liquid_gain=7.,liquid_face='integral',angular_sectors=32,balanced=False,gravity=True,backfill_init='scenario',footprint_correction=True,conductivity_convention='conductive_reference',property_reference_C=20.)
 model.initialise(0.)
 tr,rain=D.weather(W,'MF_III_CL','precipitation_mm_per_h');ta,air=D.weather(W,'MF_III_CL','air_temperature_C');days=np.floor(ta/24.).astype(int);lookup={}
 for day in range(35):
  values=air[days==day];assert len(values)>=24
  lookup[day]=float(SF.hargreaves_reference_mm_day(values.mean(),values.min(),values.max(),25.))/24.
 demand=np.array([lookup[min(max(int(np.floor((t-1e-9)/24.)),0),34)] for t in tr])
 SF.attach_surface(model,tr,rain,e_pot_mm_h=demand,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))
 state=args.check_state if args.check_state else folder/(case+'_final_state.npz');state_sha=hashlib.sha256(state.read_bytes()).hexdigest()
 metadata=restore_checkpoint(model,state,expected_sha=state_sha)
 if args.check_state:
  (B/'PHYSICAL_PREFIX_SIGNATURE_CHECK.json').write_text(json.dumps(dict(t_h=model.t_h,state_sha256=state_sha,signatures_verified=True,scope='Accepted-prefix model/config/grid/material consistency only. Not a full-duration score, final field or validation claim.'),indent=2))
  print('PREFIX_STATE_SIGNATURES_VERIFIED',model.t_h);return
 assert model.t_h==840.
 (B/'FINAL_DARMSTADT_APPLIED_CONFIG.json').write_text(json.dumps(model.cfg,indent=2))
 fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained');ground=model.ground;fields=[np.ma.masked_where(~ground,model.th.T_field()),np.ma.masked_where(~ground,model.hy.theta)]
 for ax,field,title,label in zip(axes,fields,['Soil temperature','Local liquid water'],['°C','m³/m³']):
  image=ax.pcolormesh(model.g.xe,model.g.ye,field,shading='flat');fig.colorbar(image,ax=ax,label=label);ax.set(title=title,xlabel='Horizontal position (m)',ylabel='Depth (m)',xlim=(-.6,.6),ylim=(1.2,.1));ax.set_aspect('equal')
 hotspot=max(model.th.conductor_hotspot_temperatures().values())
 fig.suptitle(f'Final production MF III sand state at 840 h; conductor hotspot {hotspot:.2f}°C\nExact grid/material/state signatures verified; original initialization and Ra25 demand scenario')
 fig.savefig(B/'Final_Physical_Fields_840h.png',dpi=190);fig.savefig(B/'Final_Physical_Fields_840h.pdf');plt.close(fig)
 (B/'FINAL_FIELD_PROVENANCE.json').write_text(json.dumps(dict(state=str(state.relative_to(R)),state_sha256=state_sha,t_h=model.t_h,signatures_verified=True,signatures=signatures(model),conductor_hotspot_C=hotspot,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Soil fields exclude cable/void cells; conductor hotspot is reported separately. No state interpolation, retuning or additional simulation was used.'),indent=2))
 print('FINAL840H_FIELDS_AND_EXACT_CONFIG_VERIFIED')


if __name__=='__main__':main()
