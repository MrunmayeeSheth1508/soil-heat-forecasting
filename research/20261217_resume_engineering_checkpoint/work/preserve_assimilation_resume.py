from pathlib import Path
import shutil
p=Path('soilsens/experiments/darmstadt/electrical_correction_screen.py');dest=Path('soilsens/results/darmstadt/continuation_20261217/source_snapshots/issue_water_v1/electrical_correction_screen.py');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text(encoding='utf8')
old='    m,probe=build(a.initial_offset if a.initial_field else 0.)'
new='''    resume_offset=0.
    if a.resume_state and a.match_issue_water:
        with np.load(a.resume_issue,allow_pickle=False) as issue_archive:
            issue_metadata=json.loads(str(issue_archive['metadata_json'].item()))
        resume_offset=float(issue_metadata['context']['initial_state_trials'][-1]['prehistory_theta_offset'])
        fit_offset=resume_offset
    m,probe=build(a.initial_offset if a.initial_field else resume_offset)'''
assert old in s;s=s.replace(old,new)
p.write_text(s,encoding='utf8')
