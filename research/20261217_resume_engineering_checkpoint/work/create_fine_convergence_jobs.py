from pathlib import Path
import json
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217';batch=b/'fine_convergence';batch.mkdir(exist_ok=False)
jobs=[]
for name,sectors,h,dt in [('sand_angular32_h1',32,.001,.5),('sand_angular64_h1',64,.001,.5),('sand_angular32_h2_dt025',32,.002,.25)]:
 jobs.append(dict(id=name,args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(r),'--out',str(b/name),'--angular',str(sectors),'--h-fine',str(h),'--dt',str(dt),'--cases','cass_cond_gain7_integral','--end','840']))
(batch/'jobs.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
