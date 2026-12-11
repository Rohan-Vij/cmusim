# Point-level roof check (run in Blender): casts down at every raw lidar return inside the model's plan and compares
# the model top with the point. Returns > 1.5 m above the model top are trees (counted, not scored); returns > 1.0 m
# below are under an eave (counted as points_below_eave). Prints the score per model object.
#   blender -b blender/devonshire_1004.blend --python blender/reference/devonshire_1004/src/ptcheck.py
import json
import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devonshire_1004/src/_pts.npy")
coll = bpy.data.collections["DEVONSHIRE_1004"]
verts, polys, owner = [], [], []
def walk(c):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render:
            mw = o.matrix_world
            base = len(verts)
            verts.extend(mw @ v.co for v in o.data.vertices)
            for p in o.data.polygons:
                polys.append([base + i for i in p.vertices]); owner.append(o.name)
    for ch in c.children:
        walk(ch)
walk(coll)
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))
m = (P[:, 0] > 112) & (P[:, 0] < 134) & (P[:, 1] > 220) & (P[:, 1] < 244)
res, trees, below, parts, belows = [], 0, 0, {}, {}
for x, y, z in P[m]:
    hit = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), down)
    if hit[0] is None:
        continue
    r = z - hit[0].z
    if r > 1.5:
        trees += 1; continue
    if r < -1.0:
        below += 1
        key = (owner[hit[2]], round(x), round(y)); belows[key] = belows.get(key, 0) + 1
        continue
    res.append(r); parts.setdefault(owner[hit[2]], []).append(r)
res = np.array(res)
print("PTCHECK n", len(res), "median_abs %.3f" % np.median(np.abs(res)), "bias %.3f" % np.median(res),
      "p95_abs %.3f" % np.percentile(np.abs(res), 95), "trees", trees, "points_below_eave", below)
for k, v in sorted(parts.items()):
    v = np.array(v)
    print("  %-22s n %4d median %.3f  median_abs %.3f  p95_abs %.3f" % (k, len(v), np.median(v), np.median(np.abs(v)), np.percentile(np.abs(v), 95)))
print("BELOW (object, x, y): count  [model top z vs returns]")
for k, n in sorted(belows.items(), key=lambda t: -t[1])[:15]:
    print("  ", k, n)
