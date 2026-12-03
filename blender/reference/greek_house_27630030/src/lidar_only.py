# Classify the verify's lidar-only cells (DSM > DEM + 2.5 m, more than one cell from the model) by their raw points.
#   cd pipeline && uv run python ../blender/reference/greek_house_27630030/src/lidar_only.py [-v]
# Re-implements verify_against_lidar.py's masks without Blender: the model plan is the union of SB, NB, SHEDS and
# STACKS from src/massing.py (grid G), sampled at the DSM cell corners exactly like the verify's ray casts.
# A cell whose points are flat (spread <= 0.35 m) and high (> 4 m) is reported as "FLAT HIGH" so a missed roof can't
# hide among the trees.
import ast
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "..", "ref.json")))
src = open(os.path.join(HERE, "massing.py")).read()


def grab(name):
    """literal list assigned to `name` at column 0 in massing.py (comments stripped, brackets matched)."""
    body = re.sub(r"#[^\n]*", "", src[re.search(rf"^{name} = ", src, re.M).end():])
    depth = 0
    for k, ch in enumerate(body):
        depth += (ch == "[") - (ch == "]")
        if depth == 0:
            return ast.literal_eval(body[:k + 1])


SB, NB = grab("SB"), grab("NB")
RECTS = [s[1:5] for n in ("SHEDS", "STACKS", "ANNEXES", "CANOPIES") for s in grab(n)]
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


def in_model(u, v):
    return pip(u, v, SB) or pip(u, v, NB) or any(u0 <= u <= u1 and v0 <= v <= v1 for u0, u1, v0, v1 in RECTS)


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
        if in_model(*to_g(x, y)):
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
P = np.array(r["points"]).reshape(-1, 3)
neigh = [n["outer"] for n in r["neighbors"]]
cls, rows = {}, []
for i, j in only:
    x, y = dsm["x0"] + i * cs, dsm["y0"] + j * cs
    u, v = to_g(x, y)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    zg = dem["z"][j * nx + i]
    zz = P[m, 2] - zg
    hmax = float(zz.max()) if m.any() else float("nan")
    spread = float(np.std(P[m, 2])) if m.sum() > 1 else 0.0
    if any(pip(x, y, nb) for nb in neigh):
        k = "neighbour"
    elif not m.any():
        k = "dsm-only (no class-1 points)"
    elif hmax > 4.0 and spread > 0.35:
        k = "tree crown (> 4 m, rough)"
    elif hmax > 4.0:
        k = "FLAT HIGH (> 4 m, spread <= 0.35): check"
    elif spread > 0.35:
        k = "low vegetation (rough, < 4 m)"
    else:
        k = "flat low surface (< 4 m)"
    cls[k] = cls.get(k, 0) + 1
    rows.append((k, round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(hmax, 2), round(spread, 2), int(m.sum())))
print("model cells", len(cov_m), "lidar cells", len(cov_l), "lidar-only beyond 1 m", len(only),
      "tolerant IoU (lidar-only part)", round(1 - len(only) / max(len(cov_m | cov_l), 1), 4))
for k, n in sorted(cls.items(), key=lambda t: -t[1]):
    print(f"{n:3d}  {k}")


def side(u, v):
    return ("W (u<284: big Quad tree)" if u < 284 else "N (v>205)" if v > 205 else "S (v<162)" if v < 162
            else "E (u>301: Morewood Pl side)" if u > 301 else "W courtyard")


by = {}
for row in rows:
    key = (row[0].split(" (")[0], side(row[3], row[4]))
    by[key] = by.get(key, 0) + 1
print("by class and side:")
for (k, sd), n in sorted(by.items()):
    print(f"{n:3d}  {k:28s} {sd}")
if "-v" in sys.argv:
    for row in sorted(rows):
        print(row)
