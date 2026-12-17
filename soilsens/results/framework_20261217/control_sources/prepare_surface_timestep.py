from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/experiments/darmstadt/local_surface_diagnostic.py';s=p.read_text()
assert "p.add_argument('--dt'" not in s
s=s.replace("p.add_argument('--issue',action='store_true')","p.add_argument('--issue',action='store_true');p.add_argument('--dt',type=float,default=.5)")
s=s.replace("'--dt','.5','--warm-mode'","'--dt',str(a.dt),'--warm-mode'")
p.write_text(s)
print('ADDED_EXPLICIT_TIMESTEP_CONTROL')
