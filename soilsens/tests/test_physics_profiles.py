import pytest
from soilsens.src.assessment.physics_profiles import resolve_physics_profile,PROFILE_NAME


def test_sand_profile_resolves_verified_constitutive_and_numerical_options():
 kw,metadata=resolve_physics_profile(PROFILE_NAME,dict(arrangement='two_circuits',h_fine_m=.002,angular_sectors=16))
 assert kw['backfill_material']=='sand_bed' and kw['native_proxy']=='sand'
 assert kw['thermal_liquid_gain']==7. and kw['liquid_face']=='integral'
 assert kw['balanced'] is False and kw['transport'] is True
 assert kw['h_fine_m']==.002 and kw['angular_sectors']==16
 assert len(metadata['definition_sha256'])==64


@pytest.mark.parametrize('override',[dict(backfill_material='loam_bed'),dict(native_proxy='silt'),dict(balanced=True),dict(k_scale=.85),dict(thermal_liquid_gain=1.)])
def test_sand_profile_refuses_silent_material_or_physics_changes(override):
 with pytest.raises(ValueError):resolve_physics_profile(PROFILE_NAME,override)


def test_sand_profile_service_matches_explicit_options(monkeypatch):
 import numpy as np
 from soilsens.src.physics.environment import Environment
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics import coupled as C
 t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.1),np.zeros(len(t)),'persistence')
 monkeypatch.setattr(C,'warm_up',lambda *a,**k:(object(),[]))
 monkeypatch.setattr(C,'peak_for',lambda *a,**k:(50.,[]))
 explicit,_=resolve_physics_profile(PROFILE_NAME,{})
 a=S.assess_coupled('test','2020-01-01','persistence',env_override=env,search=False,save=False,**explicit)
 b=S.assess_coupled('test','2020-01-01','persistence',env_override=env,search=False,save=False,physics_profile=PROFILE_NAME)
 assert a['status']==b['status']=='ok'
 assert a['active_physical_options']==b['active_physical_options']
 assert a['grid']==b['grid'] and a['hydraulic_assumptions']==b['hydraulic_assumptions']
 assert b['physical_profile']['name']==PROFILE_NAME
