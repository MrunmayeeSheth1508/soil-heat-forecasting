from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';q=r/'soilsens/results/darmstadt/correction_20261217/source_snapshots/screen_before_angular/electrical_correction_screen.py';q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
s=p.read_text().replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--angular',type=int);").replace("ROOT/'soilsens/src/physics/integral_conductivity.py',","ROOT/'soilsens/src/physics/integral_conductivity.py',ROOT/'soilsens/src/physics/angular_cable.py',")
start=s.index('def sheath(m):');end=s.index('def record(',start)
s=s[:start]+"def sheath(m):return float(np.mean(list(m.th.surface_temperatures().values())))\n\n"+s[end:]
s=s.replace('T_conductor_max_C=max(m.th.conductor_temperatures().values())',"T_conductor_max_C=max((m.th.conductor_hotspot_temperatures() if hasattr(m.th,'angular_sectors') else m.th.conductor_temperatures()).values())")
s=s.replace("liquid_face='integral' if 'integral' in case else 'harmonic',balanced=False","liquid_face='integral' if 'integral' in case else 'harmonic',angular_sectors=a.angular,balanced=False")
p.write_text(s)
print('angular current-driven reconstruction and physical sheath observable enabled')
