from pathlib import Path
import shutil
r=Path.cwd();p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';dest=r/'soilsens/results/darmstadt/continuation_20261217/source_snapshots/issue_water_v3/electrical_correction_screen.py';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text(encoding='utf8').replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--adaptive-initial-bounds',action='store_true');p.add_argument('--initial-calibration-cache',type=Path);")
old="""        def residual(offset):
            candidate,mask=build(float(offset))
            value=float(candidate.hy.mean_theta_mask(mask))-target
            print('issue_water_shot',offset,value,flush=True)
            return value
        offset=brentq(residual,lower,upper,xtol=1e-5)"""
new="""        cached_shots={}
        if a.initial_calibration_cache:
            previous=json.loads(a.initial_calibration_cache.read_text(encoding='utf8'))
            checks={'warm_h':a.warm,'warm_mode':a.warm_mode,'h_fine_m':a.h_fine,'dt_h':a.dt,'clay_fraction':a.bed_clay,'property_reference_C':a.reference}
            for key,value in checks.items():
                if previous.get(key)!=value:raise ValueError('Initial-state cache parameter mismatch: '+key)
            if previous.get('physical_options')!=m.physical_options:raise ValueError('Initial-state cache formulation mismatch')
            for name,digest in previous['source_sha256'].items():
                if name!=Path(__file__).resolve().relative_to(ROOT).as_posix() and sources.get(name)!=digest:raise ValueError('Initial-state cache core source mismatch: '+name)
            cached_shots={float(t['prehistory_theta_offset']):float(t['issue_theta'])-target for t in previous['initial_state_trials']}
        def residual(offset):
            offset=float(offset)
            if offset in cached_shots:
                value=cached_shots[offset];print('reused_issue_water_shot',offset,value,flush=True);return value
            candidate,mask=build(offset)
            value=float(candidate.hy.mean_theta_mask(mask))-target
            cached_shots[offset]=value
            print('issue_water_shot',offset,value,flush=True)
            return value
        flo,fhi=residual(lower),residual(upper)
        if a.adaptive_initial_bounds:
            # Expand only the initial-state root bracket, up to material limits.
            # This uses no future temperature or moisture error.
            while flo*fhi>0:
                if flo<0 and fhi<0:
                    candidate=min(float(material.theta_s)-.001-initial,max(upper+.03,2*upper))
                    if candidate<=upper+1e-10:raise ValueError('Issue water target is not bracketed within physical porosity')
                    upper=candidate;fhi=residual(upper)
                elif flo>0 and fhi>0:
                    candidate=max(float(material.theta_r)+.001-initial,min(lower-.03,2*lower))
                    if candidate>=lower-1e-10:raise ValueError('Issue water target is not bracketed above the physical dry limit')
                    lower=candidate;flo=residual(lower)
        offset=brentq(residual,lower,upper,xtol=1e-5)"""
assert old in s;s=s.replace(old,new)
s=s.replace("result=dict(initial_water_assimilated=", "result=dict(initial_calibration_cache=str(a.initial_calibration_cache) if a.initial_calibration_cache else None,initial_bounds_policy='Expanded root bracket bounded by material residual water/porosity; only issue-time VWC used' if a.adaptive_initial_bounds else 'Predeclared +/-0.03 initial-state sensitivity envelope',initial_water_assimilated=")
p.write_text(s,encoding='utf8')
import json
b=r/'soilsens/results/darmstadt/continuation_20261217';batch=b/'physical_initial_bracket';batch.mkdir(exist_ok=False)
job=dict(id='sand_initial_physical_w336',args=['soilsens/experiments/darmstadt/electrical_correction_screen.py','--root',str(r),'--out',str(b/'sand_water_initial_physical_w336_h4'),'--cases','cass_cond_gain7_integral','--angular','8','--warm-mode','coupled','--warm','336','--match-issue-water','--adaptive-initial-bounds','--initial-calibration-cache',str(b/'sand_water_initial_w336_h4/cass_cond_gain7_integral.json'),'--end','840'])
(batch/'jobs.json').write_text(json.dumps([job],indent=2),encoding='utf8')
