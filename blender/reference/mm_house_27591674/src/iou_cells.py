"""Approximate hero.py verify's lidar-only cells outside Blender and classify them.
Model mask = the wall rectangle + coping overhang (massing.py); lidar mask = DSM - DEM > 2.5 within 6 m of the OSM
outline; lidar-only = lidar cells more than one cell (8-nbhd) from the model mask.
Classes: NEIGHBOUR (within 1.5 m of another OSM building outline from ref.json neighbors: Margaret Morrison Apartments
E, Hamerschlag House W/SW), TREE (raw-point spread p90-p10 > 1 m, or DSM > 36 = crown above every roof here),
LOW (< 4 m above grade and smooth), OTHER.  python iou_cells.py [-v]   (run from anywhere)"""
import json, math, sys
from pathlib import Path
from collections import Counter
import numpy as np
H = Path(__file__).parent
ref = json.load(open(H.parent / "ref.json"))
P = np.load(H / "_pts.npy")
TH = 29.0; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
RECTS = [(315.55, 330.81, -621.04, -605.27)]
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
NB = [(n["name"] or n["id"], n["outer"]) for n in ref["neighbors"]]
cov_m, cov_l, zc = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, fp) and segd(x, y, fp) >= 6: continue
        u, v = x * c + y * s, -x * s + y * c
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS): cov_m.add((i, j))
        if zd - zg > 2.5: cov_l.add((i, j)); zc[(i, j)] = (zd, zg, u, v, x, y)
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("approx iou_tol %.4f  lidar-only %d  model-only %d" % (1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), len(only_l), len(only_m)))
cnt = Counter(); rows = []
for key in only_l:
    zd, zg, u, v, x, y = zc[key]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    n = int(k.sum())
    sp = float(np.percentile(P[k, 2], 90) - np.percentile(P[k, 2], 10)) if n > 3 else 0.0
    nb = next((nm for nm, ring in NB if pip(x, y, ring) or segd(x, y, ring) < 1.5), None)
    if nb and sp <= 1.0 and zd < 36: cl = "NEIGHBOUR:" + nb
    elif sp > 1.0 or zd > 36: cl = "TREE"
    elif zd - zg < 4.0: cl = "LOW"
    else: cl = "OTHER"
    cnt[cl] += 1; rows.append((cl, round(u, 1), round(v, 1), round(zd, 2), round(zg, 2), n, round(sp, 2)))
print(dict(cnt))
if "-v" in sys.argv:
    for r in sorted(rows): print(*r)
