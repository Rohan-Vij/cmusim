"""Approximate hero.py verify's lidar-only cells outside Blender and classify them.
Model mask = union of the massing unit rectangles (massing.py UNITS); lidar mask = DSM - DEM > 2.5 within 6 m of the
OSM outline; lidar-only = lidar cells more than one cell (8-nbhd) from the model mask.
Classes: NEIGHBOUR (within 1.5 m of another OSM building), TREE (raw-point spread p90-p10 > 1 m or crown > 3 m above
the nearest unit roof), LOW (< 5 m above grade, smooth: shrubs, walls, landings), OTHER.  iou_cells.py [-v]"""
import json, math, sys, re
from pathlib import Path
import numpy as np
H = Path(__file__).parent
ref = json.load(open(H.parent / "ref.json"))
P = np.load(H / "_pts.npy")
src = open(H / "massing.py").read()
UNITS = eval(re.search(r"UNITS = (\[.*?\n\])", src, re.S).group(1))
c, s = math.cos(math.radians(28.5)), math.sin(math.radians(28.5))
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
nbs = [n["outer"] for n in ref["neighbors"]]
cov_m, cov_l, zcell = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, fp) and segd(x, y, fp) >= 6: continue
        u, v = x * c + y * s, -x * s + y * c
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        for _, u0, u1, v0, v1, zr in UNITS:
            if u0 <= u <= u1 and v0 <= v <= v1: cov_m.add((i, j)); break
        if zd - zg > 2.5: cov_l.add((i, j)); zcell[(i, j)] = (zd, zg)
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("approx iou_tol %.4f  lidar-only %d  model-only %d" % (1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), len(only_l), len(only_m)))
cls = {}
for i, j in only_l:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    zd, zg = zcell[(i, j)]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    spread = np.percentile(P[k, 2], 90) - np.percentile(P[k, 2], 10) if k.sum() > 3 else 0
    if any(pip(x, y, r) or segd(x, y, r) < 1.5 for r in nbs): c_ = "NEIGHBOUR"
    elif spread > 1.0 or zd > 33.5: c_ = "TREE"
    elif zd - zg < 5: c_ = "LOW"
    else: c_ = "OTHER"
    cls.setdefault(c_, []).append((round(x), round(y), round(zd, 1), round(zd - zg, 1), round(spread, 1)))
for k_, v_ in cls.items():
    print(k_, len(v_))
    if "-v" in sys.argv or k_ == "OTHER": print("   ", v_)
