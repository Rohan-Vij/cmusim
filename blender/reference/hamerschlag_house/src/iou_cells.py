"""Lidar-only cells of the verify IoU (approximation outside Blender): DSM cells within 6 m of the OSM outline whose
dsm - dem > 2.5 and that are > 1.45 m from the model plan (the massing polygons in G, copied from src/massing.py
'built' output). Each cell is classed by the raw points in it: NEIGHBOUR (inside a neighbour's OSM outline),
TREE (raw-point spread p90 - p10 > 1.0 m, or in-cell std > 0.25, or top above the 38.62 roof), else FLAT.
python iou_cells.py [-v]"""
import json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
P = np.load(D / "src" / "_pts.npy")
TH = 29.4
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
POLYS = [  # (u, v) rings from src/massing.py
    [(264.15, -624.5), (280.0, -624.5), (280.0, -626.0), (290.9, -626.0), (290.9, -620.5), (306.45, -620.5), (306.45, -608.27), (264.15, -608.27)],
    [(279.86, -638.95), (290.78, -638.95), (290.86, -626.1), (285.3, -624.3), (279.96, -626.1)],
    [(267.2, -654.3), (279.77, -650.2), (280.05, -612.98), (278.62, -608.92), (265.22, -613.38), (265.07, -649.0)],
    [(290.71, -650.8), (299.6, -653.3), (299.9, -648.3), (303.6, -648.0), (305.46, -644.0), (305.78, -613.6), (292.53, -609.02), (290.94, -613.84)],
]
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def dist_ring(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9)))
        best = min(best, math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y))
    return best
def in_model(u, v, d):
    return any(pip(u, v, p) or dist_ring(u, v, p) <= d for p in POLYS)
ring = r["footprint"][0]
ds, de = r["dsm"], r["dem"]
nx = ds["nx"]
out = []
for j in range(ds["ny"]):
    for i in range(nx):
        x, y = ds["x0"] + i * ds["cell"], ds["y0"] + j * ds["cell"]
        if not (pip(x, y, ring) or dist_ring(x, y, ring) < 6.0): continue
        zd, zg = ds["z"][j * nx + i], de["z"][j * nx + i]
        if zd - zg <= 2.5: continue
        u, v = x * c + y * s, -x * s + y * c
        if in_model(u, v, 1.45): continue
        k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        z = P[k, 2]
        nb = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"])), None)
        p10, p90 = (np.percentile(z, 10), np.percentile(z, 90)) if z.size else (0, 0)
        if nb:
            cls = "NEIGHBOUR " + nb
        elif z.size >= 3 and (p90 - p10 > 1.0 or z.std() > 0.25 or z.max() > 39.0):
            cls = "TREE"
        elif z.size == 0:
            cls = "EMPTY (DSM only)"
        else:
            cls = "FLAT"
        out.append((u, v, zd, zg, z.size, p10, p90, cls))
print(len(out), "lidar-only cells")
print(Counter(o[-1] for o in out))
if "-v" in sys.argv:
    for u, v, zd, zg, n, p10, p90, cls in sorted(out, key=lambda t: (t[-1], round(t[1]), t[0])):
        if "-t" in sys.argv or cls != "TREE":
            print("u %6.1f v %7.1f  dsm %5.1f dem %5.1f hag %4.1f  n %3d p10 %5.1f p90 %5.1f %s" % (u, v, zd, zg, zd - zg, n, p10, p90, cls))
