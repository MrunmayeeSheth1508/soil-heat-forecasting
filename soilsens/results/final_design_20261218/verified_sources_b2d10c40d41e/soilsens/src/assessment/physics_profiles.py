"""Explicit, material-scoped study profiles; legacy API defaults are unchanged."""
from pathlib import Path
import hashlib

PROFILE_NAME='sand_study_angular_integral_v1'
_SOURCE_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
_OPTIONS=dict(backfill_material='sand_bed',native_proxy='sand',h_fine_m=.004,
              transport=True,balanced=False,moisture_policy="strict",vapour_model='cass_saito',clay_fraction=.01,
              conductivity_convention='conductive_reference',property_reference_C=20.,
              thermal_liquid_gain=7.,dry_endpoint_head_m=-1e5,
              measured_gap_policy='interpolate_labelled',liquid_face='integral',angular_sectors=8)


# This fragment is inserted before resolve_physics_profile in the production module.
FINAL_PROFILE_VERSION='consolidated_design_20261218_v1'
_FINAL_PROFILES={}
for _boundary in ('closed','surface'):
    for _fidelity in ('screening','reference'):
        _name=f'sand_{_boundary}_{_fidelity}_v2'
        _options=dict(_OPTIONS,vapour=True,vapour_storage=True,thermal_liquid=False,
            liquid_viscosity=False,stefan=False,gravity=True,backfill_init='equilibrium',
            native_init='background',footprint_correction=True,use_surface=_boundary=='surface')
        if _fidelity=='reference':_options.update(h_fine_m=.002,angular_sectors=32)
        if _boundary=='surface':_options['h_max_y_m']=.01 if _fidelity=='reference' else .02
        _FINAL_PROFILES[_name]=_options


def final_profile_options():
    return {name:dict(options) for name,options in _FINAL_PROFILES.items()}



def resolve_physics_profile(name,overrides):
    if name!=PROFILE_NAME and name not in _FINAL_PROFILES:raise ValueError('Unknown physical study profile: '+str(name))
    base=_OPTIONS if name==PROFILE_NAME else _FINAL_PROFILES[name]
    options=dict(base)
    for key,value in overrides.items():
        if key=='h_fine_m':
            if not 0<float(value)<=base['h_fine_m']:raise ValueError(f'Profile mesh must be {base["h_fine_m"]} m or finer; geometry guards still apply')
        elif key=='angular_sectors':
            if not isinstance(value,int) or value<base['angular_sectors']:raise ValueError(f'Profile requires at least {base["angular_sectors"]} cable sectors')
        elif key=='h_max_y_m' and key in base:
            if not 0<float(value)<=base[key]:raise ValueError('Surface vertical spacing must meet the selected profile cap')
        elif key in options and value!=options[key]:
            raise ValueError('Profile conflict for '+key+'; use explicit options for a separately labelled alternative')
        elif key in ('k_scale','K_scale') and value!=1.:
            raise ValueError('Material perturbations require explicit options and separate scenario provenance')
        options[key]=value
    metadata=dict(name=name,definition_sha256=_SOURCE_SHA256,resolved_options=dict(options),design_version=FINAL_PROFILE_VERSION if name in _FINAL_PROFILES else 'legacy_study_v1',
        scope='Sand bedding and sand hydraulic native proxy only; numerically verified study hypothesis, not a universal or field-validated soil preset',
        assumptions=['Cass/Saito clay mass fraction0.01 is an explicit sand descriptor scenario',
            'Conductive reference20C is an explicit measurement-temperature scenario',
            'Published thermal-liquid gain7 is restricted to sand',
            'Unmeasured dry tail and labelled measured-curve gaps remain exposed',
            'No maintained background water source; local water evolves conservatively',
            'Full conductor hotspot, not sheath/pipe temperature, constrains ampacity'])
    return options,metadata
