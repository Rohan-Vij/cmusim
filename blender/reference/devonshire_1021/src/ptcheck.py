# Point-level check (Blender, read-only): every raw return over the model's plan vs the model top at its xy.
# Lists returns that sit > 0.3 m BELOW the model top (model too high / too wide there) with grid u,v and the object hit.
#   blender -b blender/devonshire_1021.blend --python blender/reference/devonshire_1021/src/ptcheck.py
import math
import sys
from collections import Counter
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devonshire_1021/src/_pts.npy")
coll = bpy.data.collections["DEVONSHIRE_1021"]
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
down = Vector((0, 0, -1))
TH = math.radians(0.9)
low, high = Counter(), Counter()
rows = []
for x, y, z in P:
    hit = bvh.ray_cast(Vector((x, y, 100.0)), down)
    if hit[0] is None:
        continue
    d = hit[0].z - z
    X, Y = x - 160, y - 165
    u, v = X * math.cos(TH) + Y * math.sin(TH) + 160, -X * math.sin(TH) + Y * math.cos(TH) + 165
    if d > 0.3:
        low[owner[hit[2]]] += 1
        rows.append((round(u, 2), round(v, 2), round(z, 2), round(hit[0].z, 2), owner[hit[2]]))
    elif d < -1.5:
        high[owner[hit[2]]] += 1
print("BELOW_MODEL>0.3", dict(low))
print("ABOVE_MODEL>1.5 (trees/chimney tops)", dict(high))
for r in sorted(rows, key=lambda r: (r[4], r[1])):
    print("ROW", r)
