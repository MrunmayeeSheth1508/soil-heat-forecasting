"""Matched, causal environmental inputs and full-horizon coupled ampacity checks.

Each mode obtains its own forecast. The selected physics options are explicit;
observed_future is always a retrospective environmental reference.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np
import pandas as pd


def input_model(mode, learned_model):
    if mode not in ('fixed_reference', 'persistence', 'trained_forecast', 'observed_future'):
        raise ValueError(f'Unknown environment mode {mode}')
    return learned_model if mode == 'trained_forecast' else 'persistence'


def mode_environment(station, issue, mode, learned_model='GRUp_V3', *, pre_h=96,
                     horizon_h=72, forecast_fn=None):
    from soilsens.src.forecasting.inference import forecast_issue
    from soilsens.src.physics.environment import build_environment
    forecast_fn = forecast_issue if forecast_fn is None else forecast_fn
    selected = input_model(mode, learned_model)
    fc = forecast_fn(station, issue, selected)
    env = build_environment(fc, mode, pre_h=pre_h, horizon_h=horizon_h)
    env.provenance.update(input_model=selected, requested_mode=mode)
    return env, selected


def environment_audit(environments):
    """Record actual data differences, independent of mode/model labels."""
    records = {}
    for mode, env in environments.items():
        future = env.t_h > 0
        history = ~future
        records[mode] = dict(
            input_model=env.provenance['input_model'],
            history_sha256=hashlib.sha256(b''.join(np.asarray(v, dtype='<f8').tobytes()
                for v in (env.T[:, history], env.theta[:, history], env.rain_mm_h[history]))).hexdigest(),
            future_sha256=hashlib.sha256(b''.join(np.asarray(v, dtype='<f8').tobytes()
                for v in (env.T[:, future], env.theta[:, future], env.rain_mm_h[future]))).hexdigest(),
        )
    if 'persistence' in environments and 'trained_forecast' in environments:
        p, g = (environments[k] for k in ('persistence', 'trained_forecast'))
        f = p.t_h > 0
        records['persistence_vs_trained'] = dict(
            max_temperature_difference_C=float(np.max(np.abs(p.T[:, f] - g.T[:, f]))),
            max_moisture_difference=float(np.max(np.abs(p.theta[:, f] - g.theta[:, f]))),
            identical_history=records['persistence']['history_sha256'] == records['trained_forecast']['history_sha256'],
            identical_future=records['persistence']['future_sha256'] == records['trained_forecast']['future_sha256'],
        )
        if not records['persistence_vs_trained']['identical_history']:
            raise ValueError('Matched forecast modes require identical observed history')
    return records



def installation_selection(specs, arrangement, experiment_set):
    if not arrangement:return specs
    if experiment_set=='installations':return [row for row in specs if row[1]==arrangement]
    return [(mode,arrangement,scenario,shape) for mode,_,scenario,shape in specs]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--resume', action='store_true')
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--set', choices=['preflight', 'modes', 'installations', 'stress'], default='preflight')
    p.add_argument('--arrangement')
    p.add_argument('--mode')
    p.add_argument('--variants', default='base,corr')
    p.add_argument('--angular', type=int)
    p.add_argument('--liquid-face', choices=['harmonic', 'integral'], default='harmonic')
    p.add_argument('--pre-h', type=int, default=96)
    p.add_argument('--station', default='ND_Northgate_5_ESE')
    p.add_argument('--issue', default='2018-05-25 08:00:00')
    p.add_argument('--model', default='GRUp_V3')
    p.add_argument('--h-fine', type=float, default=.004)
    p.add_argument('--no-search', action='store_true')
    p.add_argument('--proposed', type=float, default=750.)
    a = p.parse_args()
    r = a.root.resolve()
    if a.resume and not a.out.exists():raise ValueError('Resume directory does not exist')
    a.out.mkdir(parents=True, exist_ok=a.resume)
    sys.path[:0] = [str(r), str(r / 'proposal/code/07_local_ground_model')]
    import torch
    torch.set_num_threads(1)
    from soilsens.src.assessment import coupled_service as S
    from soilsens.src.forecasting.inference import checkpoint_family
    from soilsens.src.physics import environment as E
    from soilsens.experiments.coupled.run_matched import load_shape
    S.RUNS = a.out / 'runs'
    S.DB = S.RUNS / 'registry.sqlite'
    station, issue, model = a.station, a.issue, a.model
    if a.set == 'preflight':
        specs = [('persistence', 'single_direct', None, None)]
    elif a.set == 'modes':
        specs = [(mode, 'single_direct', None, None) for mode in
                 ['fixed_reference', 'persistence', 'trained_forecast', 'observed_future']]
    elif a.set == 'installations':
        specs = [('trained_forecast', arr, None, None) for arr in
                 ['trefoil_direct', 'single_ducted', 'two_circuits']]
    else:
        shape = load_shape(dict(t_h=[0, 8, 12, 16, 20, 32, 36, 40, 44, 56, 60, 64, 68, 72],
            values_A=[100, 100, 400, 400, 100, 100, 400, 400, 100, 100, 400, 400, 100, 100], interpolation='hold'))
        specs = [('trained_forecast', 'single_direct', dict(dT=5., theta_scale=.5), None),
                 ('trained_forecast', 'single_direct', None, shape)]
    if a.mode:
        specs = [x for x in specs if x[0] == a.mode]
    if a.arrangement:
        specs = installation_selection(specs,a.arrangement,a.set)
    if not specs:
        raise ValueError('No experiment selected')
    variants = a.variants.split(',')
    if not set(variants) <= {'base', 'corr'}:
        raise ValueError('Unknown physical variant')
    environments = {}
    # Audit both comparison inputs even when this process executes only one mode.
    for mode in sorted(set([s[0] for s in specs] + ['persistence', 'trained_forecast'])):
        env, _ = mode_environment(station, issue, mode, model, pre_h=a.pre_h)
        environments[mode] = env
        columns = {'t_h': env.t_h, 'rain_mm_h': env.rain_mm_h}
        for i, d in enumerate(E.DEPTHS_M):
            columns[f'T_{d}m_C'] = env.T[i]
            columns[f'theta_{d}m'] = env.theta[i]
        pd.DataFrame(columns).to_csv(a.out / f'{mode}_environment.csv', index=False)
    (a.out / 'forecast_input_audit.json').write_text(json.dumps(environment_audit(environments), indent=2))
    files = [r / 'soilsens/models/purged/gru_V3.pt', r / 'soilsens/models/cache/scaler.pkl',
             r / 'soilsens/src/forecasting/inference.py', r / 'soilsens/src/physics/environment.py', Path(__file__).resolve()]
    provenance = dict(forecast_family=checkpoint_family(model), learned_model=model, station=station, issue=issue,
        sha256={str(f.relative_to(r)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        request={k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()})
    (a.out / 'forecast_provenance.json').write_text(json.dumps(provenance, indent=2))
    from soilsens.src.physics import coupled as C
    original_peak = C.peak_for
    def logged_peak(*args, **kwargs):
        print('candidate', float(args[2](0.)), 'dt', args[4] if len(args) > 4 else kwargs.get('dt_h'), flush=True)
        try:
            result = original_peak(*args, **kwargs)
            print('candidate_completed', result[0] if isinstance(result, tuple) else result, flush=True)
            return result
        except BaseException as exc:
            print('candidate_refused', type(exc).__name__, str(exc), flush=True)
            raise
    C.peak_for = logged_peak
    rows = []
    for mode, arr, scenario, shape in specs:
        env = environments[mode]
        selected_model = input_model(mode, model)
        for variant in variants:
            tag = f'{mode}_{arr}_{variant}' + ('_stress' if scenario else '') + ('_pulsed' if shape else '')
            if a.resume and (a.out/(tag+'.json')).exists():
                completed=json.loads((a.out/(tag+'.json')).read_text(encoding='utf8'))
                rows.append(completed);print('SKIP_COMPLETED',tag,flush=True);continue
            kw = dict(arrangement=arr, backfill_material='sand_bed', h_fine_m=a.h_fine,
                balanced=False, transport=True, dry_endpoint_head_m=-1e5, measured_gap_policy='interpolate_labelled',
                angular_sectors=a.angular, liquid_face=a.liquid_face)
            if variant == 'corr':
                kw.update(vapour_model='cass_saito', clay_fraction=.01,
                          conductivity_convention='conductive_reference', thermal_liquid_gain=7.)
            if variant=='corr' and a.angular is not None and a.angular>=8 and a.liquid_face=='integral':kw['physics_profile']='sand_study_angular_integral_v1'
            if scenario:
                kw['scenario'] = scenario
            result = S.assess_coupled(station, issue, mode, selected_model, env_override=env,
                prior_A=250., proposed_A=a.proposed, search=not a.no_search, save=True, I_guess=500.,
                dt_h=1., pre_h=a.pre_h, shape_fn=shape, tag=tag, search_checkpoint_dir=a.out/'search_checkpoints'/tag, **kw)
            result.update(variant=variant, forecast_input_model=selected_model,
                forecast_family=checkpoint_family(selected_model),
                evaluation_scope='Causal modes use no future measured environment or local cable/moisture targets. Observed_future is retrospective. Climate stress is a scenario. Angular geometry and liquid face law apply to BOTH variants when selected; base/corr distinguishes constitutive physics. Full 72 h conductor hotspot constraint.')
            (a.out / (tag + '.json')).write_text(json.dumps(result, indent=2, default=str))
            rows.append(result)
            pd.json_normalize(rows).to_csv(a.out / 'summary.csv', index=False)
            print(tag, result['status'], result.get('I_star_A'), result.get('peak_C'), result.get('search', {}).get('error'), flush=True)


if __name__ == '__main__':
    main()
