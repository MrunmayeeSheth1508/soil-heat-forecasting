from pathlib import Path
import json,shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
shutil.copy2(Path(__file__).with_name('engineering_extensions.py'),r/'soilsens/experiments/coupled/engineering_extensions.py')
b=r/'soilsens/results/darmstadt/continuation_20261217';out=b/'batch2';out.mkdir()
jobs=[dict(id=c,args=['soilsens/experiments/coupled/engineering_extensions.py','--root',str(r),'--out',str(b/('extensions_'+c)),'--case',c]) for c in ['residual1001','residual1002','residual1003','warm48','warm144','pm','trefoil','balanced','kminus15','kplus15']]
(out/'jobs.json').write_text(json.dumps(jobs,indent=2))
