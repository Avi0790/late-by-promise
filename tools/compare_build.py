"""Compare the results just built with the committed ones. Numbers may differ in the last digits between machines,
so they are compared with a tolerance. Documents hold rounded numbers and must be identical."""

import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def committed(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{path}"], check=True, capture_output=True, text=True).stdout


def differ(a, b, at=""):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return [] if math.isclose(a, b, rel_tol=1e-4, abs_tol=1e-6) else [f"{at}: {a} / {b}"]
    if type(a) is not type(b):
        return [f"{at}: {a} / {b}"]
    if isinstance(a, dict):
        return [f"{at}: keys"] if a.keys() != b.keys() else [x for k in a for x in differ(a[k], b[k], f"{at}/{k}")]
    if isinstance(a, list):
        return [f"{at}: length"] if len(a) != len(b) else [x for i, (u, v) in enumerate(zip(a, b)) for x in differ(u, v, f"{at}/{i}")]
    return [] if a == b else [f"{at}: {a} / {b}"]


bad = []
for p in sorted((ROOT / "results").glob("*.json")):
    bad += [f"{p.name}{x}" for x in differ(json.loads(committed(f"results/{p.name}")), json.loads(p.read_text()))]
for name in ["README.md", *(f"docs/{p.name}" for p in (ROOT / "templates/docs").glob("*.md"))]:
    if committed(name) != (ROOT / name).read_text():
        bad.append(f"{name}: text differs")
if bad:
    print(len(bad), "differences:", dict(Counter(x.split("/")[0].split(":")[0] for x in bad)))
print("\n".join(bad[:40]) or "The build matches the committed files.")
sys.exit(bool(bad))
