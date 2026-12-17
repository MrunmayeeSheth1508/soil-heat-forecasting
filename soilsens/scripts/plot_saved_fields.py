"""Visualize only checked accepted states; no simulations or target assimilation."""
from pathlib import Path
import sys,json,hashlib,copy
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.checkpoint_io import restore_checkpoint
B=R/'soilsens/results/framework_20261217';O=B/'consolidated';case='cass_cond_gain7_integral'
folders=[('Closed water',B/'closed20mm_151905',case),('Measured rain / Ra25 scenario',B/'physical_surface_v2/rain_ra25_y20mm',case+'_rain')]
fields=[];records=[]
for label,folder,name in folders:
 receipt=folder/(name+'.json')
 if not receipt.exists():continue
 result=json.loads(receipt.read_text())
 if result['status']!='ok' or result['completed_end_h']<839.999:continue
 cfg=json.loads((R/'soilsens/results/darmstadt/resumed_20261217/full_mfiii/sand_reconciled_liquid_vapour_config.json').read_text())
 cfg['domain']['cross_section']['h_fine_m']=.004;cfg['domain']['cross_section']['h_max_y_m']=.02
 cfg['loading']['previous']['current_A']['t_h'][0]=-98.0
 cfg['materials']['sand']['conductivity']['dry_extension']='constant_to_zero'
 mats={'sand':H.CassSaitoMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5)}
 model=C.CoupledModel(cfg,{'sand':'sand'},mats,balanced=False,backfill_init='scenario',conductivity_convention='conductive_reference',property_reference_C=20.,thermal_liquid_gain=7.,liquid_face='integral',angular_sectors=8)
 model.initialise(0.);state=folder/(name+'_final_state.npz');digest=hashlib.sha256(state.read_bytes()).hexdigest()
 from soilsens.experiments.darmstadt.checkpoint_io import signatures
 with np.load(state) as z:expected=json.loads(str(z['metadata_json'].item()))['signatures']
 actual=signatures(model)
 print({key:(expected.get(key),actual.get(key)) for key in set(expected)|set(actual) if expected.get(key)!=actual.get(key)},flush=True)
 restore_checkpoint(model,state,expected_sha=digest)
 fields.append((label,model.g.xe,model.g.ye,np.where(model.ground,model.th.T_field(),np.nan),np.where(model.ground,model.hy.theta,np.nan)))
 records.append(dict(case=label,t_h=model.t_h,state=str(state.relative_to(R)),sha256=digest,scope='Strict configuration/material/grid checked restoration; field visualization only, no continuation and no boundary ledger inferred'))
if len(fields)!=2:raise ValueError('Both complete840h matched-grid states are required')
fig,axs=plt.subplots(2,2,figsize=(11,7),sharex=True,sharey=True,layout='constrained')
for j,(label,xe,ye,temp,theta) in enumerate(fields):
 for i,(values,cmap,lo,hi,title) in enumerate([(temp,'inferno',20,65,'Soil temperature (°C)'),(theta,'viridis',0,.15,'Local VWC (m³/m³)')]):
  im=axs[i,j].pcolormesh(xe,ye,values,shading='flat',cmap=cmap,vmin=lo,vmax=hi)
  axs[i,j].set_xlim(-.4,.4);axs[i,j].set_ylim(1.05,.55);axs[i,j].set_xlabel('Horizontal position (m)');axs[i,j].set_ylabel('Depth (m)')
  axs[i,j].plot(0,.723,'cx',ms=6);fig.colorbar(im,ax=axs[i,j],label=title)
 axs[0,j].set_title(label)
fig.suptitle('MF III sand at840h: identical20mm vertical cap,4mm cable mesh and original initialization')
fig.savefig(O/'Matched_Local_Fields_840h.png',dpi=160,bbox_inches='tight');fig.savefig(O/'Matched_Local_Fields_840h.pdf',bbox_inches='tight')
(O/'Matched_Local_Fields_Provenance.json').write_text(json.dumps(records,indent=2));print('RESTORED_AND_PLOTTED',len(fields))
