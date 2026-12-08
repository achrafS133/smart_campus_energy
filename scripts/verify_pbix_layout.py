"""Quick verification of pbix Layout pages/visuals."""
import json
import sys
import zipfile
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("campus_energy_v2.pbix")
with zipfile.ZipFile(path) as z:
    layout = json.loads(z.read("Report/Layout"))

for s in layout["sections"]:
    print(f"Page: {s['displayName']} ({len(s['visualContainers'])} visuals)")
    for v in s["visualContainers"]:
        cfg = json.loads(v["config"])
        sv = cfg["singleVisual"]
        vt = sv["visualType"]
        if vt == "textbox":
            txt = sv["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["value"]
            print(f"  textbox: {txt[:60]}")
        elif "projections" in sv:
            refs = []
            for projs in sv["projections"].values():
                for p in projs:
                    refs.append(p.get("queryRef", "?"))
            print(f"  {vt}: {refs}")
