from pathlib import Path
import psutil,json
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
root=R/'soilsens/results/framework_20261217/physical_surface'
records=[]
for p in psutil.process_iter(['cmdline']):
 try:
    command=p.info['cmdline'] or []
    if any('run_continuation_batch.py' in v for v in command) and any(v.replace('\\','/').endswith('/physical_surface/jobs.json') for v in command):
        children=p.children(recursive=True)
        records+=[dict(pid=q.pid,command=q.cmdline()) for q in children+[p]]
        for q in children+[p]:q.terminate()
 except (psutil.NoSuchProcess,psutil.AccessDenied):pass
(root/'ABORTED_CONTROL.json').write_text(json.dumps(dict(reason='Vertical-cap regression exposed existing graded_edges end-cell merging above the declared cap; preserve partial outputs, not accepted convergence evidence',processes=records),indent=2))
p=R/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py';s=p.read_text()
needle='    g = Grid(xe, ye)'
if 'int(np.ceil((right-left)/hmy' not in s:
 s=s.replace(needle,'''    if "h_max_y_m" in cs:
        # The legacy edge generator merges a short last cell. Respect an
        # explicitly requested strict vertical cap without changing old grids.
        ye = np.concatenate([np.linspace(left, right, max(1, int(np.ceil((right-left)/hmy-1e-10)))+1)[:-1]
                             for left,right in zip(ye[:-1],ye[1:])] + [np.array([ye[-1]])])
'''+needle,1)
p.write_text(s)
out=root.parent/'physical_surface_v2';out.mkdir(exist_ok=True)
jobs=json.loads((root/'jobs.json').read_text())
for j in jobs:j['args']=[str(out/j['id']) if v==str(root/j['id']) else v for v in j['args']]
(out/'jobs.json').write_text(json.dumps(jobs,indent=2))
print('Stopped obsolete attempts',len(records),'and corrected strict vertical cap')
