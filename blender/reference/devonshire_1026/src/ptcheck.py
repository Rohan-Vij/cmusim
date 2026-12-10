# Point-level roof check (run in Blender): casts down at every raw lidar return inside the model's plan and compares
# the model top with the point. Returns > 1.5 m above the model top are trees (counted, not scored).
#   blender -b blender/devonshire_1026.blend --python blender/reference/devonshire_1026/src/ptcheck.py
import json
import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devonshire_1026/src/_pts.npy")
coll = bpy.data.collections["DEVONSHIRE_1026"]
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
m = (P[:, 0] > 110) & (P[:, 0] < 140) & (P[:, 1] > 148) & (P[:, 1] < 175)
res, trees, parts = [], 0, {}
for x, y, z in P[m]:
    hit = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), down)
    if hit[0] is None:
        continue
    r = hit[0].z - z
    if r < -1.5:
        trees += 1
        continue
    res.append(r)
a = np.abs(np.array(res))
out = {"points_scored": len(res), "points_tree_above": trees, "median_abs": round(float(np.median(a)), 3),
       "p90_abs": round(float(np.percentile(a, 90)), 3), "p95_abs": round(float(np.percentile(a, 95)), 3),
       "bias_median": round(float(np.median(res)), 3), "frac_within_0.3": round(float((a < 0.3).mean()), 3)}
print("PTCHECK", json.dumps(out))
