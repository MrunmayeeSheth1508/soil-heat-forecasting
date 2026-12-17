from pathlib import Path
import hashlib,json
r=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
out=Path('work/stage2');out.mkdir(exist_ok=True)
rels=['proposal/code/07_local_ground_model/radial_thermal_solver.py','proposal/code/07_local_ground_model/cross_section_thermal_solver.py','proposal/code/07_local_ground_model/local_moisture_transport.py','proposal/code/07_local_ground_model/make_examples.py','proposal/code/07_local_ground_model/reconstruct_darmstadt.py','soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py','soilsens/src/physics/environment.py','soilsens/src/physics/installation.py','soilsens/src/physics/surface.py','soilsens/src/assessment/coupled_service.py','soilsens/experiments/coupled/run_matched.py','soilsens/experiments/darmstadt/mf_iii_coupled.py']
manifest=[]
for rel in rels:
 p=r/rel;s=p.read_text(encoding='utf-8-sig');name=p.stem+'.numbered.txt';(out/name).write_text('\n'.join(f'{i:4}: {line}' for i,line in enumerate(s.splitlines(),1)),encoding='utf8');manifest.append(dict(path=rel,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),lines=len(s.splitlines())))
(out/'source_hashes.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(manifest,indent=1))
