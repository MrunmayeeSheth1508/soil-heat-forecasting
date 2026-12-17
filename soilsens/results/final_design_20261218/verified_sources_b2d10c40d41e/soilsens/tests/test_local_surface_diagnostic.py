import numpy as np
from soilsens.experiments.darmstadt import local_surface_diagnostic as L
from soilsens.src.physics import coupled as C,hydro as H,surface as S
from test_hydro import grid,SAND


def test_cellwise_surface_stress_and_conservative_area_accounting(monkeypatch):
 with monkeypatch.context() as patch:
  for cls,name in [(C.CoupledModel,'__init__'),(S.SurfaceWater,'__init__'),(S.SurfaceWater,'exchange'),(H.HydroGrid,'_bc_terms')]:patch.setattr(cls,name,getattr(cls,name))
  L.install()
  g=grid(nx=2,ny=1,theta=np.array([[.02,.10]]),vapour=True,vapour_storage=True,gravity=False)
  sf=S.SurfaceWater([0.,1.],[0.,0.],SAND,lambda:g.theta[0].copy(),e_pot_mm_h=.2)
  g.bnd['top']=('flux',sf.flux);temp=np.full((1,2),20.);g.temperature=temp.copy()
  _,_,info=g._bc_terms(0.,np.full((1,2),1e-8),np.ones((1,2)),np.zeros((1,2)),temp,g.u)
  top=info['top'];assert top['qv'][0]==0 and top['qv'][1]<0
  evap=top['evaporation_m_s'];assert np.isscalar(evap)
  assert abs(evap-.5*.2/1000/3600)<1e-20
  before=g.total_water_m3_per_m();result=g.step(1.,temp,1/3600.)
  assert abs(before-g.total_water_m3_per_m()-evap*g.dx.sum())<1e-11
  assert result.mass_residual_rel<1e-8


def test_local_stress_does_not_change_uniform_surface_exchange(monkeypatch):
 original=S.SurfaceWater([0.,1.],[.1,.1],SAND,lambda:.06,e_pot_mm_h=.2).exchange(.5)
 with monkeypatch.context() as patch:
  for cls,name in [(C.CoupledModel,'__init__'),(S.SurfaceWater,'__init__'),(S.SurfaceWater,'exchange'),(H.HydroGrid,'_bc_terms')]:patch.setattr(cls,name,getattr(cls,name))
  L.install();new=S.SurfaceWater([0.,1.],[.1,.1],SAND,lambda:np.full(3,.06),e_pot_mm_h=.2).exchange(.5)
  assert new[0]==original[0];np.testing.assert_allclose(new[1],original[1],rtol=0,atol=0)


def test_explicit_resume_refuses_a_different_surface_formulation(tmp_path):
 import subprocess,sys,hashlib
 from pathlib import Path
 root=Path(__file__).resolve().parents[2];folder=root/'soilsens/results/framework_20261217/physical_surface_v2/rain_ra25_y10mm';case='cass_cond_gain7_integral_rain';state=folder/(case+'_issue_state.npz')
 result=subprocess.run([sys.executable,str(Path(L.__file__)),'--root',str(root),'--out',str(tmp_path/'out'),'--resume-state',str(state),'--state-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(folder/(case+'_progress.csv')),'--resume-issue',str(state)],capture_output=True,text=True)
 assert result.returncode!=0 and 'not from this physical surface variant' in result.stderr
