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


def resolve_physics_profile(name,overrides):
    if name!=PROFILE_NAME:raise ValueError('Unknown physical study profile: '+str(name))
    options=dict(_OPTIONS)
    for key,value in overrides.items():
        if key=='h_fine_m':
            if not 0<float(value)<=.004:raise ValueError('Profile mesh must be4mm or finer; geometry guards still apply')
        elif key=='angular_sectors':
            if not isinstance(value,int) or value<8:raise ValueError('Profile requires at least8 cable sectors')
        elif key in options and value!=options[key]:
            raise ValueError('Profile conflict for '+key+'; use explicit options for a separately labelled alternative')
        elif key in ('k_scale','K_scale') and value!=1.:
            raise ValueError('Material perturbations require explicit options and separate scenario provenance')
        options[key]=value
    metadata=dict(name=name,definition_sha256=_SOURCE_SHA256,
        scope='Sand bedding and sand hydraulic native proxy only; numerically verified study hypothesis, not a universal or field-validated soil preset',
        assumptions=['Cass/Saito clay mass fraction0.01 is an explicit sand descriptor scenario',
            'Conductive reference20C is an explicit measurement-temperature scenario',
            'Published thermal-liquid gain7 is restricted to sand',
            'Unmeasured dry tail and labelled measured-curve gaps remain exposed',
            'No maintained background water source; local water evolves conservatively',
            'Full conductor hotspot, not sheath/pipe temperature, constrains ampacity'])
    return options,metadata
