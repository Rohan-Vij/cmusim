# Audit of the massing against the raw lidar (run in Blender after massing.py; read-only, never saves):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4914.blend \
#       --python blender/reference/fifth_4914/src/audit.py
# 1. classifies every lidar-only cell of verify_against_lidar.py by its raw returns (tree crown / shrub / neighbour);
# 2. raw-point roof check: every return over the model's plan, compared with the model's top surface at its xy
#    (no 1 m max-surface smear, so 45 deg slopes compare fairly).
import json
import math
import sys
from collections import Counter

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_4914", "FIFTH_4914"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import common  # noqa: E402

g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
res, ref = g["result"], g["ref"]
only_lidar = g["only_lidar"]
dsm, dem = ref["dsm"], ref["dem"]
nx = dsm["nx"]
P = np.array(ref["points"]).reshape(-1, 3)
verts, polys = common.world_mesh_data(common.model_objects(common.model_collection(TOP), {"MESH"}))
bvh = BVHTree.FromPolygons(verts, polys)
down = Vector((0, 0, -1))
TH = math.radians(0.93)


def G(x, y):
    return x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)


# neighbours' outlines (OSM)
nbrs = [(n["id"], n["outer"]) for n in ref["neighbors"]]


def in_ring(x, y, ring):
    return g["point_in_ring"](x, y, ring)


cls = Counter()
rows = []
for i, j in only_lidar:
    x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
    zg = dem["z"][j * nx + i]
    zd = dsm["z"][j * nx + i]
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    pz = P[m, 2]
    nb = next((nid for nid, ring in nbrs if in_ring(x, y, ring)), None)
    u, v = G(x, y)
    if nb:
        c = "neighbour " + nb
    elif len(pz) >= 3 and pz.max() - pz.min() > 1.5:
        c = "tree crown (multi-return, z range > 1.5 m)"
    elif zd - zg > 6.0:
        c = "crown top (> 6 m above ground, off the house)"
    else:
        c = "shrub / low canopy (2.5-6 m above ground)"
    cls[c] += 1
    rows.append((round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(zd - zg, 1), len(pz),
                 round(float(pz.max() - pz.min()), 1) if len(pz) else None, c))

# raw-point roof check: returns over the model, within 1.5 m of the model top, not in tree cells
r = []
for x, y, z in P:
    hit = bvh.ray_cast(Vector((x, y, 500.0)), down)
    if hit[0] is None:
        continue
    zm = hit[0].z
    if zm < 9.5 or abs(z - zm) > 1.5:
        continue
    r.append(zm - z)
r = np.array(r)
out = {
    "verify": {k: res[k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs", "roof_residual_p95_abs",
                                   "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m", "cells_compared")},
    "lidar_only_classes": dict(cls),
    "raw_point_roof_check": {"returns": int(len(r)), "median_abs": round(float(np.median(np.abs(r))), 3),
                             "p95_abs": round(float(np.percentile(np.abs(r), 95)), 3),
                             "bias_median_model_minus_lidar": round(float(np.median(r)), 3),
                             "model_above_points_by_0.3+": int((r > 0.3).sum())},
}
print("AUDIT", json.dumps(out, indent=1))
for row in sorted(rows, key=lambda t: t[-1]):
    print("CELL", row)
json.dump({**out, "cells": rows}, open(ROOT + f"/blender/reference/{SLUG}/src/_audit.json", "w"), indent=1)
# per-object raw-point residuals (which volume carries the misfit)
names = []
for o in common.model_objects(common.model_collection(TOP), {"MESH"}):
    names.append(o.name)
per = {}
for o in common.model_objects(common.model_collection(TOP), {"MESH"}):
    vv, pp = common.world_mesh_data([o])
    b = BVHTree.FromPolygons(vv, pp)
    rr = []
    for x, y, z in P:
        hit = bvh.ray_cast(Vector((x, y, 500.0)), down)
        h2 = b.ray_cast(Vector((x, y, 500.0)), down)
        if hit[0] is None or h2[0] is None or abs(h2[0].z - hit[0].z) > 1e-3:
            continue
        if abs(z - hit[0].z) > 1.5:
            continue
        rr.append(hit[0].z - z)
    if rr:
        rr = np.array(rr)
        per[o.name] = (len(rr), round(float(np.median(rr)), 3), round(float(np.percentile(np.abs(rr), 95)), 3))
for k, val in sorted(per.items()):
    print("OBJ", k, val)
