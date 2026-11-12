import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "main.py")
pages = ["1 Soil observations", "2 Forecasts", "3 Installation", "4 Simulation & ampacity", "5 Evidence", "6 Export"]
bad = 0
for p in pages:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.sidebar.radio[0].set_value(p).run()
    ex = [e.value for e in at.exception]
    print(p, "-> exceptions:", len(ex), "| errors:", [e.value for e in at.error][:2])
    for e in ex[:2]:
        print("   ", str(e)[:400])
    bad += len(ex)
print("TOTAL exceptions", bad)
