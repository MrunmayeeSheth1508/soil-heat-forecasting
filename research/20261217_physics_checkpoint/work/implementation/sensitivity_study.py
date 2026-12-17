from pathlib import Path
from types import SimpleNamespace
from audit_reconstruction import main

root=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
base=Path('work/implementation/sensitivity')
settings=[('time_0p5',.5,.01,None,None,0.),('time_0p25',.25,.01,None,None,0.),
          ('mesh_0p006',.25,.006,None,None,0.),('mesh_0p004',.25,.004,None,None,0.),
          ('domain_4p5',.25,.006,4.5,4.5,0.),('depth_minus3cm',.25,.006,None,None,-.03),
          ('depth_plus3cm',.25,.006,None,None,.03)]
for name,dt,hf,x,depth,shift in settings:
    print('STUDY',name,flush=True)
    main(SimpleNamespace(root=root,out=base/name,beds='sand,silt,loam',cases='reconciled',modes='thermal_only',
                         end=648.,dt=dt,hfine=hf,depth_shift=shift,xhalf=x,domain_depth=depth,balanced=False))
