# Point-level roof check (run in Blender): casts down at every raw lidar return inside the model's plan and compares
# the model top with the point. Returns > 1.5 m above the model top are trees (counted, not scored); returns > 1.0 m
# below the model top are under an eave (N wall face, the back-entry roof under the S wing's W eave, the SE shrub and
# the parked car under the S wing's E eave): counted as "points_below_eave", and the score is given with and without them.
#   blender -b blender/devonshire_1016.blend --python blender/reference/devonshire_1016/src/ptcheck.py
import json
import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devonshire_1016/src/_pts.npy")
coll = bpy.data.collections["DEVONSHIRE_1016"]
verts, polys = [], []
def walk(c):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render:
            mw = o.matrix_world
            base = len(verts)
            verts.extend(mw @ v.co for v in o.data.vertices)
            polys.extend([base + i for i in p.vertices] for p in o.data.polygons)
    for ch in c.children:
        walk(ch)
walk(coll)
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))
m = (P[:, 0] > 112) & (P[:, 0] < 138) & (P[:, 1] > 186) & (P[:, 1] < 208)
res, trees, parts, below = [], 0, {}, 0
for x, y, z in P[m]:
    hit = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), down)
    if hit[0] is None:
        continue
    r = hit[0].z - z
    if r < -1.5:
        trees += 1
        continue
    res.append(r)
allr = np.array(res)
below = int((allr > 1.0).sum())
a_all = np.abs(allr)
res = list(allr[allr <= 1.0])
a = np.abs(np.array(res))
out = {"points_scored": len(res), "points_tree_above": trees, "median_abs": round(float(np.median(a)), 3),
       "p90_abs": round(float(np.percentile(a, 90)), 3), "p95_abs": round(float(np.percentile(a, 95)), 3),
       "bias_median": round(float(np.median(res)), 3), "frac_within_0.3": round(float((a < 0.3).mean()), 3),
       "points_below_eave": below, "with_below_eave": {"median_abs": round(float(np.median(a_all)), 3),
       "p95_abs": round(float(np.percentile(a_all, 95)), 3)}}
print("PTCHECK", json.dumps(out))
