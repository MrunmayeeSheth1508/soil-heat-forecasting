from pathlib import Path
import psutil,json,hashlib,numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';old=B/'physical_surface_v2/rain_ra25_y10mm';case='cass_cond_gain7_integral_rain'
state=old/(case+'_accepted_state.npz');p=psutil.Process(3576);cmd=p.cmdline()
assert any(Path(v).name=='electrical_correction_screen.py' for v in cmd) and any('rain_ra25_y10mm' in v for v in cmd)
p.terminate();p.wait(timeout=20)
with np.load(state) as z:t=float(z['t_h'])
out=B/'surface_followup';out.mkdir(exist_ok=True)
args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(out/'fine10mm_continued'),'--angular','8','--h-fine','.004','--h-max-y','.01','--dt','.5','--warm-mode','thermal','--cases',case,'--evap-ra','25','--end','840',
 '--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(old/(case+'_progress.csv')),'--resume-issue',str(old/(case+'_issue_state.npz'))]
closed=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(R),'--out',str(out/'closed20mm'),'--angular','8','--h-fine','.004','--h-max-y','.02','--dt','.5','--warm-mode','thermal','--cases','cass_cond_gain7_integral','--end','840']
(out/'jobs.json').write_text(json.dumps([dict(id='fine10mm_continued',args=args),dict(id='closed20mm',args=closed)],indent=2))
(out/'MIGRATION.json').write_text(json.dumps(dict(accepted_hour=t,source_state=str(state),sha256=hashlib.sha256(state.read_bytes()).hexdigest(),
 reason='Original1cm run spent over900additional CPU seconds without advancing its24h checkpoint beyond504h. Preserve accepted prefix and continue with bounded nested Newton work; unchanged governing equations, configuration, material signatures and acceptance tolerances. Any numerical refusal remains a failure, not complete convergence evidence.'),indent=2))
print('Preserved and prepared continuation from',t)
