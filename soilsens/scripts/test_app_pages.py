import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from streamlit.testing.v1 import AppTest
import ast

APP = str(Path(__file__).resolve().parents[1] / "app" / "main.py")

# Extract WORKSPACES list from source (avoids encoding issues and running the full app)
src = open(APP, encoding="utf-8").read()
tree = ast.parse(src)
pages = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id == "WORKSPACES":
                pages = ast.literal_eval(node.value)
                break
    if pages:
        break

if not pages:
    raise RuntimeError("Could not extract WORKSPACES list from main.py")

print("Testing workspaces:", pages)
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
