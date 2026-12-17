from pathlib import Path
import csv,hashlib,collections,ast,json
base=Path(r'C:\Users\jtani\.gemini\antigravity\scratch')
repo=base/'soil-heat-forecasting'
def files(root):
    return [p for p in root.rglob('*') if p.is_file() and not any(a in {'.git','__pycache__','.pytest_cache','.venv','node_modules'} for a in p.parts)]
rfiles=files(repo)
byname=collections.defaultdict(list)
for p in rfiles: byname[p.name].append(p)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for name in ['ampacity','soil_review_package']:
    for p in files(base/name):
        candidates=byname[p.name]
        same=[q for q in candidates if q.stat().st_size==p.stat().st_size and sha(q)==sha(p)]
        rows.append({'source_root':name,'source_path':str(p.relative_to(base/name)),'bytes':p.stat().st_size,'status':'identical_in_repo' if same else 'same_name_different' if candidates else 'unique_name','repo_matches':' | '.join(str(q.relative_to(repo)) for q in (same or candidates))})
with open('outputs/source_reconciliation.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for name in ['ampacity','soil_review_package']:
    sub=[r for r in rows if r['source_root']==name]
    print(name,dict(collections.Counter(r['status'] for r in sub)))
    for r in sub:
        if r['status']!='identical_in_repo' and Path(r['source_path']).suffix in {'.md','.py','.txt','.pdf','.xlsx','.xls'}:print(r)
print('REPO FILES',len(rfiles),'BY TOP LEVEL',dict(collections.Counter(p.relative_to(repo).parts[0] for p in rfiles)))
print('CODE STRUCTURE')
for p in sorted(rfiles):
    rel=p.relative_to(repo).as_posix()
    if p.suffix=='.py' and (rel.startswith(('soilsens/src/','soilsens/experiments/','soilsens/tests/','proposal/code/'))):
        try:
            tree=ast.parse(p.read_text(encoding='utf-8-sig'))
            names=[f'{n.name}@{n.lineno}' for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef))]
            print(rel,p.stat().st_size,','.join(names))
        except Exception as e: print(rel,type(e).__name__)
