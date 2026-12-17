"""Second-pass expanded specs: CORRECTED (purged) checkpoints and the controlled 'temperature forecast + persistence moisture' (+PM) comparison.
Same 20 stratified cases as specs_expanded.json (case_strata.csv).  thermal_only results are independent of the moisture forecast, so +PM variants are
run only in liquid_vapour (the only mode where forecast moisture enters the solver: initial history is identical, the forecast moisture sets the far-field
hydraulic head).  Rows are labelled with checkpoint_family by summarize_expanded.py (historical_unpurged vs purged_corrected)."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
P = pd.read_csv(ROOT / "soilsens/results/coupled/case_strata.csv")
ENV_T = ["GRUp_V1", "GRUp_V2", "GRUp_V3", "GRUp_V4", "LGBMp_V3", "LGBMp_V4"]                      # thermal_only and liquid_vapour
ENV_L = ["GRUp_V3+PM", "GRUp_V4+PM", "GRUens_V3+PM", "GRUens_V4+PM"]                                # liquid_vapour only (controlled moisture comparison)
specs = []
for _, c in P.iterrows():
    for m in ENV_T:
        for ph in ("thermal_only", "liquid_vapour"):
            specs.append(dict(id=f"exp2|{c.stratum}|{c.station}|{c.issue}|trained_forecast:{m}|{ph}", station=c.station, issue=str(c.issue), mode="trained_forecast", model=m,
                              physics=ph, group="expanded2", stratum=c.stratum))
    for m in ENV_L:
        specs.append(dict(id=f"exp2|{c.stratum}|{c.station}|{c.issue}|trained_forecast:{m}|liquid_vapour", station=c.station, issue=str(c.issue), mode="trained_forecast", model=m,
                          physics="liquid_vapour", group="expanded2", stratum=c.stratum))
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_expanded2.json", "w"), indent=1)
print(len(specs), "specs")
