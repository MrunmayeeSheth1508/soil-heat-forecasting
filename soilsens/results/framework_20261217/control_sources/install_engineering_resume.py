from pathlib import Path
import shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
shutil.copy2(W/'framework_engineering.py',R/'soilsens/experiments/coupled/framework_engineering.py')
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
old='''        else:
            snap, warm = C.warm_up(mdl, prior_A, t0=-pre_h, dt_h=dt_h); traj = None
            pk, traj = C.peak_for(mdl, snap, lambda t: prior_A if proposed_A is None else proposed_A, horizon_h, dt_h, record=True)
            out["peak_C_at_proposed"] = pk'''
new='''        else:
            store=None
            if search_checkpoint_dir is not None:
                from .search_checkpoint import SearchCheckpointStore
                store=SearchCheckpointStore(search_checkpoint_dir,dict(case=case_kw,physics=model_kw,scenario=scen,environment_sha256=out["environment_sha256"],
                    physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"]))
                store.bind(mdl,dict(kind="fixed_current",prior_A=prior_A,proposed_A=proposed_A,pre_h=pre_h,horizon_h=horizon_h,dt_h=dt_h))
            execute_warm=C.warm_up if store is None else store.warm_up
            execute_peak=C.peak_for if store is None else store.peak_for
            snap,warm=execute_warm(mdl,prior_A,t0=-pre_h,dt_h=dt_h)
            pk,traj=execute_peak(mdl,snap,lambda t:prior_A if proposed_A is None else proposed_A,horizon_h,dt_h,record=True)
            if store is not None:out["search_checkpoint_reused"]=store.reused
            out["peak_C_at_proposed"] = pk'''
assert old in s;s=s.replace(old,new);p.write_text(s)
print('Installed checkpointed fixed-current population runner')
