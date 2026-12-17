"""Serial, source-bound final-design engineering revalidation; resumable per job."""
from pathlib import Path
import os,sys,json,hashlib,copy,argparse,datetime
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(R))
import numpy as np,pandas as pd
from soilsens.src.assessment import final_design as F,coupled_service as S
from soilsens.src.physics.environment import Environment
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217'


def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.tmp')
 with temp.open('w',encoding='utf8') as stream:json.dump(data,stream,indent=2,default=str);stream.flush();os.fsync(stream.fileno())
 os.replace(temp,path)


def source_identity():
 return {str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/src/forecasting'] for p in sorted((R/folder).glob('*.py'))}


def jobs():
 out=[]
 def add(name,**kw):out.append(dict(id=name,**kw))
 dry='00_ND_Northgate_5_ESE_20210817';rain='18_AL_Fairhope_3_NE_20201126'
 # Completed override replays retain their original source-bound receipts. The
 # API-only hourly normalization does not change that branch or its operators.
 add('operational_closed_screening_dry_GRU',case=dry,source='GRUr_V4',mode='trained_forecast',boundary='closed',fidelity='screening',operational=True)
 for name,source,mode,remove in [('observed_with_rain','observed_future','observed_future',False),('observed_without_future_rain','observed_future','observed_future',True),('GRU_unavailable_future_rain','GRUr_V4','trained_forecast',False)]:
  add('surface_screening_'+name,case=rain,source=source,mode=mode,boundary='surface',fidelity='screening',remove_future_rain=remove)
 for crop in [False,True]:add('initialization48_'+('cropped' if crop else 'full_buffer'),case=dry,source='GRUr_V4',mode='trained_forecast',boundary='closed',fidelity='screening',pre_h=48.,crop=crop)
 for source,mode in [('persistence','persistence'),('GRUr_V4','trained_forecast'),('observed_future','observed_future')]:
  add('closed_reference_rain_'+source+'_rating',case=rain,source=source,mode=mode,boundary='closed',fidelity='reference',search=True)
 shape=json.loads((OLD/'fixed_waveform_engineering/protocol.json').read_text())['cases'][1]['shape']
 add('cyclic_screening_fine_rating',case=dry,source='GRUr_V4',mode='trained_forecast',boundary='closed',fidelity='screening',search=True,shape=shape)
 return out


def run(job):
 folder=B/'engineering'/job['id'];receipt=folder/'COMPLETED.json';identity=source_identity();runner_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 protocol=dict(job=job,source_sha256=identity,runner_sha256=runner_sha)
 if receipt.exists():
  old=json.loads(receipt.read_text());assert old['protocol']==protocol,'Completed receipt belongs to different sources/request';print('REUSE',job['id'],flush=True);return old
 folder.mkdir(parents=True,exist_ok=True)
 protocol_path=folder/'PROTOCOL.json'
 if protocol_path.exists():assert json.loads(protocol_path.read_text())==protocol,'Refusing changed in-flight sources'
 else:atomic(protocol_path,protocol)
 source=OLD/'engineering_population'/job['case']/(job['source']+'.npz');m=json.loads(source.with_suffix('.json').read_text())
 with np.load(source) as z:t=z['t_h'].copy();temp=z['T'].copy();theta=z['theta'].copy();rain=z['rain'].copy()
 provenance=copy.deepcopy(m['environment'])
 if job.get('remove_future_rain'):
  rain[t>0.]=0.;provenance['rain']='Diagnostic removal of subsequently observed future rain; observed past retained'
 if job.get('crop'):
  keep=t>=-job['pre_h'];t,temp,theta,rain=t[keep],temp[:,keep],theta[:,keep],rain[keep]
 env=Environment(t,temp,theta,rain,job['mode'],provenance,m['flags'])
 S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
 args=dict(material_profile='darmstadt_sand_study',water_boundary=job['boundary'],fidelity=job['fidelity'],
  arrangement='single_direct',env_override=env,pre_h=job.get('pre_h',96.),horizon_h=72.,prior_A=250.,save=True,
  search_checkpoint_dir=folder/'journal',tag=job['id'],search=job.get('search',False))
 if job.get('operational'):args.pop('env_override')
 if not args['search']:args.update(proposed_A=750.,dt_h=.25)
 if 'shape' in job:args['load_shape_spec']=job['shape']
 if job['boundary']=='surface':args.update(evaporation_mm_h=0.,evaporation_source='Explicit zero-demand scenario; no future evaporative-demand product available')
 station=job['case'][3:-9];issue=pd.Timestamp(job['case'][-8:]).strftime('%Y-%m-%d')+' 08:00:00'
 print('START',job['id'],datetime.datetime.now().isoformat(),flush=True)
 result=F.assess_final(station,issue,job['mode'],**args)
 assert source_identity()==identity,'Source changed during run; preserve journal but do not issue final receipt'
 result.update(protocol=protocol,input_archive=str(source.relative_to(R)),input_archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 atomic(receipt,result)
 print('END',job['id'],result['status'],result.get('peak_C_at_proposed',result.get('I_star_A',result.get('multiplier'))),flush=True)
 return result


def main():
 p=argparse.ArgumentParser();p.add_argument('--job');a=p.parse_args();all_jobs=jobs()
 atomic(B/'TARGET_ENGINEERING_REQUESTS.json',all_jobs)
 for job in all_jobs:
  if a.job is None or a.job==job['id']:run(job)
 if a.job is None:atomic(B/'ENGINEERING_COMPLETED.json',dict(requested=len(all_jobs),completed=len(all_jobs)))


if __name__=='__main__':main()
