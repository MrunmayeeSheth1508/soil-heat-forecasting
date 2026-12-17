from pathlib import Path
import hashlib,json
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
batch=b/'resume_physical';batch.mkdir(exist_ok=False)
queue=json.loads((b/'RESUME_QUEUE.json').read_text(encoding='utf8'));jobs=[];skipped=[]
def setarg(args,key,value):
 if key in args:args[args.index(key)+1]=str(value)
 else:args += [key,str(value)]
for job in queue:
 if job['subprocess_complete']:skipped.append(job['id']);continue
 args=job['command'].copy();script=args[0]
 if '/darmstadt/' not in script:continue
 original=r/job['output'];variants=[]
 if script.endswith('electrical_correction_screen.py'):
  cases=args[args.index('--cases')+1].split(',');variants=[(c,None) for c in cases]
 else:
  loads=args[args.index('--loads')+1].split(',')
  variants=[(f'mfiv_{load}_{bed}_corr',bed) for load in loads for bed in ['sand','silt','loam','fbf']]
 for name,bed in variants:
  final=original/(name+'.json')
  if final.exists():skipped.append(job['id']+'/'+name);continue
  cmd=args.copy();ident=job['id']+'_'+(bed or 'continued');dest=b/('continued_'+ident)
  setarg(cmd,'--out',dest)
  if bed:setarg(cmd,'--beds',bed)
  else:setarg(cmd,'--cases',name)
  state=next((s for s in job['states'] if Path(s['path']).name==name+'_accepted_state.npz'),None)
  if state:
   path=r/state['path'];actual=hashlib.sha256(path.read_bytes()).hexdigest();assert actual==state['sha256']
   for key,value in [('--resume-state',path),('--resume-sha',actual),('--resume-records',original/(name+'_progress.csv')),('--resume-issue',original/(name+'_issue_state.npz'))]:setarg(cmd,key,value)
  jobs.append(dict(id=ident,args=cmd,resume_t_h=state['t_h'] if state else None,reason='Continue accepted checkpoint' if state else 'Previously unstarted case or no persisted prehistory; completed cases skipped'))
(batch/'jobs.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
(batch/'SKIPPED_COMPLETED.json').write_text(json.dumps(skipped,indent=2),encoding='utf8')
print([(j['id'],j['resume_t_h']) for j in jobs])
