from pathlib import Path
import json
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217';batch=b/'resume_engineering';batch.mkdir(exist_ok=False)
jobs=[]
script='soilsens/experiments/coupled/corrected_engineering.py'
def add(name,options):jobs.append(dict(id=name,args=[script,'--root',str(r),'--out',str(b/('resumed_engineering_'+name)),*map(str,options)]))
add('persistence_previous_corr',['--set','modes','--mode','persistence','--variants','corr'])
for mode in ['trained_forecast','observed_future','persistence']:
 add('angular_'+mode,['--set','modes','--mode',mode,'--variants','corr','--angular',8,'--liquid-face','integral'])
add('angular_ducted',['--set','installations','--arrangement','single_ducted','--variants','corr','--angular',8,'--liquid-face','integral'])
for case in ['residual1003','warm48','warm144','pm','trefoil','balanced','kminus15','kplus15']:
 jobs.append(dict(id=case,args=['soilsens/experiments/coupled/engineering_extensions.py','--root',str(r),'--out',str(b/('resumed_extensions_'+case)),'--case',case]))
add('angular_stress',['--set','stress','--variants','corr','--angular',8,'--liquid-face','integral'])
(batch/'jobs.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
print('Only incomplete engineering cases:',len(jobs))
