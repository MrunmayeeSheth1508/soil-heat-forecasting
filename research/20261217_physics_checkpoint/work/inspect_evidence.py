from pathlib import Path
import json, csv, hashlib, collections, difflib, zipfile
import pandas as pd

BASE = Path(r'C:\Users\jtani\.gemini\antigravity\scratch')
R = BASE / 'soil-heat-forecasting'
OUT = Path('work')

def show(rel, cols=None, filt=None, n=40):
    p = R / rel
    print('\nFILE', rel)
    if p.suffix == '.json':
        print(p.read_text(encoding='utf-8')); return
    d = pd.read_csv(p)
    print('shape', d.shape, 'columns', list(d.columns))
    if filt is not None: d = filt(d)
    if cols is not None: d = d[[c for c in cols if c in d]]
    print(d.head(n).to_string(index=False))

show('soilsens/results/forecast/population_attrition.csv')
show('soilsens/results/forecast/purged/purged_audit.json')
show('soilsens/results/forecast/common_mask/eval_all_overall.csv')
show('soilsens/results/darmstadt/mf_iii_summary_base2.csv', ['bed','mode','status','sheath_MAE_C','sheath_RMSE_C','sheath_bias_C','n_scored','moisture_MAE','measured_drying_drop','model_drying_drop'])
show('soilsens/results/darmstadt/mf_iii_summary_fp_base.csv', ['bed','mode','sheath_MAE_C','sheath_bias_C','moisture_MAE','prescribed_fraction_clipped'])
show('soilsens/results/darmstadt/mf_iii_summary_prescribed.csv', ['bed','mode','sheath_MAE_C','sheath_bias_C','moisture_MAE','prescribed_fraction_clipped','prescribed_valid_range'])
show('soilsens/results/darmstadt/hypothesis_summary.csv')

for name in ['pilot','expanded','expanded2','phase45']:
    p=R/f'soilsens/results/coupled/{name}.jsonl'
    if not p.exists(): continue
    data=[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
    print('RUN COUNTS',name,len(data),'unique ids',len({v['id'] for v in data}),'statuses',dict(collections.Counter(v['status'] for v in data)))
    if name=='phase45':
        print('GROUPS',json.dumps({g:dict(collections.Counter(v['status'] for v in data if v.get('group')==g)) for g in sorted({str(v.get('group')) for v in data})}))

pkg=R/'SoilSens_Ampacity_Dataset'
for zname in ['SoilSens_Ampacity_Dataset_v1.0.zip','SoilSens_Ampacity_Dataset_v1.1.zip']:
    with zipfile.ZipFile(R/zname) as z:
        entries=[x for x in z.infolist() if not x.is_dir()]
        q=next((x.filename for x in entries if x.filename.endswith('Quality_Flags.csv')),None)
        print('ZIP',zname,'files',len(entries),'integrity',z.testzip(),'flags rows',len(pd.read_csv(z.open(q))) if q else None)

from openpyxl import load_workbook
paths=[BASE/'ampacity/data/Data_CableTestSite_VerschaffelDrefkeetal2021.xlsx',BASE/'ampacity/data/darmstadt_cable_experiment.xlsx',BASE/'ampacity/user_downloads/Ampacity_Downloads/cable_experiment.xlsx',R/'proposal/data/Data_CableTestSite_VerschaffelDrefkeetal2021.xlsx']
for p in paths:
    print('WORKBOOK',p,hashlib.sha256(p.read_bytes()).hexdigest())
    try:
        w=load_workbook(p,read_only=True,data_only=True)
        print([(s.title,s.max_row,s.max_column) for s in w]);w.close()
    except Exception as e:
        print('UNREADABLE WORKBOOK',type(e).__name__,str(e),'bytes',p.stat().st_size,'prefix',repr(p.read_bytes()[:120]))

mapping=pd.read_csv('outputs/source_reconciliation.csv').fillna('')
logs=[]
for _,row in mapping[mapping.status=='same_name_different'].iterrows():
    p=BASE/row.source_root/row.source_path
    matches=row.repo_matches.split(' | ')
    canonical=next((m for m in matches if not m.startswith('workspace\\')),matches[0])
    q=R/canonical
    a=p.read_text(encoding='utf-8-sig',errors='replace').splitlines();b=q.read_text(encoding='utf-8-sig',errors='replace').splitlines()
    d=list(difflib.unified_diff(a,b,fromfile=str(p),tofile=str(q),n=1))
    logs.extend(d)
    print('DIFF',row.source_root,row.source_path,'changed lines',sum(s.startswith(('+','-')) for s in d[2:]))
(OUT/'external_diffs.txt').write_text('\n'.join(logs),encoding='utf-8')
