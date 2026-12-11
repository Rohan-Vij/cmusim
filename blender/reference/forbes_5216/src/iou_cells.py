# Diagnostics for the 5216 Forbes lidar check (run in Blender after massing.py; does not save):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5216.blend \
#       --python blender/reference/forbes_5216/src/iou_cells.py
# 1. Classifies every lidar-only verify cell (beyond 1 m of the model mask, within 6 m of the OSM outline) as
#    neighbour (inside another OSM outline, grown 1 m), tree (point spread > 0.6 m or returns above 9 m, the chimney top
#    being 7.5), shrub (DSM - DEM < 4 m with no neighbour) or other, and prints the masked tolerant IoU.
# 2. Recomputes the roof residual like the DSM is made: the model's MAX surface over each 1 m DSM cell (5 x 5 rays,
#    the contractor DSM = max of the returns in the centred cell, checked in NOTES.md) instead of one ray at the cell
#    centre. On 27-36 deg roofs one centre ray sits 0.15-0.3 m below the cell max, which is the verify bias.
import json
import math

import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_5216", "FORBES_5216"
OX, OY, TH, H0 = 670.333, -313.623, 30.82, 19.76
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)


def toG(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


verts, polys = [], []
for o in bpy.data.collections[TOP].all_objects:
    if o.type != "MESH" or o.hide_render:
        continue
    b = len(verts)
    verts += [o.matrix_world @ v.co for v in o.data.vertices]
    polys += [[b + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))


def model_z(x, y):
    hit = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
    return hit[0].z if hit[0] is not None else None


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def seg_d(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / max(dx * dx + dy * dy, 1e-9)))
        best = min(best, math.hypot(x1 + t * dx - x, y1 + t * dy - y))
    return best


fp = ref["footprint"][0]
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
cov_m, cov_l, info = set(), set(), {}
res_c, res_max = [], []
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        inside = pip(x, y, fp)
        if not inside and seg_d(x, y, fp) >= 6.0:
            continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        zm = model_z(x, y)
        if zm is not None and zm - zg > 2.0:
            cov_m.add((i, j))
        if zd - zg > 2.5:
            cov_l.add((i, j))
        info[(i, j)] = (x, y, zd, zg, zm, inside)
        nb = [dsm["z"][jj * nx + ii] for jj in range(max(j - 1, 0), min(j + 2, ny)) for ii in range(max(i - 1, 0), min(i + 2, nx))]
        if (i, j) in cov_m and (i, j) in cov_l and inside and max(nb) - min(nb) < 1.0 and seg_d(x, y, fp) >= 1.5:
            zs = [model_z(x + a, y + b) for a in np.linspace(-0.45, 0.45, 5) for b in np.linspace(-0.45, 0.45, 5)]
            zs = [z for z in zs if z is not None]
            res_c.append(zm - zd)
            res_max.append(max(zs) - zd)
            u, v = toG(x, y)
            print("resid cell G u %5.1f v %5.1f  centre %+.2f  cell-max %+.2f" % (u, v, zm - zd, max(zs) - zd))


def dil(cells):
    return {(i + a, j + b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}


only_l = sorted(cov_l - dil(cov_m))
only_m = sorted(cov_m - dil(cov_l))
nbrs = [(n["id"], n["outer"]) for n in ref["neighbors"]]
cls = {}
for c in only_l:
    x, y, zd, zg, zm, inside = info[c]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    sd = float(z.std()) if len(z) > 1 else 0.0
    nb = next((nid for nid, ring in nbrs if pip(x, y, ring) or seg_d(x, y, ring) < 1.0), None)
    if nb and sd <= 0.6:
        lab = "neighbour " + nb
    elif sd > 0.6 or zd - H0 > 9.0:
        lab = "tree"
    elif zd - zg < 4.0:
        lab = "shrub/low"
    else:
        lab = "other"
    cls.setdefault(lab.split()[0], []).append(c)
    u, v = toG(x, y)
    print("LO G u %5.1f v %5.1f  dsm-dem %5.2f  h %5.2f  n %3d sd %.2f  %s" % (u, v, zd - zg, zd - H0, len(z), sd, lab))
print("lidar-only", len(only_l), {k: len(v) for k, v in cls.items()}, "model-only", len(only_m))
masked = set(c for k, v in cls.items() if k in ("neighbour", "tree", "shrub/low") for c in v)
cl2 = cov_l - masked
iou_m = 1 - (len(cl2 - dil(cov_m)) + len(cov_m - dil(cl2))) / max(len(cov_m | cl2), 1)
print("tolerant IoU with neighbour / tree / shrub cells masked: %.3f" % iou_m)
if res_c:
    a, b = np.abs(res_c), np.abs(res_max)
    print("roof residual: centre ray median |r| %.3f bias %+.3f | cell-max median |r| %.3f p95 %.3f bias %+.3f  (n %d)"
          % (np.median(a), np.median(res_c), np.median(b), np.percentile(b, 95), np.median(res_max), len(res_c)))
