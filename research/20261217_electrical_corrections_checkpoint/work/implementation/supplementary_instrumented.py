"""Observable, checkpointed supplementary thermal verification; no fitting."""
from pathlib import Path
import sys,json,time,copy
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
import reconstruct_darmstadt as D
import cross_section_thermal_solver as X
import pandas as pd
OUT=Path('work/implementation/supplementary_instrumented').resolve();OUT.mkdir(exist_ok=True,parents=True)
D.OUT=OUT
base=D.base_cfg;simulate=X.simulate;counter=[0]
def build(*args,**kw):
    cfg=base(*args,**kw)
    if cfg['case_id'].startswith('MF_IV'):
        cfg['installation']['backfill']['width_m']['value']=6.
        cfg['installation']['backfill']['width_m']['source']='Primary Figure 2 transverse width 6 m; moisture remains a cross-run scenario'
        cfg['domain']['cross_section']['x_min_m']['value']=-3.
        cfg['domain']['cross_section']['x_max_m']['value']=3.
    return cfg
D.base_cfg=build
def checkpoint(cfg,**kwargs):
    index=counter[0];counter[0]+=1
    path=OUT/f'case_{index:02d}.pkl'
    print('START',index,cfg['case_id'],flush=True)
    if path.exists():
        print('RESUME trusted local checkpoint',index,flush=True)
        return pd.read_pickle(path)
    started=time.time();result=simulate(cfg,**kwargs);result.to_pickle(path)
    info=dict(index=index,case_id=cfg['case_id'],elapsed_s=time.time()-started,steps=len(result),
              max_energy_residual_J_per_m=float(result.energy_balance_residual_J_per_m.abs().max()),
              generated_J_per_m=result.attrs['total_generated_J_per_m'])
    (OUT/f'case_{index:02d}.json').write_text(json.dumps(info,indent=2))
    print('DONE',json.dumps(info),flush=True)
    return result
X.simulate=checkpoint
report={};tables=[]
for name,fn in [('SF_V_VI',D.sf_runs),('MF_IV_silt',D.mf_iv_runs)]:
    try:
        data,_=fn(quick=True);data.to_csv(OUT/(name+'.csv'),index=False);tables.append(data)
        report[name]=dict(status='completed',rows=len(data),scope='Thermal reconstruction only; cross-run moisture scenarios; no fit')
    except Exception as e:
        report[name]=dict(status='failed',error=repr(e));print('FAIL',name,repr(e),flush=True)
    (OUT/'status.json').write_text(json.dumps(report,indent=2))
if tables:pd.concat(tables,ignore_index=True).to_csv(OUT/'summary.csv',index=False)
print('FINAL',json.dumps(report),flush=True)
