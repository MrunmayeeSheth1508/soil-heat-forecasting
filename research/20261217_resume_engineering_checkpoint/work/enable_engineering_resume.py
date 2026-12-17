from pathlib import Path
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=r/'soilsens/experiments/coupled/corrected_engineering.py';s=p.read_text(encoding='utf8')
marker='\ndef main():'
helper='''
def installation_selection(specs, arrangement, experiment_set):
    if not arrangement:return specs
    if experiment_set=='installations':return [row for row in specs if row[1]==arrangement]
    return [(mode,arrangement,scenario,shape) for mode,_,scenario,shape in specs]

'''
s=s.replace(marker,'\n'+helper+marker)
s=s.replace("    p.add_argument('--root', type=Path, required=True)","    p.add_argument('--resume', action='store_true')\n    p.add_argument('--root', type=Path, required=True)")
s=s.replace('    a.out.mkdir(parents=True, exist_ok=False)',"    if a.resume and not a.out.exists():raise ValueError('Resume directory does not exist')\n    a.out.mkdir(parents=True, exist_ok=a.resume)")
s=s.replace("        specs = [(mode, a.arrangement, scenario, shape) for mode, _, scenario, shape in specs]", "        specs = installation_selection(specs,a.arrangement,a.set)")
needle="            kw = dict(arrangement=arr,"
s=s.replace(needle,"            if a.resume and (a.out/(tag+'.json')).exists():\n                completed=json.loads((a.out/(tag+'.json')).read_text(encoding='utf8'))\n                rows.append(completed);print('SKIP_COMPLETED',tag,flush=True);continue\n"+needle)
p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/coupled/engineering_extensions.py';s=p.read_text(encoding='utf8')
s=s.replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');")
s=s.replace('a.out.mkdir(parents=True,exist_ok=False)',"a.out.mkdir(parents=True,exist_ok=a.resume)")
s=s.replace("import torch;torch.set_num_threads(1)","if a.resume and (a.out/'result.json').exists():\n print('SKIP_COMPLETED',a.case,flush=True);sys.exit(0)\nimport torch;torch.set_num_threads(1)")
p.write_text(s,encoding='utf8')
p=r/'soilsens/tests/test_engineering_inputs.py';s=p.read_text(encoding='utf8')
s+='''

def test_installation_filter_runs_selected_geometry_once():
    from soilsens.experiments.coupled.corrected_engineering import installation_selection
    specs=[('trained_forecast',arr,None,None) for arr in ['trefoil_direct','single_ducted','two_circuits']]
    selected=installation_selection(specs,'single_ducted','installations')
    assert selected==[('trained_forecast','single_ducted',None,None)]
    assert len(installation_selection(specs,'single_ducted','modes'))==3
'''
p.write_text(s,encoding='utf8')
