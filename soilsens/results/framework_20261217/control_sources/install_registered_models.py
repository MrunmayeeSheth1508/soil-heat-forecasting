from pathlib import Path
import shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
for name in ['registered_models.py','operational_baselines.py']:shutil.copy2(W/name,R/'soilsens/src/forecasting'/name)
p=R/'soilsens/src/forecasting/inference.py';s=p.read_text()
s=s.replace('    if base.startswith("GRUp_") or base.startswith("LGBMp_"):', '    if base.startswith("GRUr_"):return "purged_replicated_v2"\n    if base in ("STAT_DIURNAL","COND_GLOBAL"):return "development_only_operational_baseline"\n    if base.startswith("GRUp_") or base.startswith("LGBMp_"):')
s=s.replace('    if model.endswith("+PM"):', '''    if model.endswith("+VM"):
        from .registered_models import moisture_blend,manifest
        f=forecast_issue(station,issue,model[:-3]);p=forecast_issue(station,issue,"persistence")
        f["fc_M"]=moisture_blend(model[:-3],f["fc_M"],p["fc_M"]);f["model"]=model
        f["model_provenance"]=manifest(model)
        return f
    if model.endswith("+PM"):''')
s=s.replace('sc = _scaler(purged=checkpoint_family(model)=="purged_corrected")','sc = _scaler(purged=checkpoint_family(model) in ("purged_corrected","purged_replicated_v2"))')
s=s.replace('    elif model.startswith("GRU_"):', '''    elif model in ("STAT_DIURNAL","COND_GLOBAL"):
        from .operational_baselines import harmonic,conduction
        if model=="STAT_DIURNAL":predicted=harmonic(st.ST[max(0,i-167):i+1])
        else:predicted,baseline_metadata=conduction(st.ST[max(0,i-167):i+1])
        dT=predicted-T0[None,:]
        last_sm=pd.DataFrame(st.SM).ffill(limit=24).to_numpy()[i]
        M=np.repeat(last_sm[None,:],D.HORIZON,0)
    elif model.startswith("GRUr_"):
        from .registered_models import replicated_forecast
        dT,M=replicated_forecast(model,b,sc)
    elif model.startswith("GRU_"):''')
s=s.replace('    return out\n\n\ndef _gru_purged', '''    out += [f"GRUp_{v}" for v in D.VARIANTS if (MODELS/"purged"/f"gru_{v}.pt").exists()]
    out += [f"LGBMp_{v}" for v in D.VARIANTS if (MODELS/"purged"/f"lgbm_{v}.pkl").exists()]
    if (MODELS/"verified/registry.json").exists():out += [f"GRUr_{v}" for v in D.VARIANTS]
    out += ["STAT_DIURNAL","COND_GLOBAL"]
    return out


def _gru_purged''')
s=s.replace('recorded_T=st.ST[fut_idx], recorded_M=st.SM[fut_idx], recorded_P=st.P[fut_idx])', 'recorded_T=st.ST[fut_idx], recorded_M=st.SM[fut_idx], recorded_P=st.P[fut_idx], baseline_metadata=locals().get("baseline_metadata"))')
p.write_text(s)
print('Installed registered replicated forecasts, explicit moisture blends and past-only environmental baselines')
