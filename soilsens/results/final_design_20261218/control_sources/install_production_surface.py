"""Promote the verified local law after the complete baseline campaign."""
from pathlib import Path
import json,hashlib
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent;B=R/'soilsens/results/final_design_20261218'
baseline=json.loads((B/'BASELINE.json').read_text())
for relative in ['soilsens/src/physics/hydro.py','soilsens/src/physics/surface.py','soilsens/src/assessment/coupled_service.py']:
 assert hashlib.sha256((R/relative).read_bytes()).hexdigest()==baseline['source_sha256'][str(Path(relative))],relative
p=R/'soilsens/src/physics/surface.py';old=p.read_text();head=old[:old.index('class SurfaceWater:')];tail=old[old.index('def hargreaves_reference_mm_day'):]
assert 'SURFACE_EXCHANGE_VERSION' not in old
p.write_text(head+(W/'final_surface_class.py').read_text()+'\n\n'+tail)
p=R/'soilsens/src/physics/hydro.py';s=p.read_text()
old='''                    info[side]=dict(kind="surface",cells=cells,ql=ql,qv=qv,Tin=Tin,
                                    infiltration_m_s=inf,evaporation_m_s=ev,runoff_m_s=owner.runoff_rate(t_h))'''
new='''                    # Local fluxes stay local; scalar depth ledgers integrate physical face areas.
                    def area_mean(value):
                        return float(np.dot(np.broadcast_to(np.asarray(value,float),A.shape),A)/A.sum())
                    info[side]=dict(kind="surface",cells=cells,ql=ql,qv=qv,Tin=Tin,
                                    infiltration_m_s=area_mean(inf),evaporation_m_s=area_mean(ev),runoff_m_s=area_mean(owner.runoff_rate(t_h)))'''
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
old='''        top_row_mean = lambda: float(m.hy.theta[0][m.hy.active[0]].mean())
        sf = SF.SurfaceWater(env.t_h, env.rain_mm_h, native, top_row_mean, e_pot_mm_h=e_pot_mm_h)
        m.surface = sf; m.top_flux=sf.flux; m.hy.bnd["top"] = ("flux", sf.flux)'''
assert s.count(old)==1;s=s.replace(old,'        sf = SF.attach_surface(m,env.t_h,env.rain_mm_h,e_pot_mm_h=e_pot_mm_h)');p.write_text(s)
for filename in ['electrical_correction_screen.py','audit_reconstruction.py']:
 p=R/'soilsens/experiments/darmstadt'/filename;s=p.read_text()
 if filename=='electrical_correction_screen.py':
  s=s.replace('from soilsens.src.physics.surface import SurfaceWater','from soilsens.src.physics.surface import attach_surface')
  old="sf=SurfaceWater(tr,rain,model.hmat[a.bed],lambda:float(model.hy.theta[0,model.hy.active[0]].mean()),e_pot_mm_h=demand,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))"
  new="sf=attach_surface(model,tr,rain,e_pot_mm_h=demand,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))"
 else:
  old="sf=SF.SurfaceWater(tr,rain,model.hmat[bed],lambda:float(model.hy.theta[0,model.hy.active[0]].mean()),e_pot_mm_h=0.,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))"
  new="sf=SF.attach_surface(model,tr,rain,e_pot_mm_h=0.,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))"
 assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
p=R/'soilsens/experiments/darmstadt/local_surface_diagnostic.py';s=p.read_text()
needle=' original_model=C.CoupledModel.__init__;original_surface=S.SurfaceWater.__init__;original_bc=H.HydroGrid._bc_terms'
assert s.count(needle)==1
s=s.replace(needle,needle+"\n if getattr(S,'SURFACE_EXCHANGE_VERSION',None)==VERSION:\n  return original_model,original_surface,original_bc")
p.write_text(s)
print('PRODUCTION_POINTWISE_SURFACE_AND_ALL_SUPPORTED_CALLERS_INSTALLED')
