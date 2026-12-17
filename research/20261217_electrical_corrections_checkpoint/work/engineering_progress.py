from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/coupled/corrected_engineering.py';q=r/'soilsens/results/darmstadt/correction_20261217/source_snapshots/engineering_v2/corrected_engineering.py';q.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(p,q)
s=p.read_text().replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--arrangement');")
s=s.replace('rows=[]\nfor mode', '''if a.arrangement:specs=[(mode,a.arrangement,scenario,shape) for mode,arr,scenario,shape in specs]
from soilsens.src.physics import coupled as C
original_peak=C.peak_for
def logged_peak(*args,**kwargs):
    print('candidate',float(args[2](0.)), 'dt',args[4] if len(args)>4 else kwargs.get('dt_h'),flush=True)
    try:
        result=original_peak(*args,**kwargs)
        print('candidate_completed',result[0] if isinstance(result,tuple) else result,flush=True)
        return result
    except BaseException as exc:
        print('candidate_refused',type(exc).__name__,str(exc),flush=True);raise
C.peak_for=logged_peak
rows=[]
for mode''');p.write_text(s)
print('future engineering evaluations record candidate progress; numerical search unchanged')
