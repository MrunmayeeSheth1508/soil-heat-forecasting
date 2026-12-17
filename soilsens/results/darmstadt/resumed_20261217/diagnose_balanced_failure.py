from pathlib import Path
import hashlib,json,runpy,sys
import numpy as np
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';state=b/'balanced/sand_dry_endpoint_balanced_final_state.npz';out=b/'balanced_failure_diagnostic'
sys.argv=['diagnostic_campaign.py','--root',str(r),'--out',str(out),'--stage','hydraulic','--cases','dry_endpoint_balanced','--beds','sand','--dt','.5','--hfine','.004','--resume-state',str(state),'--resume-progress',str(b/'balanced/sand_dry_endpoint_balanced.csv'),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--setup-only']
env=runpy.run_path(str(r/'soilsens/experiments/darmstadt/diagnostic_campaign.py'),run_name='__main__');m=env['LAST_MODEL'];g=m.hy
active=g.active.ravel();dry=active&(g.theta.ravel()<1e-6);u=g.u.ravel();i=int(np.argmin(np.where(active,u,np.inf)));B=g.balance
value=dict(t_h=m.t_h,theta_driest=float(g.theta.ravel()[i]),head_driest_m=float(u[i]),assumed_dry_head_endpoint_m=-1e5,balance_at_driest_m3_m_s=float(B[i]),liquid_volume_driest_m3_m=float((g.theta*g.V).ravel()[i]),dry_cells_under_1e6=int(dry.sum()),balance_net_dry_cells_m3_m_s=float(B[dry].sum()),balance_gross_all_m3_m_s=g.balance_gross_m3_per_s(),scope='Endpoint proximity and the maintained source are diagnosed at the last accepted field; they do not prove that a different unconstrained dry law or time solver would complete the run.')
(out/'failure_diagnostic.json').write_text(json.dumps(value,indent=2),encoding='utf8');print(json.dumps(value),flush=True)
