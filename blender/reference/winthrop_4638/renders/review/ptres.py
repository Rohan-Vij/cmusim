"""Review: raw lidar point vs model top (read-only, never saves). Vertical ray down at each return inside the model's
plan; prints the residual (point h - model top h) binned on a 0.5 m G grid where |median| > 0.2 m.
    blender -b blender/winthrop_4638.blend --python blender/reference/winthrop_4638/renders/review/ptres.py
"""
import bpy, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.85); C, S = math.cos(TH), math.sin(TH); OX, OY = -147.47, 86.06
ref = json.load(open(ROOT + "/blender/reference/winthrop_4638/ref.json"))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
verts, tris = [], []
deps = bpy.context.evaluated_depsgraph_get()
for c in walk(bpy.data.collections["WINTHROP_4638"]):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render: continue
        ev = o.evaluated_get(deps); me = ev.to_mesh(); M = o.matrix_world
        b = len(verts); verts += [M @ v.co for v in me.vertices]
        me.calc_loop_triangles(); tris += [tuple(b + i for i in t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris)
P = np.array(ref["points"]).reshape(-1, 3)
bins = collections.defaultdict(list); allr = []
for x, y, z in P:
    hit = bvh.ray_cast(Vector((x, y, 50.0)), Vector((0, 0, -1)))
    if hit[0] is None: continue
    zm = hit[0].z
    if zm < 2.0 or z < zm - 3.0: continue   # roofs only; skip wall-face / ground returns under eaves
    xx, yy = x - OX, y - OY; u = xx * C + yy * S; v = -xx * S + yy * C
    r = z - zm; allr.append(r)
    bins[(math.floor(u * 2) / 2, math.floor(v * 2) / 2)].append(r)
a = np.abs(np.array(allr))
print("PTRES n", len(a), "median_abs %.3f p90 %.3f p95 %.3f" % (np.median(a), np.percentile(a, 90), np.percentile(a, 95)))
for k in sorted(bins):
    rr = bins[k]
    if len(rr) >= 2 and abs(np.median(rr)) > 0.2:
        print("BIN u %.1f v %.1f n %d med %+.2f min %+.2f max %+.2f" % (k[0], k[1], len(rr), np.median(rr), min(rr), max(rr)))
