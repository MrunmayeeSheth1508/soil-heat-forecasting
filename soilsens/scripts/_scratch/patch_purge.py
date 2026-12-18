base = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\src\forecasting'

def patch(path, pairs):
    s = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert a in s, a[:70]
        s = s.replace(a, b, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))

patch(base + r'\data.py', [
    ('def fit(stations: List[StationArrays], years: Tuple[int, int]) -> "Scaler":',
     'def fit(stations: List[StationArrays], years: Tuple[int, int], purge_end: "Optional[pd.Timestamp]" = None) -> "Scaler":'),
    ('            ii = issue_indices(s, years, stride_days=3)\n            if len(ii):',
     '            ii = issue_indices(s, years, stride_days=3)\n            if purge_end is not None:          # purged protocol: the 24 h change must lie inside the training period\n                ii = ii[(s.index[ii] + pd.Timedelta(hours=24)) < purge_end]\n            if len(ii):'),
])
patch(base + r'\train.py', [
    ('def _assemble(stations: Dict[str, D.StationArrays], sc: D.Scaler, years, stride, issues=None):',
     'def _assemble(stations: Dict[str, D.StationArrays], sc: D.Scaler, years, stride, issues=None, end_before=None):'),
    ('        if len(ii) == 0:\n            continue\n        b = D.build(st, ii, sc, "V4")',
     '        if end_before is not None:            # purged protocol: the whole 72 h target window must end before the next split begins\n            ii = ii[(st.index[ii] + pd.Timedelta(hours=D.HORIZON)) < end_before]\n        if len(ii) == 0:\n            continue\n        b = D.build(st, ii, sc, "V4")'),
    ('def build_all():\n    CACHE.mkdir(parents=True, exist_ok=True)',
     'def build_all(purge=False, cache=None):\n    CACHE_ = cache or (CACHE_PURGED if purge else CACHE)\n    CACHE_.mkdir(parents=True, exist_ok=True)'),
    ('    sc = D.Scaler.fit(list(stations.values()), TRAIN_Y)',
     '    sc = D.Scaler.fit(list(stations.values()), TRAIN_Y, purge_end=pd.Timestamp("2016-01-01") if purge else None)'),
    ('    sets = {"train": _assemble(stations, sc, TRAIN_Y, TRAIN_STRIDE),\n            "val": _assemble(stations, sc, VAL_Y, TRAIN_STRIDE),',
     '    sets = {"train": _assemble(stations, sc, TRAIN_Y, TRAIN_STRIDE, end_before=pd.Timestamp("2016-01-01") if purge else None),\n            "val": _assemble(stations, sc, VAL_Y, TRAIN_STRIDE, end_before=pd.Timestamp("2018-01-01") if purge else None),'),
    ('    pickle.dump(sc, open(CACHE / "scaler.pkl", "wb"))\n    for nm, s in sets.items():\n        np.savez_compressed(CACHE / f"{nm}.npz", **s)',
     '    pickle.dump(sc, open(CACHE_ / "scaler.pkl", "wb"))\n    for nm, s in sets.items():\n        np.savez_compressed(CACHE_ / f"{nm}.npz", **s)'),
    ('              open(CACHE / "build_info.json", "w"), indent=1)', '              open(CACHE_ / "build_info.json", "w"), indent=1)'),
    ('def load_sets():\n    return {nm: dict(np.load(CACHE / f"{nm}.npz", allow_pickle=True)) for nm in ("train", "val", "eval_all", "eval_spell")}, \\\n        pickle.load(open(CACHE / "scaler.pkl", "rb"))',
     'def load_sets(cache=None):\n    c = cache or CACHE\n    return {nm: dict(np.load(c / f"{nm}.npz", allow_pickle=True)) for nm in ("train", "val", "eval_all", "eval_spell")}, \\\n        pickle.load(open(c / "scaler.pkl", "rb"))'),
    ('CACHE = ROOT / "models" / "cache"\n', 'CACHE = ROOT / "models" / "cache"\nCACHE_PURGED = ROOT / "models" / "cache_purged"      # strict chronological target-window separation (see scripts/build_purged_cache.py)\n'),
])
print("patched")
