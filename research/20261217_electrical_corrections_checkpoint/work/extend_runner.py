from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';q=b/'source_snapshots/thermal_cross_v1/soilsens/experiments/darmstadt/electrical_correction_screen.py';assert p.read_bytes()==q.read_bytes()
s=p.read_text().replace("p=argparse.ArgumentParser();","p=argparse.ArgumentParser();p.add_argument('--h-fine',type=float,default=.004);")
s=s.replace("['h_fine_m']=.004","['h_fine_m']=a.h_fine")
s=s.replace("ROOT/'soilsens/src/physics/hydro.py',","ROOT/'soilsens/src/physics/hydro.py',ROOT/'soilsens/src/physics/initialization.py',ROOT/'soilsens/experiments/darmstadt/checkpoint_io.py',ROOT/'soilsens/src/physics/surface.py',")
s=s.replace("    return model,probe","""    if 'rain' in case:
        from soilsens.src.physics.surface import SurfaceWater
        tr,rain=D.weather(W,'MF_III_CL','precipitation_mm_per_h');ta,air=D.weather(W,'MF_III_CL','air_temperature_C')
        sf=SurfaceWater(tr,rain,model.hmat[a.bed],lambda:float(model.hy.theta[0,model.hy.active[0]].mean()),e_pot_mm_h=0.,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))
        model.surface=sf;model.top_flux=sf.flux;model._set_boundaries()
    return model,probe""")
s=s.replace("scope='Electrical current", "surface_counters=m.surface.snapshot() if m is not None and m.surface else None,surface_assumptions='Measured hour-ending rainfall, no ponding, Epot=0 (unmeasured); rain temperature=air' if 'rain' in case else 'Closed water boundaries',scope='Electrical current")
p.write_text(s)
# Preserve the reproducible metrics program with the implementation.
p=r/'soilsens/experiments/darmstadt/score_electrical_corrections.py';shutil.copyfile(Path(__file__).with_name('score_corrections.py'),p)
print('refinement and rainfall experiments enabled')
