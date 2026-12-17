"""Recommended versioned SoilSens research assessment entry point.

Material and surface-boundary assumptions are explicit. The legacy low-level
service remains available for historical/scientific controls.
"""
from pathlib import Path
import copy,hashlib
from . import coupled_service as S
from .physics_profiles import FINAL_PROFILE_VERSION,final_profile_options
from ..physics.loading import load_shape


def design_manifest():
    import json
    from ..forecasting.registered_models import REGISTRY
    registry=json.loads(REGISTRY.read_text(encoding='utf8'));selected=registry['selected_replicated_variant'];model=registry['models'][selected]
    return dict(design_id=FINAL_PROFILE_VERSION,profiles=final_profile_options(),
        material_profiles=['darmstadt_sand_study'],default_forecast=selected,
        checkpoint_sha256=model['model_sha256'],scaler_sha256=model['scaler_sha256'],
        recommended_fidelity='reference',constant_verification_dt_h=.25,waveform_verification_dt_h=.125,
        surface_exchange='cellwise_lagged_surface_stress_v1',
        scope='Numerically verified, material-scoped research design; station native hydraulics remain a declared proxy. No universal soil or field-certified ampacity claim.')


def assess_final(station,issue,mode,*,material_profile,water_boundary,fidelity='reference',model=None,
                 evaporation_mm_h=None,evaporation_source=None,load_shape_spec=None,
                 search=True,proposed_A=None,prior_A=250.,pre_h=96.,horizon_h=72.,T_limit_C=90.,I_guess=None,
                 dt_h=None,verification_dt_h=None,env_override=None,save=True,
                 search_checkpoint_dir=None,tag='',**installation):
    """Assess one explicit design. Waveform values are absolute amperes.

    Surface mode requires an explicit potential-demand input and source, even
    for a zero-demand scenario. Future rain availability remains in environment
    provenance. Environment overrides are research/internal inputs, not UI data.
    """
    design=design_manifest()
    try:
        if env_override is None:
            if not float(pre_h).is_integer() or not float(horizon_h).is_integer():raise ValueError('Registered environmental forecasts require whole-hour warm-up and horizon values; fractional research windows need an explicit environment')
            pre_h,horizon_h=int(pre_h),int(horizon_h)
        if material_profile!='darmstadt_sand_study':raise ValueError('Unsupported characterized material profile; do not substitute sand for silt, loam or a station-specific soil')
        if water_boundary not in ('closed','surface') or fidelity not in ('screening','reference'):raise ValueError('Choose explicit closed/surface boundary and screening/reference fidelity')
        if water_boundary=='surface' and (evaporation_mm_h is None or not evaporation_source):raise ValueError('Surface assessment requires explicit evaporation_mm_h and evaporation_source, including a declared zero-demand scenario')
        if water_boundary=='closed' and evaporation_mm_h is not None:raise ValueError('Evaporation demand cannot be supplied to a closed surface')
        current=load_shape(load_shape_spec)
        if search and proposed_A is not None:raise ValueError('Choose a permissible-current search or a fixed proposed-current assessment; search does not report a separate proposed-current trajectory')
        if not search and current is None and proposed_A is None:raise ValueError('A fixed assessment requires an explicit proposed_A or waveform')
        if current is not None:
            current(0.);current(float(horizon_h))
            if proposed_A is not None:raise ValueError('Waveform is in absolute amperes; omit proposed_A')
        if env_override is not None and env_override.mode!=mode:raise ValueError('Environment override mode does not match the declared information mode')
        selected=model or (design['default_forecast'] if mode=='trained_forecast' else 'persistence')
        profile=f'sand_{water_boundary}_{fidelity}_v2'
        actual_dt=(1. if search else (.125 if current is not None else .25)) if dt_h is None else float(dt_h)
        actual_verify=(.125 if current is not None else .25) if verification_dt_h is None else float(verification_dt_h)
        allowed={'arrangement','cable_id','burial_m','backfill_width_m','x_half_m','depth_m','circuit_spacing_m'}
        unknown=set(installation)-allowed
        if unknown:raise ValueError('Unsupported final-design installation options: '+str(sorted(unknown)))
        options=dict(installation)
        if water_boundary=='surface':options['e_pot_mm_h']=evaporation_mm_h
        actual_guess=(1. if current is not None else 500.) if I_guess is None else float(I_guess)
        metadata=dict(design_id=design['design_id'],profile_id=profile,material_profile=material_profile,water_boundary=water_boundary,fidelity=fidelity,
            forecast_model=selected,selected_model_sha256=design['checkpoint_sha256'] if selected==design['default_forecast'] else None,
            selected_scaler_sha256=design['scaler_sha256'] if selected==design['default_forecast'] else None,
            dt_h=actual_dt,verification_dt_h=actual_verify,evaporation_source=evaporation_source,
            T_limit_C=T_limit_C,search_variable='waveform_multiplier' if current is not None else 'current_A',I_guess=actual_guess,
            waveform_source_sha256=getattr(current,'implementation_sha256',None),
            input_contract='research_environment_override' if env_override is not None else 'registered_forecasting_service',
            recommended_api_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=design['scope'])
        return S.assess_coupled(station,issue,mode,selected,physics_profile=profile,prior_A=prior_A,pre_h=pre_h,horizon_h=horizon_h,
            proposed_A=proposed_A,search=search,save=save,shape_fn=current,dt_h=actual_dt,verification_dt_h=actual_verify,T_limit_C=T_limit_C,I_guess=actual_guess,
            env_override=env_override,search_checkpoint_dir=search_checkpoint_dir,tag=tag,design_metadata=metadata,**options)
    except (ValueError,TypeError) as error:
        return dict(status='unsupported_final_design',error=str(error),design_id=design['design_id'],I_star_A=None,multiplier=None,
            scope='No permissible current is produced from an unsupported design/input declaration.')
