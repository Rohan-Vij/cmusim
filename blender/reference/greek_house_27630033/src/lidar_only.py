# Classify the verify's lidar-only cells (DSM > DEM + 2.5 m, more than one cell from the model) by their raw points.
#   cd pipeline && uv run python ../blender/reference/greek_house_27630033/src/lidar_only.py
# Re-implements verify_against_lidar.py's masks without Blender: the model plan is FOOT (+ the S chimney) from
# src/massing.py, sampled at the DSM cell corners exactly like the verify's ray casts.
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "ref.json")
r = json.load(open(REF))
src = open(os.path.join(HERE, "massing.py")).read()
FOOT = eval(re.search(r"FOOT = (\[.*?\])\n\n", src, re.S).group(1))
CH = (241.40, 244.20, 118.30, 120.20)
TH = math.radians(-23.6)
c, s = math.cos(TH), math.sin(TH)


def to_g(x, y):
    return x * c + y * s, -x * s + y * c


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def seg_d(p, a, b):
    p, a, b = map(np.asarray, (p, a, b))
    t = max(0.0, min(1.0, float(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9))))
    return float(np.linalg.norm(a + (b - a) * t - p))


osm = r["footprint"][0]
near = lambda x, y, d: any(seg_d((x, y), osm[i], osm[(i + 1) % len(osm)]) < d for i in range(len(osm)))
dsm, dem = r["dsm"], r["dem"]
nx, ny, cs = dsm["nx"], dsm["ny"], dsm["cell"]
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cs, dsm["y0"] + j * cs
        if not (pip(x, y, osm) or near(x, y, 6.0)):
            continue
        u, v = to_g(x, y)
        if pip(u, v, FOOT) or (CH[0] <= u <= CH[1] and CH[2] <= v <= CH[3]):
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
P = np.array(r["points"]).reshape(-1, 3)
neigh = [n["outer"] for n in r["neighbors"]]
cls = {}
rows = []
for i, j in only:
    x, y = dsm["x0"] + i * cs, dsm["y0"] + j * cs
    u, v = to_g(x, y)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    zg = dem["z"][j * nx + i]
    zz = P[m, 2] - zg
    hmax = float(zz.max()) if m.any() else float("nan")
    spread = float(np.std(P[m, 2])) if m.sum() > 1 else 0.0
    in_nb = any(pip(x, y, nb) for nb in neigh)
    if in_nb:
        k = "neighbour"
    elif not m.any():
        k = "dsm-only (no class-1 points)"
    elif hmax > 4.0:
        k = "tree crown (> 4 m)"
    elif spread > 0.35:
        k = "low vegetation (rough, < 4 m)"
    else:
        k = "flat low surface (terrace / furniture, < 4 m)"
    cls[k] = cls.get(k, 0) + 1
    rows.append((k, round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(hmax, 2), round(spread, 2), int(m.sum())))
print("model cells", len(cov_m), "lidar cells", len(cov_l), "lidar-only beyond 1 m", len(only),
      "tolerant IoU", round(1 - len(only) / max(len(cov_m | cov_l), 1), 4))
for k, n in sorted(cls.items(), key=lambda t: -t[1]):
    print(f"{n:3d}  {k}")
if "-v" in sys.argv:
    for row in sorted(rows):
        print(row)
