"""Resume unfinished requests after runtime process loss; never repeat completed cases."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime,os
import numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217'
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%H%M%S');recovery=B/('recovery_'+stamp);recovery.mkdir()
runner=Path(__file__).parents[1]/'run_continuation_batch.py'
commands=[]
for kind in ['fixed','rating']:
 folder=recovery/kind;folder.mkdir();jobs=json.loads((B/f'engineering_population/{kind}_batch/jobs.json').read_text())
 todo=[j for j in jobs if not (B/'engineering_population/runs'/j['id']/'COMPLETED.json').exists()]
 (folder/'jobs.json').write_text(json.dumps(todo,indent=2));commands.append((kind,folder,3))
folder=recovery/'physical';folder.mkdir();old=B/'physical_surface_v2/rain_ra25_y10mm';case='cass_cond_gain7_integral_rain';state=old/(case+'_accepted_state.npz')
# Select the most advanced accepted compatible grid state, never a full rerun.
candidates=[]
for directory in [old,*B.glob('fine10mm_continued_*')]:
 try:
  candidate=directory/(case+'_accepted_state.npz')
  with np.load(candidate) as archive:hour=float(archive['t_h'])
  candidates.append((hour,directory,candidate))
 except Exception:pass
_,old,state=max(candidates,key=lambda v:v[0])
out=B/('fine10mm_continued_'+stamp)
args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(out),'--angular','8','--h-fine','.004','--h-max-y','.01','--dt','.5','--warm-mode','thermal','--cases',case,'--evap-ra','25','--end','840',
 '--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(old/(case+'_progress.csv')),'--resume-issue',str(old/(case+'_issue_state.npz'))]
closed=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(B/('closed20mm_'+stamp)),'--angular','8','--h-fine','.004','--h-max-y','.02','--dt','.5','--warm-mode','thermal','--cases','cass_cond_gain7_integral','--end','840']
previous=[]
for directory in B.glob('closed20mm_*'):
 try:
  candidate=directory/'cass_cond_gain7_integral_accepted_state.npz'
  with np.load(candidate) as archive:hour=float(archive['t_h'])
  previous.append((hour,directory,candidate))
 except Exception:pass
if previous:
 _,directory,candidate=max(previous,key=lambda v:v[0])
 closed+=['--resume-state',str(candidate),'--resume-sha',hashlib.sha256(candidate.read_bytes()).hexdigest(),'--resume-records',str(directory/'cass_cond_gain7_integral_progress.csv'),'--resume-issue',str(directory/'cass_cond_gain7_integral_issue_state.npz')]
jobs=[dict(id='fine10mm_continued',args=args),dict(id='closed20mm',args=closed)]
(folder/'jobs.json').write_text(json.dumps(jobs,indent=2));commands.append(('physical',folder,2))
processes=[]
for kind,folder,workers in commands:
 log=open(folder/'batch.log','w');cmd=[sys.executable,'-u',str(runner),'--root',str(R),'--jobs',str(folder/'jobs.json'),'--workers',str(workers)]
 p=subprocess.Popen(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT);processes.append((p,log))
manifest=dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),recovery=str(recovery),processes=[p.pid for p,_ in processes],
 scope='Tool runtime terminated previous detached workers. Completed physical/training/results preserved. Engineering resumes identical journals;10mm field resumes accepted state. No completed cases rerun.')
(B/'ACTIVE_EXECUTION.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
for p,log in processes:p.wait();log.close()
print('ALL_QUEUES_FINISHED',flush=True)
