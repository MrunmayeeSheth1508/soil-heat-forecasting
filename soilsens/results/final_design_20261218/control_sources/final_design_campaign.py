"""Sequential final design stage with source checks, durable status and branch checkpoints."""
from pathlib import Path
import os,sys,json,subprocess,time,hashlib,datetime,shutil,tempfile
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import psutil,numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';W=Path(__file__).parent
sys.path.insert(0,str(W));from final_revalidation import jobs,atomic


def checked_sources():
 d=json.loads((B/'CURRENT_VERIFICATION.json').read_text())
 assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in d['verified_sources'].items()),'Source/test tree changed after full regression verification'


def status(active=None):
 rows=[]
 for job in jobs():
  receipt=B/'engineering'/job['id']/'COMPLETED.json'
  if receipt.exists():
   d=json.loads(receipt.read_text());rows.append(dict(id=job['id'],status=d['status'],I_star_A=d.get('I_star_A'),multiplier=d.get('multiplier'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C'))))
 physical=[]
 for folder in sorted((B/'physical').glob('attempt*')) if (B/'physical').exists() else []:
  p=folder/'cass_cond_gain7_integral_rain_accepted_state.npz'
  if p.exists():
   try:
    with np.load(p,allow_pickle=False) as z:hour=float(z['t_h'])
    physical.append(dict(attempt=folder.name,accepted_h=hour,state_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
   except (OSError,ValueError):pass
 atomic(B/'LIVE_STATUS.json',dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),active=active,engineering_requested=len(jobs()),engineering_completed=len(rows),engineering=rows,physical=physical,scope='Sequential gated revalidation. A completed refusal is retained, never interpreted as a current. Partial physical prefixes are checkpoints only, never full-period scores.'))


def checkpoint(message,process=None):
 suspended=[]
 try:
  if process is not None and process.poll() is None:
   owner=psutil.Process(process.pid)
   for child in owner.children(recursive=True)+[owner]:
    try:child.suspend();suspended.append(child)
    except psutil.NoSuchProcess:pass
  checked_sources();status(None if process is None else dict(pid=process.pid,checkpoint_pause=True))
  source=B/'control_sources';source.mkdir(exist_ok=True)
  for name in ['final_design_campaign.py','final_revalidation.py','checkpoint_final_design.py','final_design_documents.py']:
   if (W/name).resolve()!=(source/name).resolve():shutil.copy2(W/name,source/name)
  with (B/'checkpoint_log.txt').open('a') as stream:
   completed=subprocess.run([sys.executable,str(W/'checkpoint_final_design.py'),'--message',message],stdout=stream,stderr=subprocess.STDOUT)
  if completed.returncode:raise RuntimeError('Checkpoint/push failed; inspect checkpoint_log.txt')
 finally:
  for child in reversed(suspended):
   try:child.resume()
   except psutil.NoSuchProcess:pass


def execute(command,label,log,physical=False):
 checked_sources();log.parent.mkdir(parents=True,exist_ok=True)
 with log.open('a') as stream:
  process=subprocess.Popen(command,cwd=R,stdout=stream,stderr=subprocess.STDOUT)
  last=-1.;last_commit=time.monotonic()
  while process.poll() is None:
   status(dict(label=label,pid=process.pid,command=command,log=str(log.relative_to(R))))
   if physical:
    saved=json.loads((B/'LIVE_STATUS.json').read_text())['physical']
    hour=max([x['accepted_h'] for x in saved],default=0.)
    if hour>=last+168. and time.monotonic()-last_commit>120.:
     checkpoint(f'Preserve final surface reconstruction accepted through {hour:g}h',process);last=hour;last_commit=time.monotonic()
   time.sleep(15.)
  if process.returncode:raise RuntimeError(label+' runner failed; inspect '+str(log))
 checked_sources();status()


def retained_completion(job):
 """Reuse explicitly inventoried, immutable completed stages without reopening journals."""
 receipt=B/'engineering'/job['id']/'COMPLETED.json'
 if not receipt.exists():return False
 manifest=B/'COMPLETED_STAGE_REUSE.json'
 if not manifest.exists():return False
 records=json.loads(manifest.read_text());entry=records['cases'].get(job['id'])
 if entry is None:return False
 assert hashlib.sha256(receipt.read_bytes()).hexdigest()==entry['receipt_sha256'],'Changed completed-stage receipt'
 data=json.loads(receipt.read_text());assert data['protocol']['job']==job
 assert data['protocol']['source_sha256']==entry['executed_sources']
 assert data['protocol']['runner_sha256']==hashlib.sha256((W/'final_revalidation.py').read_bytes()).hexdigest()
 for record in records['evidence']:
  assert hashlib.sha256((R/record['path']).read_bytes()).hexdigest()==record['sha256'],'Changed reuse evidence'
 print('RETAIN COMPLETE STAGE',job['id'],entry['scope'],flush=True);status();return True


def physical():
 case='cass_cond_gain7_integral_rain';base=B/'physical';base.mkdir(exist_ok=True)
 attempts=sorted(base.glob('attempt*'))
 for folder in attempts:
  result=folder/(case+'.json')
  if result.exists():
   d=json.loads(result.read_text())
   if d['status']=='ok' and d['completed_end_h']==840.:
    atomic(B/'PHYSICAL_COMPLETED.json',dict(folder=str(folder.relative_to(R)),status='ok',completed_end_h=840.,source='Production surface law without monkeypatch; final reference2mm32sector/10mmvertical/.25h profile physics with reconstructed experimental geometry and original thermal-only96h prehistory.'))
    return
   raise RuntimeError('Preserved physical failure needs diagnosis; no silent parameter change: '+str(result))
 out=base/f'attempt{len(attempts)+1:02d}'
 command=[sys.executable,'-u',str(R/'soilsens/experiments/darmstadt/electrical_correction_screen.py'),'--root',str(R),'--out',str(out),'--angular','32','--h-fine','.002','--h-max-y','.01','--dt','.25','--warm-mode','thermal','--warm','96','--cases',case,'--evap-ra','25','--end','840']
 for previous in reversed(attempts):
  state=previous/(case+'_accepted_state.npz');records=previous/(case+'_progress.csv');issue=previous/(case+'_issue_state.npz')
  if state.exists() and records.exists() and issue.exists():
   request=json.loads((previous/'request.json').read_text())
   expected=dict(angular=32,h_fine=.002,h_max_y=.01,dt=.25,warm_mode='thermal',warm=96.,cases=case,evap_ra=25.,end=840.,bed='sand',bed_clay=.01,reference=20.,match_issue_water=False,initial_offset=0.)
   for key,value in expected.items():assert request.get(key)==value,'Physical resume request mismatch: '+key
   with np.load(state,allow_pickle=False) as z:context=json.loads(str(z['metadata_json'].item()))['context']
   bindings=context.get('source_sha256',context.get('sources',{}));assert bindings,'Missing executed-source bindings'
   for relative,sha in bindings.items():assert hashlib.sha256((R/relative).read_bytes()).hexdigest()==sha,'Physical resume source changed: '+relative
   command+=['--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(records),'--resume-issue',str(issue)];break
 execute(command,'physical_reference840h',B/(out.name+'_physical.log'),physical=True)
 result=json.loads((out/(case+'.json')).read_text());atomic(B/'PHYSICAL_COMPLETED.json',dict(folder=str(out.relative_to(R)),status=result['status'],completed_end_h=result['completed_end_h']))


def main():
 import msvcrt
 lock=Path(tempfile.gettempdir())/('soilsens_final_design_'+hashlib.sha256(str(R).encode()).hexdigest()[:16]+'.lock')
 with lock.open('a+b') as handle:
  if handle.tell()==0:handle.write(b'0');handle.flush()
  handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
  try:
   all_jobs=jobs()
   # A single numerical process at a time. Gate physics after the short production-equivalence cases.
   for index,job in enumerate(all_jobs):
    if not retained_completion(job):execute([sys.executable,'-u',str(W/'final_revalidation.py'),'--job',job['id']],job['id'],B/'logs'/(job['id']+'.log'))
    if index in [0,3,5,6,7,8,9]:checkpoint('Checkpoint final-design revalidation '+job['id'])
    if index==5:physical();checkpoint('Checkpoint final production840h surface reconstruction')
   atomic(B/'ENGINEERING_COMPLETED.json',dict(requested=len(all_jobs),completed=len(all_jobs)))
   status();checkpoint('Preserve completed final-design targeted experiment stage')
  except BaseException as error:
   atomic(B/'CAMPAIGN_INTERRUPTED.json',dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),error=repr(error),resume='Run this same final_design_campaign.py. Completed engineering requests skip; candidate journals restore; physical resumes latest accepted source-bound state into a new attempt folder.'))
   raise
  finally:handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)


if __name__=='__main__':main()
