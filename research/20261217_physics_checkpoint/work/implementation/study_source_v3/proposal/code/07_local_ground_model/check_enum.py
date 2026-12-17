"""Check all enums in the schema."""
import json
from pathlib import Path

text = Path("installation_schema.json").read_text(encoding="utf-8")
idx = 0
count = 0
while True:
    idx = text.find('"enum"', idx)
    if idx < 0:
        break
    print(text[max(0, idx - 60) : idx + 120])
    print("---")
    idx += 1
    count += 1
print(f"Total enums: {count}")
