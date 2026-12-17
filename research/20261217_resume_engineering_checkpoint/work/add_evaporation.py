from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
for rel in ['soilsens/src/physics/surface.py','soilsens/experiments/darmstadt/electrical_correction_screen.py']:
 p=r/rel;q=b/'source_snapshots/before_evaporation'/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=r/'soilsens/src/physics/surface.py';s=p.read_text().replace('        self.e_pot = float(e_pot_mm_h) / 1000.0 / 3600.0','''        demand=np.asarray(e_pot_mm_h,float)
        if demand.ndim and demand.shape!=self.t_h.shape:raise ValueError("Evaporation demand series must match surface times")
        if not np.isfinite(demand).all() or np.any(demand<0.):raise ValueError("Evaporation demand must be finite and nonnegative")
        self.e_pot = demand / 1000.0 / 3600.0''').replace('        return inf,beta*self.e_pot','        demand=float(self.e_pot) if self.e_pot.ndim==0 else float(np.interp(t_h,self.t_h,self.e_pot))\n        return inf,beta*demand')
s+='''\n\ndef hargreaves_reference_mm_day(Tmean_C,Tmin_C,Tmax_C,Ra_MJ_m2_day):
    """FAO56 Eq52 reference-grass demand, not a measured bare-soil flux.

    Ra is extraterrestrial radiation in MJ/m2/day; .408 converts to mm/day.
    No regional calibration is inferred. Bare-soil use and unknown calendar
    radiation must be declared as scenarios, with soil-water limitation applied.
    """
    mean,lo,hi,ra=np.broadcast_arrays(*[np.asarray(x,float) for x in (Tmean_C,Tmin_C,Tmax_C,Ra_MJ_m2_day)])
    if not all(np.isfinite(x).all() for x in (mean,lo,hi,ra)) or np.any(hi<lo) or np.any(ra<0.):raise ValueError("Invalid temperature/radiation for reference evaporation")
    return .0023*np.maximum(mean+17.8,0.)*np.sqrt(hi-lo)*.408*ra
''';p.write_text(s)
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';s=p.read_text().replace('p=argparse.ArgumentParser();',"p=argparse.ArgumentParser();p.add_argument('--evap-ra',type=float);")
s=s.replace("        sf=SurfaceWater(tr,rain,model.hmat[a.bed],", """        demand=0.
        if a.evap_ra is not None:
            from soilsens.src.physics.surface import hargreaves_reference_mm_day
            days=np.floor(ta/24.).astype(int);lookup={}
            for day in range(int(np.ceil(a.end/24.))):
                values=air[days==day]
                if len(values)<24:raise ValueError('Incomplete daily weather for evaporation scenario')
                lookup[day]=float(hargreaves_reference_mm_day(values.mean(),values.min(),values.max(),a.evap_ra))/24.
            demand=np.array([lookup[min(max(int(np.floor((t-1e-9)/24.)),0),max(lookup))] for t in tr])
            pd.DataFrame(dict(t_h=tr,potential_reference_mm_h=demand)).to_csv(a.out/(case+'_evaporation_demand.csv'),index=False)
        sf=SurfaceWater(tr,rain,model.hmat[a.bed],""")
s=s.replace('e_pot_mm_h=0.,water_temperature_fn=', 'e_pot_mm_h=demand,water_temperature_fn=')
s=s.replace("surface_assumptions='Measured", "evaporation_Ra_MJ_m2_day=a.evap_ra,evaporation_scope='FAO56 Hargreaves reference-grass demand used as an explicit bare-soil demand scenario; calendar/radiation unavailable; no calibration against cable/moisture targets' if a.evap_ra is not None else None,surface_assumptions='Measured")
p.write_text(s)
print('explicit reference-demand scenarios implemented; original scalar surface behaviour preserved')
