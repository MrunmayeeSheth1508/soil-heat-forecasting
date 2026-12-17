from pathlib import Path
import re,json,csv
out=Path('outputs')
for p in out.glob('*.md'):
    text=p.read_text(encoding='utf8')
    local=[]
    for target in re.findall(r'\]\(([^)]+)\)',text):
        if not target.startswith(('http://','https://','#')) and not (out/target).exists():local.append(target)
    print(p.name,'words',len(text.split()),'missing local links',local)
s=json.loads((out/'source_snapshot.json').read_text())
print('snapshot',s['commit'],'counts',s['inventory_counts'])
print('reconciliation rows',len(list(csv.DictReader(open(out/'source_reconciliation.csv',encoding='utf8')))))
