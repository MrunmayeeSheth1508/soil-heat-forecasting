"""Reconstruct saved ISSUE states only; no trajectory reruns or new forcing."""
from pathlib import Path
import argparse,copy,hashlib,json,sys
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve();sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.checkpoint_io import restore_checkpoint
b=r/'soilsens/results/darmstadt/continuation_20261217';old=r/'soilsens/results/darmstadt/correction_20261217';out=b/'matched_evaluation';out.mkdir(exist_ok=True)
cases=[('Fixed-water thermal prehistory',old/'full_angular8_integral'),('Coupled96h',b/'continued_sand_coupled_prehistory_retry1_continued'),('Coupled96h, issue water matched',b/'sand_water_initial_w96_h4')]
results=[];fields=[]
for label,folder in cases:
 state=folder/'cass_cond_gain7_integral_issue_state.npz'
 if not state.exists():continue
 request=json.loads((folder/'request.json').read_text(encoding='utf8'))
 with np.load(state,allow_pickle=False) as z:meta=json.loads(str(z['metadata_json'].item()))
 trials=meta.get('context',{}).get('initial_state_trials',[]);offset=trials[-1]['prehistory_theta_offset'] if trials else 0.
 cfg=json.loads((r/'soilsens/results/darmstadt/resumed_20261217/full_mfiii/sand_reconciled_liquid_vapour_config.json').read_text(encoding='utf8'))
 cfg['domain']['cross_section']['h_fine_m']=request['h_fine'];cfg['loading']['previous']['current_A']['t_h'][0]=-request['warm']-2
 cfg['local_state']['backfill']['theta']['value']+=offset;cfg['materials']['sand']['conductivity']['dry_extension']='constant_to_zero'
 mats={'sand':H.CassSaitoMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5)}
 m=C.CoupledModel(cfg,{'sand':'sand'},mats,balanced=False,backfill_init='scenario',footprint_correction=True,conductivity_convention='conductive_reference',property_reference_C=20.,thermal_liquid_gain=7.,liquid_face='integral',angular_sectors=8)
 m.initialise(0.);digest=hashlib.sha256(state.read_bytes()).hexdigest();restore_checkpoint(m,state,expected_sha=digest)
 dist=np.full(m.g.X.shape,np.inf)
 for cable in cfg['cables']:
  cx=cable['position']['x_m']['value'];cy=cable['position']['depth_m']['value'];dist=np.minimum(dist,np.hypot(m.g.X-cx,m.g.Y-cy)-.017)
 for lo,hi in [(0,.01),(.01,.03),(.03,.06)]:
  mask=m.ground&(dist>=lo)&(dist<hi);v=m.hy.V[mask];theta=m.hy.theta[mask];temp=m.th.T_field()[mask]
  results.append(dict(case=label,annulus_inner_m=lo,annulus_outer_m=hi,theta_mean=float(np.average(theta,weights=v)),fraction_volume_theta_below_002=float(v[theta<.02].sum()/v.sum()),soil_temperature_mean_C=float(np.average(temp,weights=v)),issue_state_sha256=digest))
 fields.append((label,m.g.X.copy(),m.g.Y.copy(),np.where(m.ground,m.hy.theta,np.nan)))
pd.DataFrame(results).to_csv(out/'Issue_State_Local_Dry_Layers.csv',index=False)
fig,axs=plt.subplots(1,len(fields),figsize=(13,4),sharex=True,sharey=True,squeeze=False)
for ax,(label,x,y,theta) in zip(axs[0],fields):
 im=ax.pcolormesh(x,y,theta,vmin=0,vmax=.15,cmap='viridis',shading='nearest');ax.set_xlim(-.3,.3);ax.set_ylim(1.02,.62);ax.set_title(label,fontsize=9);ax.set_xlabel('x (m)');ax.plot(0,.723,'rx',ms=6)
axs[0,0].set_ylabel('Depth (m)');fig.colorbar(im,ax=list(axs[0]),label='Model water fraction at issue');fig.suptitle('Electrical prehistory produces different local states; red cross = nominal probe. No future target supplied.')
fig.savefig(out/'Issue_State_Local_Dry_Layers.png',dpi=150,bbox_inches='tight');plt.close(fig)
print(pd.DataFrame(results).to_string(index=False))
