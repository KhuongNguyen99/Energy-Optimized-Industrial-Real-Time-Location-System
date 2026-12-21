"""Make temporary R04-shaped layout data for guide layout review only."""
import json
import shutil
from pathlib import Path

here = Path(__file__).resolve().parent
src = here.parents[2] / "enclosures-M3-R03"
dst = here / "preview"
for name in ("Tag-300", "Anchor-800", "Anchor-2200"):
    target = dst / "source" / "scene" / name
    target.mkdir(parents=True, exist_ok=True)
    data = json.loads((src / "source" / "scene" / name / "layout.json").read_text())
    data["revision"] = "R04-M3"
    hooks = [r for r in data["retainers"] if r["kind"] == "deck"]
    for wire in ("W4", "W5"):
        current = [r for r in hooks if r["wire"] == wire]
        if wire == "W5" and len(current) == 1:
            clone = dict(current[0])
            clone["v"] += 4
            data["retainers"].append(clone)
            current.append(clone)
        for i, r in enumerate(current):
            r["root"] = 1 if i % 2 == 0 else -1
    (target / "layout.json").write_text(json.dumps(data, indent=2))
shutil.copy2(src / "Wire-lengths.csv", dst / "Wire-lengths.csv")
print(dst)
