import sys, warnings, json
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
from soilsens.src.assessment.coupled_service import assess_coupled
st, iss, phys = sys.argv[1], sys.argv[2], sys.argv[3]
kw = dict(transport=False) if phys == "thermal_only" else dict(transport=True, vapour=True)
o = assess_coupled(st, iss, "persistence", T_limit_C=90.0, prior_A=250, proposed_A=250, I_guess=550, save=False, **kw)
s = o["search"]
print(s["status"], s.get("I_star_A"), s.get("peak_C"), s.get("peak_refined_C"), s.get("verification"))
for u in s.get("unresolved_candidates", []):
    print(json.dumps(u)[:400])
