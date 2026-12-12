# Classify the verify's lidar-only cells (6 m buffer round the OSM ring) from the raw returns. Never saves. Run:
#   "<blender.exe>" -b blender/schenley_plaza_pavilion.blend --python blender/reference/schenley_plaza_pavilion/src/iou_cells.py
# A cell the model does not cover lies outside the tent eave, where the real membrane is at most ~3.8 m (it falls to the
# eave everywhere). So a lidar-only cell is:
#   neighbour  inside / within 1 m of another building ring in ref.json (K-Station BBQ kiosk W)
#   tree       its returns reach > 4.6 m, or spread > 1.0 m vertically (multi-return crown)
#   low        everything else (2.5-4.6 m smooth returns: lamp heads, umbrellas, shrubs, eave smear)
# Then recompute the tolerant IoU with tree + neighbour cells removed from the lidar mask.
import json
import math

import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "schenley_plaza_pavilion", "SCHENLEY_PLAZA_PAVILION"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)

verts, polys = [], []
for o in bpy.data.collections[TOP].all_objects:
    if o.type != "MESH" or o.hide_render:
        continue
    mw = o.matrix_world
    base = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]
    polys += [[base + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def dist_ring(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        a, b = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        p = np.array((x, y))
        t = max(0.0, min(1.0, float((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9))))
        best = min(best, float(np.linalg.norm(a + (b - a) * t - p)))
    return best


fp = ref["footprint"][0]
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
cov_m, cov_l, cls = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not pip(x, y, fp) and dist_ring(x, y, fp) >= 6.0:
            continue
        zg = dem["z"][j * nx + i]
        h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
        if h[0] is not None and h[0].z - zg > 2.0:
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - zg > 2.5:
            cov_l.add((i, j))


def dil(s):
    return {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}


only_l = sorted(cov_l - dil(cov_m))
only_m = sorted(cov_m - dil(cov_l))
counts = {"neighbour": [], "tree": [], "low": []}
for i, j in only_l:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    if any(pip(x, y, n["outer"]) or dist_ring(x, y, n["outer"]) < 1.0 for n in ref["neighbors"]):
        counts["neighbour"].append((x, y))
        continue
    q = P[(np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5), 2]
    if len(q) and (q.max() > 4.6 or q.max() - q.min() > 1.0) or (not len(q) and dsm["z"][j * nx + i] > 4.6):
        counts["tree"].append((x, y))
    else:
        counts["low"].append((x, y, round(float(q.max()), 2) if len(q) else None))
masked = {(i, j) for i, j in cov_l
          if (dsm["x0"] + i * c, dsm["y0"] + j * c) in set(counts["tree"]) | set(counts["neighbour"])}
cl2 = cov_l - masked
ol2, om2 = cl2 - dil(cov_m), cov_m - dil(cl2)
iou2 = 1 - (len(ol2) + len(om2)) / max(len(cov_m | cl2), 1)
out = {"lidar_only": len(only_l), "model_only": len(only_m),
       "neighbour": len(counts["neighbour"]), "tree": len(counts["tree"]), "low": len(counts["low"]),
       "low_cells": counts["low"], "tree_neighbour_masked_tolerant_iou": round(iou2, 4)}
print("IOUCELLS", json.dumps(out))
json.dump(out, open(ROOT + f"/blender/reference/{SLUG}/hero/iou_cells.json", "w"), indent=1)
