"""Add 'interpolate_labelled' to gap_policy enum in installation_schema.json."""
import json
from pathlib import Path

schema_path = Path(__file__).parent / "installation_schema.json"
schema = json.loads(schema_path.read_text(encoding="utf-8"))


def fix(obj):
    if isinstance(obj, dict):
        # Find any property named gap_policy that has an enum
        for k, v in obj.items():
            if k == "gap_policy" and isinstance(v, dict) and "enum" in v:
                if "interpolate_labelled" not in v["enum"]:
                    v["enum"].append("interpolate_labelled")
                    print(f"Fixed gap_policy enum: {v['enum']}")
            else:
                fix(v)
    elif isinstance(obj, list):
        for v in obj:
            fix(v)


fix(schema)
schema_path.write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
print("Done")
