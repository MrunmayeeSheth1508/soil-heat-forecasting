from pathlib import Path
import subprocess,sys,json,hashlib,os
from concurrent.futures import ThreadPoolExecutor,as_completed
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';O=B/'surface_timestep_screen';O.mkdir(exist_ok=True)
old=B/'fine10mm_continued_151905';case='cass_cond_gain7_integral_rain';state=old/(case+'_final_state.npz')
jobs=[]
for dt in [.25,.125]:
 name='dt'+str(dt).replace('.','p');out=O/name
 args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(out),'--angular','8','--h-fine','.004','--h-max-y','.01','--dt',str(dt),'--warm-mode','thermal','--cases',case,'--evap-ra','25','--end','516',
  '--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(old/(case+'.csv')),'--resume-issue',str(old/(case+'_issue_state.npz'))]
 jobs.append(dict(id=name,args=args))
(O/'jobs.json').write_text(json.dumps(jobs,indent=2))
(O/'protocol.json').write_text(json.dumps(dict(hypothesis='Smaller outer steps reduce nonlinear hydraulic/coupling retries on the1cm vertical grid',start_h=510.5,end_h=516,changes=['outer timestep only'],unchanged=['grid','initial accepted state','constitutive laws','loading','rainfall','evaporation','validity/conservation tolerances','4096 Newton-system budget per outer step'],scope='Short numerical screen; no comparison of prefix accuracy against full840h reconstruction.'),indent=2))
def run(job):
 if (O/job['id']/ (case+'.json')).exists():return
 with (O/(job['id']+'.log')).open('w') as log:
  p=subprocess.run([sys.executable,'-u',*job['args']],cwd=R,env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1'),stdout=log,stderr=subprocess.STDOUT)
 return dict(id=job['id'],exit_code=p.returncode)
with ThreadPoolExecutor(max_workers=2) as pool:
 for f in as_completed([pool.submit(run,j) for j in jobs]):print(f.result(),flush=True)
