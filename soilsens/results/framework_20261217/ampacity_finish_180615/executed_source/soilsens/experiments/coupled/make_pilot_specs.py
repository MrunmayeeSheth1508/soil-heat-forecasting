"""Build the pilot spec list: 3 pre-specified admissible cases (seeded random choice, distinct stations) x 4 environmental modes x 2 physics modes."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
d = pd.read_csv(ROOT / "soilsens/results/coupled/case_admissibility.csv")
d = d[d.admissible]
rng = np.random.default_rng(42)
stations = sorted(d.station.unique())
pick = rng.choice(stations, 3, replace=False)
cases = [d[d.station == s].sample(1, random_state=42).iloc[0] for s in pick]
specs = []
for c in cases:
    for env, model in (("fixed_reference", None), ("persistence", None), ("trained_forecast", "GRUens_V3"), ("observed_future", None)):
        for phys in ("thermal_only", "liquid_vapour"):
            specs.append(dict(id=f"pilot|{c.station}|{c.issue}|{env}|{phys}", station=c.station, issue=str(c.issue), mode=env, model=model or "GRUens_V3",
                              physics=phys, group="pilot"))
(ROOT / "soilsens/results/coupled").mkdir(parents=True, exist_ok=True)
json.dump(specs, open(ROOT / "soilsens/results/coupled/specs_pilot.json", "w"), indent=1)
print(len(specs), [(c.station, str(c.issue)) for c in cases])
