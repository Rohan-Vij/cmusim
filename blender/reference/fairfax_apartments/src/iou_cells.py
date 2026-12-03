# Map of verify's lidar-only cells (approximating verify_against_lidar.py with 2D polygons of the massing).
# '#' model, 'L' lidar-only beyond 1 m, 'l' lidar within 1 m of model, '.' near-footprint cell without structure
import json, math
import numpy as np
from shapely.geometry import Polygon, Point
from shapely import contains_xy
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fairfax_apartments/"
ref = json.load(open(R + "ref.json"))
TH = 5.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda u, v: (u * c - v * s, u * s + v * c)
U = [(-226.14, 185.12), (-211.12, 185.12), (-211.12, 219.09), (-195.02, 219.09), (-195.02, 185.04), (-180.0, 185.04),
     (-180.0, 221.01), (-172.52, 221.01), (-172.52, 234.02), (-233.56, 234.02), (-233.56, 221.15), (-226.14, 221.15)]
A = [(-170.78, 191.9), (-159.14, 191.9), (-159.14, 229.46), (-170.78, 229.46)]
def Rr(u0, u1, v0, v1):
    return Polygon([G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)])
model = [Polygon([G(*p) for p in U]), Polygon([G(*p) for p in A]), Rr(-176.6, -174.4, 201.2, 208.0),
         Rr(-176.8, -173.6, 208.0, 215.3), Rr(-172.52, -169.7, 229.4, 234.6)]
fp = Polygon(ref["footprint"][0])
dsm, dem = ref["dsm"], ref["dem"]; nx, ny = dsm["nx"], dsm["ny"]
Z = np.array(dsm["z"]).reshape(ny, nx); E = np.array(dem["z"]).reshape(ny, nx)
xs = dsm["x0"] + np.arange(nx); ys = dsm["y0"] + np.arange(ny)
X, Y = np.meshgrid(xs, ys)
near = contains_xy(fp.buffer(6.0), X, Y)  # approx (verify uses distance to outline < 6 or inside)
mm = np.zeros_like(near)
for p in model:
    mm |= contains_xy(p, X, Y)
lid = (Z - E > 2.5) & near
mm &= near
from scipy.ndimage import binary_dilation
only_l = lid & ~binary_dilation(mm, np.ones((3, 3), bool))
print("lidar-only", only_l.sum(), "model", mm.sum(), "lidar", lid.sum(), "iou_tol", 1 - only_l.sum() / (mm | lid).sum())
nbs = [(n["name"] or n["id"], Polygon(n["outer"])) for n in ref["neighbors"]]
cls = {}
for j, i in zip(*np.nonzero(only_l)):
    pt = Point(X[j, i], Y[j, i]); k = "tree/other"
    for nm, pg in nbs:
        if pg.buffer(1.0).contains(pt):
            k = nm; break
    cls.setdefault(k, []).append((X[j, i], Y[j, i], round(Z[j, i] - E[j, i], 1)))
for k, v in cls.items():
    print(k, len(v), v[:8])
for j in range(ny - 1, -1, -1):
    row = ""
    for i in range(nx):
        row += "#" if mm[j, i] else ("L" if only_l[j, i] else ("l" if lid[j, i] else ("." if near[j, i] else " ")))
    if row.strip():
        print(f"{ys[j]:6.0f} {row}")
print("x0", xs[0])

# roughness classification of lidar-only cells: raw points per 1 m cell, z spread (p90 - p10) and returns count
P = np.load(R + "src/_pts.npy")
from collections import Counter
keyed = {}
ii = np.round(P[:, 0] - dsm["x0"]).astype(int); jj = np.round(P[:, 1] - dsm["y0"]).astype(int)
sel = only_l[np.clip(jj, 0, ny - 1), np.clip(ii, 0, nx - 1)] & (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
for a, b, z in zip(ii[sel], jj[sel], P[sel, 2]):
    keyed.setdefault((a, b), []).append(z)
kinds = Counter(); flat = []
for (a, b), zs in keyed.items():
    zs = np.array(zs); sp = np.percentile(zs, 90) - np.percentile(zs, 10)
    k = "rough(tree)" if sp > 1.0 else "flat"
    kinds[k] += 1
    if k == "flat":
        u = X[b, a] * c + Y[b, a] * s; v = -X[b, a] * s + Y[b, a] * c
        flat.append((round(u, 1), round(v, 1), round(float(np.median(zs)), 2), len(zs)))
print(kinds, "cells without points:", only_l.sum() - len(keyed))
print("flat cells (u, v, z50, n):", sorted(flat))
