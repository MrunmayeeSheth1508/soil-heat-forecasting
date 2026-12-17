"""Matched population evaluation with frozen environment arrays and case restart.

Forecast preparation is a separate process: numerical workers do not import
Torch or read any future observations except the declared retrospective mode.
"""
from pathlib import Path
import argparse,hashlib,json,os,sys,time
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('MKL_NUM_THREADS','1')
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
STAGE=ROOT/'soilsens/results/framework_20261217';OUT=STAGE/'engineering_population'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic(value,path):
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w') as stream:stream.write(json.dumps(value,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)


def prepare():
    import functools,torch
    torch.set_num_threads(1)
    from soilsens.src.forecasting import inference as I,data as D
    from soilsens.src.forecasting.registered_models import manifest
    from soilsens.src.physics import environment as E
    from soilsens.experiments.coupled.framework_service import service; S=service()
    OUT.mkdir(exist_ok=True)
    if (OUT/'specs.json').exists():raise ValueError('Prepared population already exists; retain it or use a new stage directory')
    D.load_arrays=functools.lru_cache(maxsize=1)(D.load_arrays)
    selected=json.loads((ROOT/'soilsens/models/verified/registry.json').read_text())['selected_replicated_variant']
    modes=[('fixed_reference','persistence'),('persistence','persistence'),('trained_forecast','STAT_DIURNAL'),
           ('trained_forecast','COND_GLOBAL'),('trained_forecast','LGBMp_V3'),('trained_forecast',selected+'+PM'),
           ('trained_forecast',selected),('trained_forecast',selected+'+VM'),('observed_future','persistence')]
    population=pd.read_csv(ROOT/'soilsens/results/coupled/case_strata.csv');specs=[];preflight=[];cases=[]
    for index,row in population.iterrows():
        station,issue=row.station,row.issue;caseid=f'{index:02d}_{station}_{pd.Timestamp(issue):%Y%m%d}'
        folder=OUT/caseid;folder.mkdir(exist_ok=True);histories=set();valid=True;local=[]
        for mode,model in modes:
            label=mode if mode!='trained_forecast' else model;identifier=caseid+'__'+label
            path=folder/(label+'.npz');status='admissible';error=None
            try:
                fc=I.forecast_issue(station,issue,model);env=E.build_environment(fc,mode,pre_h=96)
                E.validate_material_environment(env,S.hyd('sand',vapour_model='cass_saito',clay_fraction=.01,dry_endpoint_head_m=-1e5))
                if env.T.min()<0:raise ValueError('Frozen background is outside the implemented unfrozen coupled physics')
                history=env.t_h<=0;future=~history
                historysha=hashlib.sha256(b''.join(v.tobytes() for v in [env.T[:,history],env.theta[:,history],env.rain_mm_h[history]])).hexdigest();histories.add(historysha)
                provenance=dict(environment=env.provenance,flags=env.flags,history_sha256=historysha,
                    model=manifest(model) if model.split('+')[0].startswith(('GRUr_','GRUp_','LGBMp_')) else dict(model=model,baseline_metadata=fc.get('baseline_metadata')),
                    source_sha256={name:sha(ROOT/name) for name in ['soilsens/src/forecasting/inference.py','soilsens/src/forecasting/registered_models.py','soilsens/src/forecasting/operational_baselines.py','soilsens/src/physics/environment.py']})
                np.savez_compressed(path,t_h=env.t_h,T=env.T,theta=env.theta,rain=env.rain_mm_h)
                atomic(provenance,path.with_suffix('.json'))
                eT=env.T[:,future].T-fc['recorded_T'];eM=env.theta[:,future].T-fc['recorded_M']
                stats=dict(T_MAE=float(np.nanmean(abs(eT))),T_RMSE=float(np.sqrt(np.nanmean(eT**2))),T_bias=float(np.nanmean(eT)),M_MAE=float(np.nanmean(abs(eM))),M_RMSE=float(np.sqrt(np.nanmean(eM**2))))
            except Exception as exc:
                status='material_environment_incompatible' if isinstance(exc,E.MaterialEnvironmentIncompatible) else 'unsupported_environment'
                error=repr(exc);valid=False;stats={}
            preflight.append(dict(case_id=caseid,station=station,issue=issue,stratum=row.stratum,mode=mode,model=model,status=status,error=error,**stats))
            if status=='admissible':local.append(dict(id=identifier,case_id=caseid,station=station,issue=issue,stratum=row.stratum,mode=mode,model=model,environment=str(path.relative_to(ROOT)),environment_sha256=sha(path),label=label))
        if len(histories)>1:raise ValueError('Forecast modes do not share the same observed initial history')
        cases.append(dict(case_id=caseid,station=station,issue=issue,stratum=row.stratum,matched_admissible=valid))
        # Preserve individually admissible cases; matched primary analysis uses
        # only the intersection. No replacement based on temperature accuracy.
        specs+=local
        print('PREPARED',caseid,'matched',valid,flush=True)
    pd.DataFrame(preflight).to_csv(OUT/'environment_preflight.csv',index=False)
    pd.DataFrame(cases).to_csv(OUT/'case_admissibility.csv',index=False)
    common={c['case_id'] for c in cases if c['matched_admissible']};rating_cases=[]
    for group in ['dry','hot','moist','ordinary','rain']:
        candidates=[c for c in cases if c['case_id'] in common and c['stratum']==group]
        if candidates:rating_cases.append(candidates[0]['case_id'])
    requests=[]
    for spec in specs:
        if spec['case_id'] not in common:continue
        # Fixed-current population first; whole-horizon ratings on a declared
        # first-admissible-per-stratum subset, selected before solver outcomes.
        for kind in ['fixed']+(['rating'] if spec['case_id'] in rating_cases else []):
            job=dict(spec,kind=kind,job_id=spec['id']+'__'+kind)
            requests.append(job)
    atomic(requests,OUT/'specs.json')
    for kind,workers in [('fixed',3),('rating',3)]:
        batch=OUT/(kind+'_batch');batch.mkdir(exist_ok=True)
        jobs=[dict(id=s['job_id'],args=['soilsens/experiments/coupled/framework_engineering.py','--job',s['job_id']]) for s in requests if s['kind']==kind]
        atomic(jobs,batch/'jobs.json')
    atomic(dict(selected_model=selected,rating_case_ids=rating_cases,matched_case_ids=sorted(common),
        physical_profile='sand_study_angular_integral_v1',material_scope='Identical specified sand installation scenario at station environments; not station soil-property identification',
        fixed_current_A=750.,prior_current_A=250.,pre_h=96,horizon_h=72,temperature_limit_C=90.,fixed_dt_h=.25,
        rating_dt_h=1.,rating_verification_dt_h=.25,selection='Original20-case stratified list retained. Common admissibility across all9modes. First admissible case per stratum selected before physical outcomes.',
        historical_expanded='Original expanded/expanded2 files remain historical, different physical configuration and execution defects; new population is their corrected matched continuation, not an append of incomparable scores.'),OUT/'protocol.json')


def work(identifier):
    from soilsens.experiments.coupled.replay_lock import replay_lock
    folder=OUT/'runs'/identifier
    with replay_lock(folder/'execution_lock'):return _work_exclusive(identifier)


def _work_exclusive(identifier):
    from soilsens.src.physics.environment import Environment
    from soilsens.experiments.coupled.framework_service import service; S=service()
    requests=json.loads((OUT/'specs.json').read_text());spec=next(s for s in requests if s['job_id']==identifier)
    folder=OUT/'runs'/identifier;folder.mkdir(parents=True,exist_ok=True)
    if (folder/'COMPLETED.json').exists():print('SKIP_COMPLETED',identifier,flush=True);return
    path=ROOT/spec['environment']
    if sha(path)!=spec['environment_sha256']:raise ValueError('Frozen environment checksum mismatch')
    z=np.load(path);meta=json.loads(path.with_suffix('.json').read_text());env=Environment(z['t_h'],z['T'],z['theta'],z['rain'],spec['mode'],meta['environment'],meta['flags'])
    S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
    atomic(spec,folder/'request.json')
    start=time.time();result=S.assess_coupled(spec['station'],spec['issue'],spec['mode'],spec['model'],env_override=env,
        physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,proposed_A=750.,
        search=spec['kind']=='rating',save=True,dt_h=.25 if spec['kind']=='fixed' else 1.,pre_h=96,
        tag=identifier,search_checkpoint_dir=folder/'search_checkpoints')
    result.update(spec=spec,forecast_provenance=meta,elapsed_seconds=time.time()-start)
    atomic(result,folder/'COMPLETED.json')
    print('COMPLETED',identifier,result['status'],result.get('I_star_A'),result.get('peak_C_at_proposed'),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--job');a=p.parse_args()
    prepare() if a.prepare else work(a.job)
