"""Classify lidar-only cells (from verify.py --cells) as tree-like or structure-like using raw point spread.
   uv run python classify_cells.py cells.json"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.6
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
d, g = r["dsm"], r["dem"]
nx = d["nx"]
cells = json.load(open(sys.argv[1]))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
from collections import Counter
cnt = Counter(); out = []
for x, y in cells:
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    i, j = int(round((x - d["x0"]) / d["cell"])), int(round((y - d["y0"]) / d["cell"]))
    zd, zg = d["z"][j * nx + i], g["z"][j * nx + i]
    sp = (np.percentile(z, 95) - np.percentile(z, 5)) if len(z) > 3 else -1
    kind = "tree" if (sp > 1.5 or len(z) < 3) else "flat"
    u, v = x * c + y * s, -x * s + y * c
    cnt[kind] += 1
    out.append((kind, round(u, 1), round(v, 1), round(zd, 1), round(zd - zg, 1), round(sp, 2), len(z)))
print(cnt)
for o in sorted(out, key=lambda t: (t[0], t[2])):
    if o[0] == "flat": print(o)
