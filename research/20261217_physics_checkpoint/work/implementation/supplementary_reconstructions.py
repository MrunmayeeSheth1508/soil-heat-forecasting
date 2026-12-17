"""Untuned supplementary thermal checks; cross-run moisture remains a scenario."""
from pathlib import Path
import sys,json,copy,argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True,help='New, nonexistent result directory')
args=parser.parse_args()
ROOT=args.root.resolve()
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
import reconstruct_darmstadt as D
import pandas as pd
OUT=args.out.resolve();OUT.mkdir(exist_ok=False,parents=True)
D.OUT=OUT
base=D.base_cfg
def build(*args,**kw):
    cfg=base(*args,**kw)
    if cfg['case_id'].startswith('MF_IV'):
        cfg['installation']['backfill']['width_m']['value']=6.
        cfg['installation']['backfill']['width_m']['source']='Primary Figure 2 transverse width 6 m; moisture remains a cross-run scenario'
        cfg['domain']['cross_section']['x_min_m']['value']=-3.
        cfg['domain']['cross_section']['x_max_m']['value']=3.
    return cfg
D.base_cfg=build
report={};tables=[]
for name,fn in [('SF_V_VI',D.sf_runs),('MF_IV_silt',D.mf_iv_runs)]:
    try:
        data,_=fn(quick=True);data.to_csv(OUT/(name+'.csv'),index=False);tables.append(data)
        report[name]=dict(status='completed',rows=len(data),scope='Thermal reconstruction only; no same-run moisture data; no fitted grout/contact/loss multiplier')
    except Exception as e:report[name]=dict(status='failed',error=repr(e))
if tables:pd.concat(tables,ignore_index=True).to_csv(OUT/'summary.csv',index=False)
(OUT/'status.json').write_text(json.dumps(report,indent=2))
(OUT/'ASSUMPTIONS.txt').write_text('\n'.join(D.ASSUMPTIONS))
print(json.dumps(report),flush=True)
