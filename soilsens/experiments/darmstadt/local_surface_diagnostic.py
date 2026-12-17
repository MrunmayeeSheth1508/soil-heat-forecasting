"""Isolated pointwise surface-stress experiment; production modules unchanged.

The existing beta law and parameters are retained. Only its spatial support
changes from whole-row mean to each top cell; diagnostics integrate area-weighted
fluxes. This is not a complete atmospheric-resistance/energy-balance model.
"""
from pathlib import Path
import argparse,hashlib,json,sys,runpy,os
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
VERSION='cellwise_lagged_surface_stress_v1'


def install():
 from soilsens.src.physics import coupled as C,hydro as H,surface as S
 original_model=C.CoupledModel.__init__;original_surface=S.SurfaceWater.__init__;original_bc=H.HydroGrid._bc_terms
 if getattr(S,'SURFACE_EXCHANGE_VERSION',None)==VERSION:
  return original_model,original_surface,original_bc
 def model_init(self,*a,**kw):
  original_model(self,*a,**kw);self.physical_options['surface_water_exchange']=VERSION
 def surface_init(self,t_h,rain,material,theta_top_fn,*a,**kw):
  models=[cell.cell_contents for cell in (getattr(theta_top_fn,'__closure__',None) or []) if isinstance(cell.cell_contents,C.CoupledModel)]
  if models:
   m=models[0];theta_top_fn=lambda:m.hy.theta[0,m.hy.active[0]].copy()
  original_surface(self,t_h,rain,material,theta_top_fn,*a,**kw)
 def exchange(self,t_h):
  infiltration=min(self.rain_rate(t_h),self.cap)
  beta=np.clip((np.asarray(self.theta_top_fn())-self.theta_w)/max(self.theta_fc-self.theta_w,1e-9),0.,1.)
  demand=float(self.e_pot) if self.e_pot.ndim==0 else float(np.interp(t_h,self.t_h,self.e_pot))
  return infiltration,beta*demand
 def boundary(self,*a,**kw):
  diag,rhs,info=original_bc(self,*a,**kw)
  if 'top' in info and info['top']['kind']=='surface':
   item=info['top'];areas=self.dx[self.active[0]]
   for name in ['infiltration_m_s','evaporation_m_s','runoff_m_s']:
    values=np.broadcast_to(item[name],areas.shape);item[name]=float(np.dot(values,areas)/areas.sum())
  return diag,rhs,info
 C.CoupledModel.__init__=model_init;S.SurfaceWater.__init__=surface_init;S.SurfaceWater.exchange=exchange;H.HydroGrid._bc_terms=boundary
 return original_model,original_surface,original_bc


def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--end',type=float,default=516.);p.add_argument('--h-max-y',type=float,default=.01);p.add_argument('--issue',action='store_true');p.add_argument('--dt',type=float,default=.5)
 p.add_argument('--resume-state',type=Path);p.add_argument('--state-sha');p.add_argument('--resume-records',type=Path);p.add_argument('--resume-issue',type=Path);a=p.parse_args()
 global ROOT
 ROOT=a.root.resolve();sys.path.insert(0,str(ROOT));b=ROOT/'soilsens/results/framework_20261217';old=b/'fine10mm_continued_151905';case='cass_cond_gain7_integral_rain'
 issue_folder=b/('physical_surface_v2/rain_ra25_y20mm' if a.h_max_y==.02 else 'physical_surface_v2/rain_ra25_y10mm')
 source=(issue_folder/(case+'_issue_state.npz')) if a.issue else old/(case+'_final_state.npz')
 if a.resume_state:
  if not a.state_sha or not a.resume_records or not a.resume_issue:raise ValueError('Resumption requires state SHA, original issue file and accepted prefix records')
  source=a.resume_state
  if hashlib.sha256(source.read_bytes()).hexdigest()!=a.state_sha:raise ValueError('Resume state SHA mismatch')
 archive_dir=a.out.with_name(a.out.name+'_provenance');archive_dir.mkdir(parents=True,exist_ok=True)
 with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
 meta=json.loads(str(data['metadata_json'].item()))
 if a.resume_state and meta['signatures']['physical_options'].get('surface_water_exchange')!=VERSION:raise ValueError('Resume state is not from this physical surface variant')
 meta['signatures']['physical_options']['surface_water_exchange']=VERSION
 meta['context']['boundary_intervention']=dict(original_state=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
  change='Only future surface stress becomes pointwise; arrays and material/config signatures otherwise unchanged',t_h=float(data['t_h']))
 data['metadata_json']=np.asarray(json.dumps(meta,sort_keys=True));state=archive_dir/'intervention_state.npz'
 with state.open('wb') as f:np.savez_compressed(f,**data);f.flush();os.fsync(f.fileno())
 if a.resume_state:records=a.resume_records
 elif a.issue:
  records=archive_dir/'issue_record.csv';import pandas as pd
  prefix=issue_folder/(case+'.csv')
  if not prefix.exists():prefix=issue_folder/(case+'_progress.csv')
  frame=pd.read_csv(prefix);frame.iloc[:1].to_csv(records,index=False)
 else:records=old/(case+'.csv')
 provenance=dict(version=VERSION,runtime_patch_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
  source_state_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),intervention_time_h=float(data['t_h']),
  justification='Local moisture limitation is a local boundary law. Row mean permitted nonzero evaporation in21cells below theta_w; min theta=.000367, mean=.042549, theta_w=.037353 at510.5h. Smaller steps alone failed at510.75h.',
  literature=['https://doi.org/10.1002/2016WR019982','https://doi.org/10.1002/2016WR019983','https://www.fao.org/4/X0490E/x0490e0c.htm'],
  limits='Existing simplified moisture-stress law retained; does not implement published atmospheric-resistance or pressure-switch formulation. Prescribed demand remains a scenario, not fitted.')
 (archive_dir/'INTERVENTION.json').write_text(json.dumps(provenance,indent=2));install()
 sys.argv=['electrical_correction_screen.py','--root',str(ROOT),'--out',str(a.out),'--angular','8','--h-fine','.004','--h-max-y',str(a.h_max_y),'--dt',str(a.dt),'--warm-mode','thermal','--cases',case,'--evap-ra','25','--end',str(a.end),
  '--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(records),'--resume-issue',str(a.resume_issue if a.resume_state else source if a.issue else old/(case+'_issue_state.npz'))]
 runpy.run_path(str(ROOT/'soilsens/experiments/darmstadt/electrical_correction_screen.py'),run_name='__main__')
 receipt=a.out/(case+'.json');result=json.loads(receipt.read_text());result['runtime_physical_extension']=provenance;receipt.write_text(json.dumps(result,indent=2))


if __name__=='__main__':main()
