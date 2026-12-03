"""Approximate hero.py verify's lidar-only cells outside Blender and classify them.
Model mask = eave rectangle + porch rectangles (massing.py); lidar mask = DSM - DEM > 2.5 within 6 m of the OSM outline;
lidar-only = lidar cells more than one cell (8-nbhd) from the model mask.
Classes: S_ROW (the next Roselawn row S of ours, roof 30.6-32.5, v < -593.2), W_BLDG (the flat roof W of ours,
u < 362.5, z > 28.5: Disability Resources' E edge, 5 m W), TREE (raw-point spread p90-p10 > 1 m), LOW (< 4 m above grade and
smooth), OTHER.  python iou_cells.py [-v]"""
import json, math, sys
from pathlib import Path
import numpy as np
H = Path(__file__).parent
ref = json.load(open(H.parent / "ref.json"))
P = np.load(H / "_pts.npy")
TH = 28.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
RECTS = [(365.0, 376.3, -592.9, -566.55), (375.85, 379.0, -590.85, -580.2), (375.85, 379.0, -578.5, -568.25)]
dsm, dem = ref["dsm"], ref["dem"]; nx, ny, cell = dsm["nx"], dsm["ny"], dsm["cell"]
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def segd(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
        best = min(best, math.hypot(ax + t * dx - x, ay + t * dy - y))
    return best
fp = ref["footprint"][0]
cov_m, cov_l, zc = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, fp) and segd(x, y, fp) >= 6: continue
        u, v = x * c + y * s, -x * s + y * c
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS): cov_m.add((i, j))
        if zd - zg > 2.5: cov_l.add((i, j)); zc[(i, j)] = (zd, zg, u, v)
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("approx iou_tol %.4f  lidar-only %d  model-only %d" % (1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), len(only_l), len(only_m)))
from collections import Counter
cnt = Counter(); rows = []
for i, j in only_l:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    zd, zg, u, v = zc[(i, j)]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    n = int(k.sum())
    sp = float(np.percentile(P[k, 2], 90) - np.percentile(P[k, 2], 10)) if n > 3 else 0.0
    if v < -593.2 and 362 < u < 383 and sp <= 1.0: cl = "S_ROW"
    elif u < 362.5 and zd > 28.5: cl = "W_BLDG"     # Disability Resources' E wall / roof edge (roof 31.4-31.6)
    elif sp > 1.0: cl = "TREE"
    elif zd - zg < 4.0 or (v > -566.4 and zd < 24.5): cl = "LOW"   # N end: shrubs on the terrace the DEM misses
    else: cl = "OTHER"
    cnt[cl] += 1; rows.append((cl, round(u, 1), round(v, 1), round(zd, 2), round(zg, 2), n, round(sp, 2)))
print(dict(cnt))
if "-v" in sys.argv:
    for r in sorted(rows): print(*r)
