p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\src\forecasting\inference.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')

a = 'def forecast_issue(station: str, issue, model: str = "GRU_V3") -> dict:\n    issue = pd.Timestamp(issue)\n'
assert a in s
s = s.replace(a, '''def _gru_purged(variant: str):
    import torch
    from .train import make_model
    key = f"purged_{variant}"
    if key not in _cache:
        ck = torch.load(MODELS / "purged" / f"gru_{variant}.pt", map_location="cpu", weights_only=False)
        m = make_model(ck["n_feat"], ck["hidden"]); m.load_state_dict(ck["state_dict"]); m.eval()
        _cache[key] = (m, ck)
    return _cache[key]


def checkpoint_family(model: str) -> str:
    """Label used in every result table: 'purged_corrected' (strict chronological target windows) or 'unpurged_historical'."""
    base = model.split("+")[0]
    if base.startswith("GRUp_") or base.startswith("LGBMp_"):
        return "purged_corrected"
    if base == "persistence":
        return "none"
    return "unpurged_historical"


def forecast_issue(station: str, issue, model: str = "GRU_V3") -> dict:
    """model ids: persistence | GRU_V<k> | GRUs_V<k>_s<seed> | GRUens_V<k> | LGBM_V<k> (historical, unpurged) | GRUp_V<k> | LGBMp_V<k> (purged,
    corrected) | any of the learned ids + '+PM' = learned TEMPERATURE forecast with PERSISTENCE moisture (controlled comparison)."""
    if model.endswith("+PM"):
        f = forecast_issue(station, issue, model[:-3]); g = forecast_issue(station, issue, "persistence")
        f["fc_M"] = g["fc_M"]; f["model"] = model
        return f
    issue = pd.Timestamp(issue)
''', 1)

b = '    elif model.startswith("LGBM_"):\n'
assert b in s
s = s.replace(b, '''    elif model.startswith("GRUp_"):
        import torch
        net, ck = _gru_purged(model.split("_")[1])
        with torch.no_grad():
            pT, pM = net(torch.from_numpy(np.ascontiguousarray(b["X"][:, :, :ck["n_feat"]])))
        dT = pT.numpy()[0] * sc.dT_sd[None, :]
        M = pM.numpy()[0] * sc.sm_sd[None, :] + sc.sm_mu[None, :]
    elif model.startswith("LGBMp_"):
        from . import baselines as BL
        pk = pickle.load(open(MODELS / "purged" / f"lgbm_{model.split('_')[1]}.pkl", "rb"))
        pT, pM = BL.predict_lgbm(pk["models"], b, pk["nf"])
        dT = pT[0]; M = pM[0]
''' + b, 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print('ok')
