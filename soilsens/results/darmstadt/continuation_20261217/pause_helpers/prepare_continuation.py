from pathlib import Path
import json
import shutil

r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
w=Path(__file__).parent
out=r/'soilsens/results/darmstadt/continuation_20261217'
out.mkdir(exist_ok=True)
(out/'.gitattributes').write_text('* -text -diff -whitespace\n')
for rel in ['soilsens/experiments/coupled/corrected_engineering.py',
            'soilsens/experiments/darmstadt/correction_transfer.py',
            'soilsens/experiments/darmstadt/electrical_correction_screen.py']:
    dest=out/'source_snapshots/checkpoint_cc54921'/rel
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copy2(r/rel,dest)
shutil.copy2(w/'corrected_engineering_v3.py',r/'soilsens/experiments/coupled/corrected_engineering.py')
p=r/'soilsens/experiments/darmstadt/correction_transfer.py'
s=p.read_text()
s=s.replace("p=argparse.ArgumentParser();", "p=argparse.ArgumentParser();p.add_argument('--angular',type=int);p.add_argument('--liquid-face',choices=['harmonic','integral'],default='harmonic');p.add_argument('--dt',type=float);p.add_argument('--h-fine',type=float);p.add_argument('--warm',type=float);p.add_argument('--warm-mode',choices=['thermal','coupled'],default='thermal');")
s=s.replace("cfg['domain']['cross_section']['h_fine_m']=.0025 if a.group=='sf' else .004", "cfg['domain']['cross_section']['h_fine_m']=a.h_fine or (.0025 if a.group=='sf' else .004)")
s=s.replace("dt=.25 if a.group=='sf' else .5", "dt=a.dt or (.25 if a.group=='sf' else .5)")
s=s.replace("mats,transport=False,balanced=False,", "mats,transport=a.warm_mode=='coupled',balanced=False,angular_sectors=a.angular,liquid_face=a.liquid_face,")
s=s.replace("warm=0. if a.group=='sf' else 720.;", "warm=a.warm if a.warm is not None else (0. if a.group=='sf' else 720.);")
s=s.replace("row=dict(t_h=m.t_h,T_conductor_mean_C=float(np.mean(list(m.th.conductor_temperatures().values()))),T_conductor_max_C=max(m.th.conductor_temperatures().values()),", "row=dict(t_h=m.t_h,T_conductor_mean_C=float(np.mean(list(m.th.conductor_temperatures().values()))),T_conductor_max_C=max(m.th.conductor_temperatures().values()),T_conductor_hotspot_C=max((m.th.conductor_hotspot_temperatures() if hasattr(m.th,'angular_sectors') else m.th.conductor_temperatures()).values()),")
s=s.replace("if a.group=='sf':row['T_pipe_C']", "row.update({'T_conductor_'+k+'_C':float(v) for k,v in m.th.conductor_temperatures().items()})\n    if a.group=='sf':row['T_pipe_C']")
s=s.replace("scope='Electrical hindcast;", "warm_mode=a.warm_mode,warm_h=warm,angular_sectors=a.angular,liquid_face=a.liquid_face,dt_h=dt,h_fine_m=cfg['domain']['cross_section']['h_fine_m'],scope='Electrical hindcast;")
s=s.replace("result['conductor']=score(df,'T_conductor_mean_C',conductor,end)", "result['conductor']=score(df,'T_conductor_mean_C',conductor,end)\n   result['conductor_hotspot']=score(df,'T_conductor_hotspot_C',conductor,end)\n   result['conductor_observable_scope']='Published conductor record; cable/azimuth not individually identified in supplied series. Primary matches historical mean of conductor-volume averages; per-cable values and hotspot are retained as separate observable sensitivities, never sheath or pipe.'")
p.write_text(s)
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py'
s=p.read_text().replace("p=argparse.ArgumentParser();", "p=argparse.ArgumentParser();p.add_argument('--warm-mode',choices=['thermal','coupled'],default='thermal');")
s=s.replace("transport=conditioned,vapour=True", "transport=conditioned or a.warm_mode=='coupled',vapour=True")
s=s.replace("initial_state_conditioning=conditioned,", "initial_state_conditioning=conditioned,warm_mode=a.warm_mode,warm_h=a.warm,dt_h=a.dt,h_fine_m=a.h_fine,")
p.write_text(s)
print(out)
