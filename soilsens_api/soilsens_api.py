"""SoilSens local API server: connects the website (front end) to the repo's Python back end.

Run from the repository root:
    python soilsens_api/soilsens_api.py            # then open http://127.0.0.1:8765
Options: --port 8765  --host 127.0.0.1  --site path/to/SoilSens_Website.html

Standard library only (no Flask/FastAPI needed). Uses PyTorch if it is installed,
otherwise a verified NumPy re-implementation of the GRU (matches stored predictions).

Endpoints (all JSON):
  GET  /api/health                       backend status, commit, default model
  GET  /api/design                       assess_final design_manifest()
  GET  /api/stations                     stations with archived data
  GET  /api/forecast?station=&issue=&model=   168 h history + 72 h forecast (fast, ~1 s)
  GET  /api/results                      final-design results tables from the repo (instant)
  POST /api/assess                       start a final-design rating job (slow: minutes)
  GET  /api/jobs/<id>                    job status / result
Numerical jobs run one at a time in a separate process, as API_UI_HANDOVER.md requires.
"""
import argparse, json, os, sys, time, uuid, hashlib, threading, traceback, subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

import numpy as np
import pandas as pd
import nptorch_shim
BACKEND = nptorch_shim.install()

FINAL = ROOT / 'soilsens/results/final_design_20261218'
CONS = ROOT / 'soilsens/results/framework_20261217/consolidated'
JOBDIR = ROOT / 'soilsens/results/api_jobs'
WET_HINT = ('outside the measured conductivity curve', 'unsampled gap', 'wet')
SCOPE = ('SoilSens targets hot and dry soil conditions. Wet soil outside the measured '
         'Darmstadt sand curve is refused on purpose and is future scope.')


def _r(a, d=2):
    a = np.asarray(a, float).ravel()
    return [None if not np.isfinite(x) else round(float(x), d) for x in a]


def _clean(o):
    if isinstance(o, dict): return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, np.ndarray): return _clean(o.tolist())
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, (pd.Timestamp, np.datetime64)): return str(pd.Timestamp(o))
    if isinstance(o, Path): return str(o)
    if isinstance(o, (str, int, bool)) or o is None: return o
    return str(o)


def git_commit():
    try: return subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'], text=True).strip()
    except Exception: return 'unknown'


# ---------------- forecasting (fast, in-process) ----------------
def forecast(station, issue, model='GRUr_V4'):
    from soilsens.src.forecasting import data as D
    from soilsens.src.forecasting.inference import forecast_issue
    issue = pd.Timestamp(issue)
    f = forecast_issue(station, issue, model)
    p = forecast_issue(station, issue, 'persistence') if model != 'persistence' else f
    st = D.load_arrays(station)
    i = int(D.issue_indices(st, (2012, 2021), issues=pd.DatetimeIndex([issue]))[0])
    idx = np.arange(i - 167, i + 73)
    fcT, fcM = np.asarray(f['fc_T']), np.asarray(f['fc_M'])
    obsT = st.ST[i + 1:i + 73]
    mae = np.nanmean(np.abs(fcT - obsT), 0); pmae = np.nanmean(np.abs(np.asarray(p['fc_T']) - obsT), 0)
    wet20 = float(np.nanmean(st.SM[i - 23:i + 1, 2]))
    return dict(station=station, issue=str(issue), model=model, backend=BACKEND, depths_cm=[5, 10, 20, 50, 100],
        t0=str(st.index[i]), hours=list(range(-167, 73)),
        T=[_r(st.ST[idx, d]) for d in range(5)], M=[_r(st.SM[idx, d], 3) for d in range(5)],
        Tair=_r(st.CTX[idx, 0], 1), solar=_r(st.CTX[idx, 1], 0), RH=_r(st.CTX[idx, 2], 0), P=_r(st.P[idx], 1),
        fcT=[_r(fcT[:, d]) for d in range(5)], fcM=[_r(fcM[:, d], 3) for d in range(5)],
        persT=[_r(np.asarray(p['fc_T'])[:, d]) for d in range(5)],
        mae_C=_r(mae, 3), persistence_mae_C=_r(pmae, 3), moisture20_now=round(wet20, 3),
        regime='wet (future scope)' if wet20 >= 0.30 else 'dry/hot (in scope)',
        provenance=_clean(f.get('model_provenance') or {}))


def stations():
    from soilsens.src.forecasting import data as D
    d = Path(D.__file__).resolve()
    names = set()
    for base in [ROOT / 'soilsens/data', ROOT / 'data']:
        if base.exists():
            for p in base.rglob('*.parquet'):
                if p.stem.count('_') >= 2: names.add(p.stem)
    if not names:
        try:
            names = set(pd.read_csv(FINAL.parent / 'framework_20261217/forecast_evaluation/by_station.csv')['station'])
        except Exception: pass
    return sorted(names)


# ---------------- precomputed final-design results ----------------
_RESULTS = None
def results():
    global _RESULTS
    if _RESULTS is not None: return _RESULTS
    reg = pd.read_csv(CONS / 'Ampacity_45_Register.csv')
    cases = []
    for cid, g in reg.groupby('case_id', sort=True):
        stn = '_'.join(cid.split('_')[1:-1]); day = cid.split('_')[-1]
        modes = {}
        for _, row in g.iterrows():
            ok = row['status'] == 'ok'
            modes[row['label']] = dict(status='ok' if ok else 'out_of_scope_wet', I_star_A=None if not ok else round(float(row['I_star_A']), 2),
                                       peak_C=None if not ok else round(float(row['verified_peak_C']), 2),
                                       note=None if ok else str(row['error']))
        cases.append(dict(case_id=cid, station=stn, date=f'{day[:4]}-{day[4:6]}-{day[6:]}', stratum=g['stratum'].iloc[0],
                          in_scope=bool((g['status'] == 'ok').all()), modes=modes))
    def table(path):
        d = pd.read_csv(path); return json.loads(d.to_json(orient='records'))
    _RESULTS = dict(scope=SCOPE, cases=cases,
        rating_summary=table(FINAL / 'Final_Compatible_Screening_Ratings.csv'),
        replay_summary=table(FINAL / 'Final_Compatible_Screening_Replays.csv'),
        reference_case=table(FINAL / 'Final_Reference_Rating_Comparison.csv'),
        darmstadt=table(FINAL / 'Final_Darmstadt_Matched_Metrics.csv'),
        forecast_metrics=table(FINAL / 'Final_Forecast_Metrics_Unchanged_Model.csv'))
    return _RESULTS


# ---------------- slow numerical jobs (separate process) ----------------
def _run_assess(req):
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT))
    import nptorch_shim; nptorch_shim.install()
    from soilsens.src.assessment import assess_final
    kw = dict(req)
    station, issue, mode = kw.pop('station'), kw.pop('issue'), kw.pop('mode')
    kw.setdefault('material_profile', 'darmstadt_sand_study'); kw.setdefault('water_boundary', 'closed')
    kw.setdefault('fidelity', 'screening'); kw.setdefault('arrangement', 'single_direct')
    kw.setdefault('prior_A', 250.); kw.setdefault('pre_h', 96); kw.setdefault('horizon_h', 72); kw.setdefault('T_limit_C', 90.)
    kw['save'] = False
    t0 = time.time()
    out = assess_final(station, issue, mode, **kw)
    keep = {k: out.get(k) for k in ('status', 'error', 'I_star_A', 'multiplier', 'peak_C', 't_peak_h', 'min_margin_C', 'peak_C_at_proposed',
                                    'station', 'issue', 'mode', 'model', 'T_limit_C', 'design') if k in out}
    s = out.get('search') or {}
    keep['verification'] = dict(s.get('verification') or {})
    for k in ('verified_dt_h', 'accepted_trajectory_dt_h', 'lower_A', 'upper_A'):
        if k in s: keep['verification'][k] = s[k]
    flags = keep['verification']
    keep['usable_rating'] = bool(keep.get('status') == 'ok' and all(flags.get(k) for k in ('satisfies_limit_refined', 'resolved_thermal_upper_bracket', 'plus_1_exceeds')))
    keep['runtime_s'] = round(time.time() - t0, 1)
    return _clean(keep)


class Jobs:
    def __init__(self):
        self.pool = ProcessPoolExecutor(max_workers=1); self.jobs = {}; self.lock = threading.Lock()
        JOBDIR.mkdir(parents=True, exist_ok=True)
        self.seed()

    @staticmethod
    def key(req):
        return hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()[:16]

    def seed(self):
        """Pre-load the repository's own final-compatible screening ratings (Ampacity_45_Register.csv)
        so the benchmark days answer instantly. Any other request runs assess_final live."""
        try: reg = pd.read_csv(CONS / 'Ampacity_45_Register.csv')
        except Exception: return
        mode_of = {'GRUr_V4': 'trained_forecast', 'persistence': 'persistence', 'fixed_reference': 'fixed_reference', 'observed_future': 'observed_future'}
        for _, r in reg.iterrows():
            if r['label'] not in mode_of: continue
            cid = r['case_id']; stn = '_'.join(cid.split('_')[1:-1]); d = cid.split('_')[-1]
            req = dict(station=stn, issue=f'{d[:4]}-{d[4:6]}-{d[6:]} 08:00', mode=mode_of[r['label']], fidelity='screening')
            if r['status'] == 'ok':
                res = dict(status='ok', I_star_A=float(r['I_star_A']), peak_C=float(r['verified_peak_C']), usable_rating=True,
                           verification=dict(satisfies_limit_refined=True, resolved_thermal_upper_bracket=True, plus_1_exceeds=True,
                                             lower_A=float(r['lower_A']), upper_A=float(r['upper_A']), verified_dt_h=float(r['refined_dt_h'])),
                           source='repository result (Ampacity_45_Register.csv), same assess_final configuration', runtime_s=0)
            else:
                res = dict(status='out_of_scope_wet', error=str(r['error']), scope=SCOPE, source='repository result (Ampacity_45_Register.csv)', runtime_s=0)
            f = JOBDIR / f'{self.key(req)}.json'
            if not f.exists(): f.write_text(json.dumps(res))

    def submit(self, req):
        if not req.get('station') or not req.get('issue') or not req.get('mode'):
            return dict(status='bad_request', error='station, issue and mode are required')
        if req.get('mode') not in ('fixed_reference', 'persistence', 'trained_forecast', 'observed_future'):
            return dict(status='bad_request', error='mode must be fixed_reference, persistence, trained_forecast or observed_future')
        req = {k: req[k] for k in ('station', 'issue', 'mode', 'fidelity') if k in req} | {k: v for k, v in req.items() if k not in ('station', 'issue', 'mode', 'fidelity')}
        req.setdefault('fidelity', 'screening')
        jid = self.key(req)
        cached = JOBDIR / f'{jid}.json'
        with self.lock:
            if cached.exists():
                self.jobs[jid] = dict(id=jid, state='done', request=req, result=json.loads(cached.read_text()))
            elif jid not in self.jobs or self.jobs[jid]['state'] == 'failed':
                job = dict(id=jid, state='running', request=req, started=time.time())
                self.jobs[jid] = job
                fut = self.pool.submit(_run_assess, req)
                fut.add_done_callback(lambda f, j=job: self._done(j, f))
            return self.view(jid)

    def _done(self, job, fut):
        try:
            res = fut.result()
            if res.get('status') != 'ok' and any(h in str(res.get('error', '')).lower() for h in WET_HINT):
                res['status'] = 'out_of_scope_wet'; res['scope'] = SCOPE
            job['result'] = res; job['state'] = 'done'
            (JOBDIR / f"{job['id']}.json").write_text(json.dumps(res))
        except Exception as e:
            msg = str(e)
            job['result'] = dict(status='out_of_scope_wet' if any(h in msg.lower() for h in WET_HINT) else 'failed', error=msg, scope=SCOPE)
            job['state'] = 'done' if job['result']['status'] == 'out_of_scope_wet' else 'failed'

    def view(self, jid):
        j = self.jobs.get(jid)
        if not j: return dict(status='not_found')
        v = dict(id=jid, state=j['state'], request=j['request'])
        if j['state'] == 'running': v['elapsed_s'] = round(time.time() - j['started'], 1)
        if 'result' in j: v['result'] = j['result']
        return v


def make_handler(site, jobs):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a): sys.stderr.write('[api] ' + fmt % a + '\n')

        def _send(self, code, body, ctype='application/json'):
            data = body if isinstance(body, bytes) else json.dumps(_clean(body)).encode()
            self.send_response(code); self.send_header('Content-Type', ctype)
            self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)

        def do_OPTIONS(self): self._send(204, b'', 'text/plain')

        def do_GET(self):
            u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path in ('/', '/index.html'):
                    return self._send(200, Path(site).read_bytes(), 'text/html; charset=utf-8')
                if u.path == '/api/health':
                    from soilsens.src.assessment import design_manifest
                    m = design_manifest()
                    return self._send(200, dict(status='ok', backend=BACKEND, commit=git_commit(), design_id=m['design_id'],
                                                default_model=m['default_forecast'], scope=SCOPE))
                if u.path == '/api/design':
                    from soilsens.src.assessment import design_manifest
                    return self._send(200, design_manifest())
                if u.path == '/api/stations': return self._send(200, dict(stations=stations()))
                if u.path == '/api/results': return self._send(200, results())
                if u.path == '/api/forecast':
                    return self._send(200, forecast(q['station'], q.get('issue', '2020-08-12 08:00'), q.get('model', 'GRUr_V4')))
                if u.path.startswith('/api/jobs/'): return self._send(200, jobs.view(u.path.rsplit('/', 1)[-1]))
                return self._send(404, dict(status='not_found'))
            except Exception as e:
                traceback.print_exc(); return self._send(400, dict(status='error', error=str(e)))

        def do_POST(self):
            u = urlparse(self.path)
            try:
                n = int(self.headers.get('Content-Length', 0)); req = json.loads(self.rfile.read(n) or b'{}')
                if u.path == '/api/assess': return self._send(200, jobs.submit(req))
                return self._send(404, dict(status='not_found'))
            except Exception as e:
                traceback.print_exc(); return self._send(400, dict(status='error', error=str(e)))
    return H


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--site', default=str(HERE / 'SoilSens_Website.html'))
    a = ap.parse_args()
    jobs = Jobs()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(a.site, jobs))
    print(f'SoilSens API ({BACKEND} GRU backend, commit {git_commit()}) on http://{a.host}:{a.port}')
    srv.serve_forever()
