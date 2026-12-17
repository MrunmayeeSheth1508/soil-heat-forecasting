from pathlib import Path
import shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');w=Path(__file__).parent
shutil.copy2(w/'search_checkpoint.py',r/'soilsens/src/assessment/search_checkpoint.py')
for rel in ['soilsens/src/physics/coupled.py','soilsens/src/assessment/coupled_service.py']:
 p=r/rel;dest=r/'soilsens/results/darmstadt/continuation_20261217/source_snapshots/before_search_persistence'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
 s=p.read_text(encoding='utf8')
 if rel.endswith('/coupled.py'):
  s=s.replace('fields_every_h=None, stop_above=None):','fields_every_h=None, stop_above=None, step_callback=None):',1)
  s=s.replace('                rows.extend(self.accepted_records)\n', '                rows.extend(self.accepted_records)\n                if step_callback is not None:step_callback(self,rows)\n',1)
  s=s.replace('max_expand=8, n_bisect=24):','max_expand=8, n_bisect=24, checkpoint_store=None):')
  needle='    tolerance = tol_multiplier if shape_fn else tol_A'
  insert='''    if checkpoint_store is not None:
        if shape_fn is not None and not getattr(shape_fn,"spec",None):raise ValueError("Persistent search needs an explicit load-shape spec")
        checkpoint_store.bind(model,dict(T_limit_C=T_limit_C,prior_A=prior_A,shape=getattr(shape_fn,"spec",None),I_guess=I_guess,
            tol_A=tol_A,tol_multiplier=tol_multiplier,horizon_h=horizon_h,pre_h=pre_h,dt_h=dt_h,verify_dt_h=verify_dt_h,max_expand=max_expand,n_bisect=n_bisect))
    execute_peak=peak_for if checkpoint_store is None else checkpoint_store.peak_for
    execute_warm=warm_up if checkpoint_store is None else checkpoint_store.warm_up
'''
  assert needle in s;s=s.replace(needle,insert+needle)
  start=s.index('def find_current_limit(');s=s[:start]+s[start:].replace('= warm_up(model,','= execute_warm(model,').replace('= peak_for(model,','= execute_peak(model,')
  s=s.replace('cache[key] = peak_for(model,','cache[key] = execute_peak(model,')
 else:
  s=s.replace('env_override=None, tag="", I_guess=500.0,', 'env_override=None, tag="", search_checkpoint_dir=None, I_guess=500.0,')
  needle='            res = C.find_current_limit('
  insert='''            store=None
            if search_checkpoint_dir is not None:
                from .search_checkpoint import SearchCheckpointStore
                store=SearchCheckpointStore(search_checkpoint_dir,dict(environment_sha256=out["environment_sha256"],
                    physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"]))
'''
  s=s.replace(needle,insert+needle)
  s=s.replace('dt_h=dt_h, pre_h=pre_h, horizon_h=horizon_h)','dt_h=dt_h, pre_h=pre_h, horizon_h=horizon_h, checkpoint_store=store)')
  s=s.replace('            traj = res.pop("trajectory", None);', '            if store is not None:out["search_checkpoint_reused"]=store.reused\n            traj = res.pop("trajectory", None);')
 p.write_text(s,encoding='utf8')
for name in ['corrected_engineering.py','engineering_extensions.py']:
 p=r/'soilsens/experiments/coupled'/name;s=p.read_text(encoding='utf8')
 if name=='corrected_engineering.py':s=s.replace('dt_h=1., pre_h=a.pre_h, shape_fn=shape, tag=tag, **kw)',"dt_h=1., pre_h=a.pre_h, shape_fn=shape, tag=tag, search_checkpoint_dir=a.out/'search_checkpoints'/tag, **kw)")
 else:s=s.replace('dt_h=1.,pre_h=pre,tag=a.case,**kw)',"dt_h=1.,pre_h=pre,tag=a.case,search_checkpoint_dir=a.out/'search_checkpoints',**kw)")
 p.write_text(s,encoding='utf8')
print('Installed optional durable search journal')
