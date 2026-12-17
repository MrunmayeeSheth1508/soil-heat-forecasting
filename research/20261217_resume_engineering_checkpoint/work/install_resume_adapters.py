from pathlib import Path
import shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');w=Path(__file__).parent
shutil.copy2(w/'resume_support.py',r/'soilsens/experiments/darmstadt/resume_support.py')
for name in ['electrical_correction_screen.py','correction_transfer.py']:
 p=r/'soilsens/experiments/darmstadt'/name;s=p.read_text(encoding='utf8')
 archive=r/'soilsens/results/darmstadt/continuation_20261217/source_snapshots/before_resume_adapters'/name
 archive.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,archive)
 s=s.replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--resume-state',type=Path);p.add_argument('--resume-sha');p.add_argument('--resume-records',type=Path);p.add_argument('--resume-issue',type=Path);")
 if name=='electrical_correction_screen.py':
  s=s.replace('0. if a.initial_field else -a.warm','0. if a.initial_field or a.resume_state else -a.warm')
  s=s.replace('if conditioned and a.initial_field is None:', 'if conditioned and a.initial_field is None and a.resume_state is None:')
  old="    rows=[record(m,probe)];save_checkpoint(m,a.out/(case+'_issue_state.npz'),context=dict(case=case,sources=sources,initial_state_trials=trials))"
  new="""    resume_provenance=None
    if a.resume_state:
        if not a.resume_sha or not a.resume_records or not a.resume_issue:raise ValueError('Resume requires state SHA, prefix records and original issue-state checkpoint')
        from soilsens.experiments.darmstadt.resume_support import restore_prefix
        rows,metadata,resume_provenance=restore_prefix(m,a.resume_state,a.resume_sha,a.resume_records,lambda:record(m,probe))
        shutil_source=a.resume_issue
        import shutil
        shutil.copy2(shutil_source,a.out/(case+'_issue_state.npz'))
        maxenergy=metadata.get('accumulators',{}).get('max_energy',0.);maxmass=metadata.get('accumulators',{}).get('max_mass',0.)
        trials=metadata.get('context',{}).get('initial_state_trials',[])
    else:
        rows=[record(m,probe)];save_checkpoint(m,a.out/(case+'_issue_state.npz'),context=dict(case=case,sources=sources,initial_state_trials=trials))"""
  assert old in s;s=s.replace(old,new)
  s=s.replace("context=dict(case=case,source_sha256=sources));print", "context=dict(case=case,source_sha256=sources,initial_state_trials=trials),accumulators=dict(max_energy=maxenergy,max_mass=maxmass));print")
  s=s.replace("result=dict(case=case,status=", "result=dict(resume_provenance=locals().get('resume_provenance'),numerical_budget_scope='Resumed segment plus saved prefix accumulators where available' if a.resume_state else 'Complete run',case=case,status=")
  s=s.replace("thermal_liquid='tl' in case,clay_fraction=", "thermal_liquid=bool('tl' in case or 'gain' in case),legacy_thermal_liquid_flag='tl' in case,clay_fraction=")
 else:
  s=s.replace('m.initialise(-warm)','m.initialise(0. if a.resume_state else -warm)')
  old="   rows=[record()];save_checkpoint(m,a.out/(name+'_issue_state.npz'),context=dict(source_sha256=sources))"
  new="""   resume_provenance=None
   if a.resume_state:
    if len(jobs)!=1 or len(a.variants.split(','))!=1:raise ValueError('Resume exactly one material/load/variant per invocation')
    if not a.resume_sha or not a.resume_records or not a.resume_issue:raise ValueError('Resume requires state SHA, prefix records and issue checkpoint')
    from soilsens.experiments.darmstadt.resume_support import restore_prefix
    rows,metadata,resume_provenance=restore_prefix(m,a.resume_state,a.resume_sha,a.resume_records,record)
    import shutil
    shutil.copy2(a.resume_issue,a.out/(name+'_issue_state.npz'))
    maxenergy=metadata.get('accumulators',{}).get('max_energy',0.);maxmass=metadata.get('accumulators',{}).get('max_mass',0.)
   else:
    rows=[record()];save_checkpoint(m,a.out/(name+'_issue_state.npz'),context=dict(source_sha256=sources))"""
  assert old in s;s=s.replace(old,new)
  s=s.replace("context=dict(source_sha256=sources));print", "context=dict(source_sha256=sources),accumulators=dict(max_energy=maxenergy,max_mass=maxmass));print")
  s=s.replace("result=dict(name=name,", "result=dict(resume_provenance=locals().get('resume_provenance'),numerical_budget_scope='Resumed segment plus saved prefix accumulators where available' if a.resume_state else 'Complete run',name=name,")
 p.write_text(s,encoding='utf8')
print('Installed checked physical resume adapters')
