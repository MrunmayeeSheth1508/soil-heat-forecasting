from pathlib import Path
p=Path(__file__).parent/'sustain_framework.py';s=p.read_text()
start="out=B/('fine10mm_continued_'+stamp)"
insert='''# Select the most advanced accepted compatible grid state, never a full rerun.
candidates=[]
for directory in [old,*B.glob('fine10mm_continued_*')]:
 try:
  candidate=directory/(case+'_accepted_state.npz')
  with np.load(candidate) as archive:hour=float(archive['t_h'])
  candidates.append((hour,directory,candidate))
 except Exception:pass
_,old,state=max(candidates,key=lambda v:v[0])
'''
s=s.replace(start,insert+start)
needle="(folder/'jobs.json').write_text(json.dumps([dict(id='fine10mm_continued',args=args),dict(id='closed20mm',args=closed)],indent=2));commands.append(('physical',folder,2))"
replace='''previous=[]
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
(folder/'jobs.json').write_text(json.dumps(jobs,indent=2));commands.append(('physical',folder,2))'''
assert needle in s;s=s.replace(needle,replace);p.write_text(s)
print('Supervisor now resumes the newest accepted surface-grid states')
