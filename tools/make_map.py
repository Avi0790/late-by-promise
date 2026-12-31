"""python tools/make_map.py ne_50m_admin_1_states_provinces.geojson  ->  templates/brazil.json

State outlines from Natural Earth (public domain, github.com/nvkelso/natural-earth-vector), simplified for the web page.
Needed only to change the map, not to build the project.
"""

import json
import math
import sys
from pathlib import Path


def simplify(p, eps):
    if len(p) < 3:
        return p
    (x1, y1), (x2, y2) = p[0], p[-1]
    n = math.hypot(x2 - x1, y2 - y1)
    dist = [abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / n if n else math.hypot(x - x1, y - y1) for x, y in p]
    i = max(range(len(p)), key=dist.__getitem__)
    return simplify(p[: i + 1], eps)[:-1] + simplify(p[i:], eps) if dist[i] > eps else [p[0], p[-1]]


def area(p):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:]))) / 2


out = {}
for f in json.loads(Path(sys.argv[1]).read_text())["features"]:
    if f["properties"].get("adm0_a3") != "BRA":
        continue
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    rings = [[((x + 74.1) * 11, (5.4 - y) * 11.2) for x, y in p[0]] for p in polys]
    big = max(rings, key=area)
    keep = [simplify(r, 0.5) for r in rings if area(r) > 6 or r is big]
    cx, cy = (sum(v[i] for v in big) / len(big) for i in (0, 1))
    out[f["properties"]["postal"]] = {"name": f["properties"]["name"], "d": "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in r) + "Z" for r in keep), "at": [round(cx), round(cy)]}
(Path(__file__).parents[1] / "templates/brazil.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(len(out), "states")
