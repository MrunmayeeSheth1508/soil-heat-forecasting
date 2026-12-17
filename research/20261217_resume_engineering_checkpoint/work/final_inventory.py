from pathlib import Path
import csv,hashlib,collections,json,subprocess,zipfile

B=Path(r'C:\Users\jtani\.gemini\antigravity\scratch')
R=B/'soil-heat-forecasting'
exclude={'.git','__pycache__','.pytest_cache','.venv','node_modules'}
def files(p):return [q for q in p.rglob('*') if q.is_file() and not exclude.intersection(q.relative_to(p).parts)]
rf=files(R); bysize=collections.defaultdict(list)
for q in rf:bysize[q.stat().st_size].append(q)
cache={}
def sha(p):
    if p not in cache:cache[p]=hashlib.sha256(p.read_bytes()).hexdigest()
    return cache[p]
rows=list(csv.DictReader(open('outputs/source_reconciliation.csv',encoding='utf8')))
for row in rows:
    p=B/row['source_root']/row['source_path'];row['source_sha256']=sha(p)
    if row['status']=='unique_name':
        m=[q for q in bysize[p.stat().st_size] if sha(q)==sha(p)]
        if m:
            row['status']='identical_under_other_name';row['repo_matches']=' | '.join(str(q.relative_to(R)) for q in m)
with open('outputs/source_reconciliation.csv','w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)

tracked=set(subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only','HEAD'],text=True).splitlines())
inv=[]
for name in ['ampacity','soil_review_package','soil-heat-forecasting']:
    root=B/name
    for p in files(root):
        rel=p.relative_to(root).as_posix()
        inv.append(dict(source_root=name,relative_path=rel,bytes=p.stat().st_size,extension=p.suffix.lower(),git_tracked_at_head=(rel in tracked) if name=='soil-heat-forecasting' else '',content_read_status='inventoried; review described in Stage 1 reports'))
with open('outputs/file_inventory.csv','w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=inv[0].keys());w.writeheader();w.writerows(inv)
print('INVENTORY',dict(collections.Counter(x['source_root'] for x in inv)))
for name in ['ampacity','soil_review_package']:print('SOURCE RECONCILIATION',name,dict(collections.Counter(x['status'] for x in rows if x['source_root']==name)))
print('TRACKED',len(tracked))
print('UNIQUE REVIEW', [x for x in rows if x['source_root']=='soil_review_package' and x['status']=='unique_name'])
print('GIT STATUS',subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True))

counts={}
for p in (R/'soilsens/results/coupled').glob('*.jsonl'):
    try:
        d=[json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()]
        counts[p.name]=dict(rows=len(d),statuses=dict(collections.Counter(x.get('status') for x in d)))
    except Exception:pass
manifest=dict(repository='https://github.com/Tanishi1/soil-heat-forecasting',commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),tracked_files=len(tracked),inventory_counts=dict(collections.Counter(x['source_root'] for x in inv)),external_reconciliation={name:dict(collections.Counter(x['status'] for x in rows if x['source_root']==name)) for name in ['ampacity','soil_review_package']},v4_sha256=sha(Path(r'C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf')),run_counts=counts,tests=dict(passed=104,warnings=3,duration_seconds=45.47),source_modifications=False)
Path('outputs/source_snapshot.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
