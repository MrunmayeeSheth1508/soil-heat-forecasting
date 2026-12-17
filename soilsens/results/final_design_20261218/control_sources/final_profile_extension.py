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

