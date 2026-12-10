"""Approximate hero.py verify's lidar-only cells outside Blender and classify them against the raw points.
Model mask = the massing's plan rectangles (massing.py); lidar mask = DSM - DEM > 2.5 within 6 m of the OSM outline;
lidar-only = lidar cells more than one cell (8-nbhd) from the model mask.
Classes: TREE (raw-point spread p90-p10 > 1 m: multi-return crowns), CROWN (no raw return within 1.5 m below the DSM
top but DSM > roof: a crown top), LOW (< 4 m above grade and smooth: shrubs, hedge, the drive's basketball hoop),
NBR (inside another OSM building), OTHER.  python iou_cells.py [-v]"""
import json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
H = Path(__file__).parent
ref = json.load(open(H.parent / "ref.json"))
P = np.load(H / "_pts.npy")
TH = 28.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
RECTS = [(396.35, 406.85, -615.30, -604.50), (405.55, 409.60, -615.10, -604.35), (409.20, 417.05, -611.00, -604.05),
         (396.10, 397.10, -614.30, -611.50)]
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
nbrs = [n["outer"] for n in ref["neighbors"]]
cov_m, cov_l, zc = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, fp) and segd(x, y, fp) >= 6: continue
        u, v = x * c + y * s, -x * s + y * c
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS): cov_m.add((i, j))
        if zd - zg > 2.5: cov_l.add((i, j)); zc[(i, j)] = (zd, zg, u, v, pip(x, y, fp))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("approx iou_tol %.4f  lidar-only %d  model-only %d" % (1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), len(only_l), len(only_m)))
cnt = Counter(); rows = []
for i, j in only_l:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    zd, zg, u, v, ins = zc[(i, j)]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    n = int(k.sum())
    sp = float(np.percentile(P[k, 2], 90) - np.percentile(P[k, 2], 10)) if n > 3 else 0.0
    if any(pip(x, y, r) for r in nbrs): cl = "NBR"
    elif sp > 1.0: cl = "TREE"
    elif zd - zg < 4.0: cl = "LOW"
    elif zd > 34.3: cl = "CROWN"                   # above the chimney cap: nothing of the house reaches there
    else: cl = "OTHER"
    cnt[cl] += 1; rows.append((cl, round(u, 1), round(v, 1), round(zd, 2), round(zg, 2), n, round(sp, 2), "inOSM" if ins else ""))
print(dict(cnt), "inside OSM:", sum(1 for r in rows if r[-1]))
if "-v" in sys.argv:
    for r in sorted(rows): print(*r)
