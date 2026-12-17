from pathlib import Path
import shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py'
dest=r/'soilsens/results/darmstadt/continuation_20261217/source_snapshots/before_issue_water_assimilation/electrical_correction_screen.py';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text(encoding='utf8').replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--match-issue-water',action='store_true');")
needle="    if conditioned and a.initial_field is None and a.resume_state is None:\n        discrepancy="
insert="""    if a.match_issue_water and not a.resume_state:
        if conditioned or a.initial_field:raise ValueError('Water-only assimilation must not impose sheath temperature or import another field')
        # Calibrate one initial-state descriptor to ONE issue-time observation.
        # No future water/temperature enters this root solve.
        from scipy.optimize import brentq
        target=float(vm[0]);material=m.hmat[a.bed]
        lower=max(float(material.theta_r)+.001,target-.03)-initial
        upper=min(float(material.theta_s)-.001,target+.03)-initial
        def residual(offset):
            candidate,mask=build(float(offset))
            value=float(candidate.hy.mean_theta_mask(mask))-target
            print('issue_water_shot',offset,value,flush=True)
            return value
        offset=brentq(residual,lower,upper,xtol=1e-5)
        fit_offset=float(offset);m,probe=build(fit_offset)
        if abs(float(m.hy.mean_theta_mask(probe))-target)>1e-4:raise RuntimeError('Issue water assimilation failed its independent final check')
"""
assert needle in s;s=s.replace(needle,insert+needle)
s=s.replace("result=dict(resume_provenance=", "result=dict(initial_water_assimilated=a.match_issue_water,initial_water_assimilation_scope='Single issue-time VWC target; uniform prehistory theta offset within physical limits and +/-0.03 fraction scenario bounds. Bounds are a sensitivity envelope, not a Gaussian sensor error or inferred true prehistory. No sheath or future target used.' if a.match_issue_water else None,resume_provenance=")
s=s.replace("initial_state_conditioning=conditioned,", "initial_state_conditioning=conditioned or a.match_issue_water,")
p.write_text(s,encoding='utf8')
batch=r/'soilsens/results/darmstadt/continuation_20261217/issue_water_assimilation';batch.mkdir(exist_ok=False);import json
jobs=[]
for warm,h in [(96,.004),(336,.004),(96,.002)]:
 name=f'sand_water_initial_w{warm}_h{int(h*1000)}'
 jobs.append(dict(id=name,args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(r),'--out',str(batch.parent/name),'--cases','cass_cond_gain7_integral','--angular','8','--h-fine',str(h),'--warm-mode','coupled','--warm',str(warm),'--match-issue-water','--end','840']))
(batch/'jobs.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
