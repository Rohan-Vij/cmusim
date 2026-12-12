# Classify the verify "lidar-only beyond 1 m" cells: replicate the mask (DSM-DEM > 2.5 within 6 m of the outer OSM
# ring, minus the dilated model eave footprint) and describe the raw points in each cell.
import json, math, sys
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/pps_admin_building/ref.json"))
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
outer = Polygon(ref["footprint"][0]); hole = Polygon(ref["footprintHoles"][0][0])
model = Polygon(json.loads(sys.argv[1]))  # outer eave corners, world
d, e = ref["dsm"], ref["dem"]
nx, ny = d["nx"], d["ny"]
Z = np.array(d["z"]).reshape(ny, nx); E = np.array(e["z"]).reshape(ny, nx)
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        pt = Point(x, y)
        inside = outer.contains(pt) and not hole.contains(pt)
        if not inside and outer.exterior.distance(pt) >= 6: continue
        if model.contains(pt) and not hole.buffer(-0.0).contains(pt): cov_m.add((i, j))
        if Z[j, i] - E[j, i] > 2.5: cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
print("lidar-only", len(only))
x, y, z = P.T
gi = np.floor(x - d["x0"] + 0.5).astype(int); gj = np.floor(y - d["y0"] + 0.5).astype(int)
key = gj * nx + gi
order = np.argsort(key); ks = key[order]
cls = {"tree": 0, "low": 0, "flatish": 0, "empty": 0}
side = {}
flat = []
for i, j in only:
    k = j * nx + i
    a, b = np.searchsorted(ks, k), np.searchsorted(ks, k, side="right")
    zz = z[order[a:b]] - E[j, i]
    xw, yw = d["x0"] + i, d["y0"] + j
    if len(zz) == 0: c = "empty"
    elif zz.max() < 4: c = "low"
    elif zz.max() - zz.min() > 2.5 or np.std(zz) > 0.8: c = "tree"
    else: c = "flatish"; flat.append((xw, yw, len(zz), round(float(zz.min()), 1), round(float(zz.max()), 1)))
    cls[c] += 1
print(cls)
print("flatish cells (x, y, n, hmin, hmax above DEM):", flat[:60])
# building-height check: cells whose returns reach eave height (> 14 m above DEM, the eave is ~16.8 m)
hi = []
for i, j in only:
    k = j * nx + i
    a, b = np.searchsorted(ks, k), np.searchsorted(ks, k, side="right")
    zz = z[order[a:b]] - E[j, i]
    if len(zz) and zz.max() > 14:
        dist = model.exterior.distance(Point(d["x0"] + i, d["y0"] + j))
        hi.append((d["x0"] + i, d["y0"] + j, len(zz), round(float(zz.min()), 1), round(float(zz.max()), 1), round(dist, 1)))
print("cells reaching > 14 m:", len(hi))
for h in hi: print("  ", h)
