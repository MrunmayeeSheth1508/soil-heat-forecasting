from pathlib import Path
import json
b=Path('soilsens/results/darmstadt/continuation_20261217')
for d in sorted(b.glob('resumed_*')):
 checkpoints=list(d.rglob('latest.json'));complete=0;active=[]
 for p in checkpoints:
  try:j=json.loads(p.read_text(encoding='utf8'))
  except Exception:continue
  complete+=int(j['complete'])
  if not j['complete']:active.append((p.parent.name,j['t_h']))
 print(d.name,'saved',len(checkpoints),'complete',complete,'active',active)
