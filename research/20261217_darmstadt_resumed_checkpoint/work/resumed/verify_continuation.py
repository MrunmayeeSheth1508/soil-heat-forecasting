"""Independent-process one-step old/current source equivalence at saved states."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,runpy,sys
import numpy as np
p=argparse.ArgumentParser();p.add_argument('case',choices=['fine','balanced']);p.add_argument('version',choices=['old','current']);a=p.parse_args()
root=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
base=root/'soilsens/results/darmstadt/mechanism_20261217';out=root/'soilsens/results/darmstadt/resumed_20261217'/('continuity_'+a.case+'_'+a.version)
sys.path.insert(0,str(root));sources={}
if a.version=='old':
    import soilsens.src.physics as package
    version='physical_v4_before_ownership' if a.case=='fine' else 'physical_before_head_reuse'
    for name in ['hydro','coupled']:
        canonical=root/'soilsens/src/physics'/(name+'.py');archived=base/'source_snapshots'/version/'soilsens/src/physics'/(name+'.py')
        spec=importlib.util.spec_from_file_location('soilsens.src.physics.'+name,canonical)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;setattr(package,name,module)
        exec(compile(archived.read_bytes(),str(canonical),'exec'),module.__dict__)
        sources[name]=hashlib.sha256(archived.read_bytes()).hexdigest()
folder='hydraulic_fine' if a.case=='fine' else 'hydraulic_controls';case='dry_endpoint' if a.case=='fine' else 'dry_endpoint_balanced'
sha='9cc27abed2484f8ba5a68c1a0211135950a90a9e14c2dbd437a3bf64b91836b0' if a.case=='fine' else 'c22a66ed1129ca1850691aa0f82154b59293af3c111c767b792d76c7ed8fce3c'
sys.argv=['diagnostic_campaign.py','--root',str(root),'--out',str(out),'--stage','hydraulic','--cases',case,'--beds','sand','--hfine','.002' if a.case=='fine' else '.004','--dt','.5','--resume-state',str(base/folder/('sand_'+case+'_accepted_state.npz')),'--resume-progress',str(base/folder/('sand_'+case+'_accepted_progress.csv')),'--resume-sha',sha,'--setup-only']
data=runpy.run_path(str(root/'soilsens/experiments/darmstadt/diagnostic_campaign.py'),run_name='__main__');model=data['LAST_MODEL']
model.step(0.,.125)
np.savez_compressed(out/'next_step.npz',T=model.th.T,theta=model.hy.theta,u=model.hy.u,balance=model.hy.balance,water_in=model.hy.total_boundary_inflow,t_h=model.t_h)
(out/'step_diagnostics.json').write_text(json.dumps(dict(diagnostics=model.last_diagnostics,archived_overlay_sha256=sources),indent=2),encoding='utf8')
print(a.case,a.version,'accepted',model.t_h,flush=True)
