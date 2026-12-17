from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/src/assessment/final_design.py';s=p.read_text();s=s.replace('    from ..forecasting.registered_models import manifest\n    registry=manifest();selected=',"    import json\n    from ..forecasting.registered_models import REGISTRY\n    registry=json.loads(REGISTRY.read_text(encoding='utf8'));selected=");p.write_text(s)
p=R/'soilsens/src/assessment/physics_profiles.py';s=p.read_text().replace("'Profile mesh must be4mm or finer; geometry guards still apply'","f'Profile mesh must be {base[\"h_fine_m\"]} m or finer; geometry guards still apply'").replace("'Profile requires at least8 cable sectors'","f'Profile requires at least {base[\"angular_sectors\"]} cable sectors'");p.write_text(s)
p=R/'soilsens/tests/test_fixed_waveform_service.py';s=p.read_text();old=" frozen=service();first=assess(frozen,proposed_A=100.,search_checkpoint_dir=tmp_path)";new=""" # Historical service journals must not be rebound to changed production dependencies.
 import json,hashlib
 from soilsens.experiments.coupled.framework_service import ROOT,SNAPSHOT
 pinned=json.loads((SNAPSHOT/'manifest.json').read_text())['files_sha256']
 changed=[p for p,h in pinned.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
 if changed:
  with pytest.raises(ValueError,match='Frozen framework dependency changed'):service()
  return
 frozen=service();first=assess(frozen,proposed_A=100.,search_checkpoint_dir=tmp_path)""";assert old in s;s=s.replace(old,new);p.write_text(s)
tests=r'''"""Production adoption contracts, independent of experimental monkeypatches."""
import json,hashlib
from types import SimpleNamespace
import numpy as np
import pytest
from soilsens.src.physics import surface as SF
from soilsens.src.physics.loading import load_shape
from soilsens.src.assessment import final_design as F
from soilsens.src.assessment.physics_profiles import resolve_physics_profile,final_profile_options
from test_hydro import SAND,FBF,grid


def test_pointwise_dry_wet_stress_with_unequal_surface_areas_and_conservation():
 g=grid(nx=2,ny=1,theta=np.array([[.02,.10]]),vapour=True,vapour_storage=True,gravity=False)
 # Change geometry consistently at construction.
 from soilsens.src.physics import hydro as H
 g=H.HydroGrid(np.array([.01,.03]),np.array([.02]),np.array([0.,.02]),g.mat_names,{'sand':SAND},g.theta,vapour=True,vapour_storage=True,gravity=False)
 sf=SF.SurfaceWater([0.,1.],[0.,0.],SAND,lambda:g.theta[0].copy(),e_pot_mm_h=.2,cell_areas=g.dx)
 g.bnd['top']=('flux',sf.flux);T=np.full((1,2),20.);g.temperature=T.copy()
 inf,ev=sf.exchange(0.);assert ev[0]==0 and ev[1]>0
 expected=.75*.2/1000/3600
 assert abs(sf.area_mean(ev)-expected)<1e-20
 before=g.total_water_m3_per_m();result=g.step(1.,T,1/3600.)
 assert abs(before-g.total_water_m3_per_m()-expected*g.dx.sum())<1e-11
 assert result.mass_residual_rel<1e-8
 sf.account(0.,1.);assert sf.evaporated_m>0


def test_attach_routes_actual_top_materials_and_accepted_state():
 hy=SimpleNamespace(active=np.array([[True,False,True]]),mat_names=np.array([['fbf','void','sand']]),theta=np.array([[.03,0.,.1]]),dx=np.array([.01,.02,.04]))
 model=SimpleNamespace(hy=hy,hmat={'fbf':FBF,'sand':SAND},physical_options={},_set_boundaries=lambda:None)
 sf=SF.attach_surface(model,[0.,1.],[1.,1.],e_pot_mm_h=.2)
 assert sf.material_names==('fbf','sand') and sf.cell_areas.tolist()==[.01,.04]
 inf,ev=sf.exchange(.5)
 for i,m in enumerate([FBF,SAND]):
  assert inf[i]==min(1/1000/3600,float(m.K_tab[-1]))
  expected=np.clip((hy.theta[0,[0,2]][i]-m.theta_of(-153.))/(m.theta_of(-3.4)-m.theta_of(-153.)),0.,1.)*.2/1000/3600
  assert abs(ev[i]-expected)<1e-20
 hy.theta[0,2]=.02
 assert sf.exchange(.5)[1][1]==0.


def test_profiles_preserve_material_scope_and_reference_numerics():
 profiles=final_profile_options();assert len(profiles)==4
 for name,options in profiles.items():
  resolved,meta=resolve_physics_profile(name,{})
  assert resolved==options and resolved['balanced'] is False
  assert resolved['native_init']=='background' and resolved['liquid_face']=='integral'
  if 'reference' in name:assert resolved['h_fine_m']==.002 and resolved['angular_sectors']==32
  if 'surface' in name:assert resolved['use_surface'] and resolved['h_max_y_m']<=.02
 with pytest.raises(ValueError):resolve_physics_profile('sand_closed_reference_v2',dict(angular_sectors=8))
 with pytest.raises(ValueError):resolve_physics_profile('sand_closed_screening_v2',dict(native_proxy='loam'))


def test_loading_is_immutable_declarative_and_has_source_identity():
 spec=dict(t_h=[0.,.35,2.],values_A=[100.,600.,100.],interpolation='hold');fn=load_shape(spec)
 spec['values_A'][0]=900.;assert fn(0.)==100. and fn(.35)==600.
 assert fn.spec['values_A'][0]==100. and len(fn.implementation_sha256)==64
 with pytest.raises(ValueError):fn(3.)


def test_manifest_reads_development_selected_registry_with_actual_hashes():
 from soilsens.src.forecasting.registered_models import REGISTRY,ROOT
 d=F.design_manifest();r=json.loads(REGISTRY.read_text());m=r['models'][d['default_forecast']]
 assert d['default_forecast']==r['selected_replicated_variant']=='GRUr_V4'
 assert hashlib.sha256((ROOT/m['model_path']).read_bytes()).hexdigest()==d['checkpoint_sha256']
 assert hashlib.sha256((ROOT/m['scaler_path']).read_bytes()).hexdigest()==d['scaler_sha256']


def test_final_api_binds_waveform_units_forecaster_and_surface_provenance(monkeypatch):
 calls=[]
 monkeypatch.setattr(F.S,'assess_coupled',lambda *a,**kw:calls.append((a,kw)) or dict(status='ok'))
 wave=dict(t_h=[0.,72.],values_A=[500.,500.])
 result=F.assess_final('test','2020-01-01','trained_forecast',material_profile='darmstadt_sand_study',water_boundary='surface',evaporation_mm_h=.1,evaporation_source='declared demand scenario',load_shape_spec=wave)
 assert result['status']=='ok';a,kw=calls[-1]
 assert a[-1]=='GRUr_V4' and kw['I_guess']==1. and kw['verification_dt_h']==.125
 assert kw['physics_profile']=='sand_surface_reference_v2' and kw['e_pot_mm_h']==.1
 assert kw['design_metadata']['search_variable']=='waveform_multiplier'
 assert kw['design_metadata']['evaporation_source']=='declared demand scenario'
 assert F.assess_final('test','2020-01-01','persistence',material_profile='loam',water_boundary='closed')['I_star_A'] is None
 assert F.assess_final('test','2020-01-01','persistence',material_profile='darmstadt_sand_study',water_boundary='surface')['status']=='unsupported_final_design'


def test_final_closed_api_matches_low_level_and_resumes_current_journal(tmp_path,monkeypatch):
 from test_fixed_waveform_service import env
 kwargs=dict(material_profile='darmstadt_sand_study',water_boundary='closed',fidelity='screening',arrangement='single_direct',search=False,proposed_A=100.,prior_A=100.,pre_h=2.,horizon_h=2.,dt_h=.5,env_override=env(),save=False)
 a=F.assess_final('test','2020-01-01','persistence',search_checkpoint_dir=tmp_path,**kwargs)
 b=F.S.assess_coupled('test','2020-01-01','persistence',physics_profile='sand_closed_screening_v2',arrangement='single_direct',search=False,proposed_A=100.,prior_A=100.,pre_h=2.,horizon_h=2.,dt_h=.5,env_override=env(),save=False)
 assert a['status']==b['status']=='ok' and a['peak_C_at_proposed']==b['peak_C_at_proposed']
 monkeypatch.setattr(F.S.C.CoupledModel,'run',lambda *a,**k:(_ for _ in ()).throw(AssertionError('Reintegrated completed trajectory')))
 resumed=F.assess_final('test','2020-01-01','persistence',search_checkpoint_dir=tmp_path,**kwargs)
 assert resumed['status']=='ok' and resumed['peak_C_at_proposed']==a['peak_C_at_proposed']
 assert resumed['design']['profile_id']=='sand_closed_screening_v2'
'''
(R/'soilsens/tests/test_final_design.py').write_text(tests)
print('FINAL_ADOPTION_TESTS_INSTALLED')
