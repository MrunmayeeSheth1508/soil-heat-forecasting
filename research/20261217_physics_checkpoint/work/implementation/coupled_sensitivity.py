from pathlib import Path
from types import SimpleNamespace
from audit_reconstruction import main
root=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
for name,dt,hf in [('time_0p5',.5,.01),('time_0p25',.25,.01),('mesh_0p006',.25,.006)]:
    print('STUDY',name,flush=True)
    main(SimpleNamespace(root=root,out=Path('work/implementation/coupled_sensitivity')/name,beds='sand',cases='reconciled',
         modes='liquid_vapour',end=648.,dt=dt,hfine=hf,depth_shift=0.,xhalf=None,domain_depth=None,balanced=False))
