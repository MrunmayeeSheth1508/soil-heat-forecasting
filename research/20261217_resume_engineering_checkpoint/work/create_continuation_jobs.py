from pathlib import Path
import json
import shutil

r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
base=r/'soilsens/results/darmstadt/continuation_20261217'
batch=base/'batch1';batch.mkdir(exist_ok=False)
jobs=[]
def add(name,script,options):
    args=[script,'--root',str(r),'--out',str(base/name),*map(str,options)]
    jobs.append(dict(id=name,args=args))
eng='soilsens/experiments/coupled/corrected_engineering.py'
trans='soilsens/experiments/darmstadt/correction_transfer.py'
mf='soilsens/experiments/darmstadt/electrical_correction_screen.py'
# Run the faulty comparator again with exactly its historical physics options.
add('engineering_persistence_fixed',eng,['--set','modes','--mode','persistence'])
# Latest explicit options, all four information modes, same initial history.
add('engineering_angular_modes',eng,['--set','modes','--angular',8,'--liquid-face','integral','--variants','corr'])
for loading in ['CL','EVU','PV']:
    add('mfiv_angular_integral_'+loading,trans,['--group','mfiv','--loads',loading,'--variants','corr','--angular',8,'--liquid-face','integral'])
add('sand_angular16_h4',mf,['--angular',16,'--cases','cass_cond_gain7_integral','--end',840])
add('sand_angular8_h2',mf,['--angular',8,'--h-fine',.002,'--cases','cass_cond_gain7_integral','--end',840])
add('sand_angular8_dt025',mf,['--angular',8,'--dt',.25,'--cases','cass_cond_gain7_integral','--end',840])
add('sand_angular16_h2',mf,['--angular',16,'--h-fine',.002,'--cases','cass_cond_gain7_integral','--end',840])
add('sand_angular32_h2',mf,['--angular',32,'--h-fine',.002,'--cases','cass_cond_gain7_integral','--end',840])
add('sand_angular8_dt0125',mf,['--angular',8,'--dt',.125,'--cases','cass_cond_gain7_integral','--end',840])
for loading in ['CL','EVU','PV']:
    add('mfiv_angular_harmonic_'+loading,trans,['--group','mfiv','--loads',loading,'--variants','corr','--angular',8])
add('sand_coupled_prehistory',mf,['--angular',8,'--warm-mode','coupled','--cases','cass_cond_gain7_integral','--end',840])
add('sand_coupled_prehistory_336h',mf,['--angular',8,'--warm',336,'--warm-mode','coupled','--cases','cass_cond_gain7_integral','--end',840])
add('engineering_angular_ducted',eng,['--set','installations','--arrangement','single_ducted','--angular',8,'--liquid-face','integral','--variants','corr'])
add('engineering_angular_stress',eng,['--set','stress','--angular',8,'--liquid-face','integral','--variants','corr'])
(batch/'jobs.json').write_text(json.dumps(jobs,indent=2))
shutil.copy2(Path(__file__).with_name('run_continuation_batch.py'),r/'soilsens/experiments/coupled/run_continuation_batch.py')
print(len(jobs),batch)
