from pathlib import Path
import hashlib,json,os
import numpy as np
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217';out=b/'verification';out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
index={}
for folder,_,files in os.walk(r):
 if any(x in Path(folder).parts for x in ['.git','__pycache__','.pytest_cache']):continue
 for name in files:
  if name.endswith('.py'):
   p=Path(folder)/name;index.setdefault(sha(p),[]).append(str(p.relative_to(r)))
references=[]
def walk(v,source):
 if isinstance(v,list):
  for x in v:walk(x,source)
 elif isinstance(v,dict):
  for k,x in v.items():
   if k in ['source_sha256','physics_source_sha256','sha256'] and isinstance(x,dict):
    for file,digest in x.items():
     if str(file).endswith('.py'):references.append(dict(record=source,file=file,sha256=digest))
   if k=='assessment_source_sha256' and isinstance(x,str):references.append(dict(record=source,file='soilsens/src/assessment/coupled_service.py',sha256=x))
   walk(x,source)
for p in b.rglob('*.json'):
 if p.is_relative_to(out):continue
 walk(json.loads(p.read_text(encoding='utf-8-sig')),str(p.relative_to(r)))
for p in b.rglob('*_state.npz'):
 try:
  with np.load(p,allow_pickle=False) as z:
   if 'metadata_json' in z:walk(json.loads(str(z['metadata_json'].item())),str(p.relative_to(r)))
 except (PermissionError,FileNotFoundError):continue
missing=[x for x in references if x['sha256'] not in index]
(out/'executed_source_references.json').write_text(json.dumps(references,indent=2))
(out/'executed_source_catalogue.json').write_text(json.dumps({d:index[d] for d in sorted({x['sha256'] for x in references}) if d in index},indent=2))
(out/'missing_sources.json').write_text(json.dumps(missing,indent=2))
historical=r/'soilsens/results/darmstadt/resumed_20261217/final_verification/Final_File_Manifest.json'
old=json.loads(historical.read_text());changed=[x['path'] for x in old if sha(r/x['path'])!=x['sha256']]
receipt=dict(source_references=len(references),unique_source_hashes=len(set(x['sha256'] for x in references)),missing=missing,historical_files_checked=len(old),historical_files_changed=changed,tests='177 passed; numerical_tests_177.txt',scope='In-flight result directories may still add records; complete numerical comparisons require completed_end_h=requested_end_h. No formal field validation.')
(out/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt));assert not missing and not changed
