"""Extract rooftop ventilators / small roof objects from lidar points that stand > 0.5 m above the
massing roofs (run in background Blender AFTER massing.py, then re-run massing.py, which reads vents.json):
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/vents.py
Clusters raw points on a 0.5 m grid; keeps clusters of plausible vent size (< 3.5 m across).
"""
import json
import math
from pathlib import Path

import bpy
import mathutils
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
ref = json.load(open(ROOT / "blender/reference/hamburg_hall/ref.json"))
coll = bpy.data.collections["HAMBURG_HALL_MASSING"]
deps = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
for o in coll.objects:
    if o.type != "MESH" or o.name.startswith("M_RoofVent"):
        continue
    me = o.evaluated_get(deps).to_mesh()
    b = len(verts)
    verts += [o.matrix_world @ v.co for v in me.vertices]
    polys += [[b + i for i in p.vertices] for p in me.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
P = ref["points"]
hi = {}
for i in range(0, len(P), 3):
    x, y, z = P[i], P[i + 1], P[i + 2]
    if z < 14.5:
        continue
    h = bvh.ray_cast(mathutils.Vector((x, y, 200)), mathutils.Vector((0, 0, -1)))
    if h[0] is None or h[0].z < 14.5:
        continue
    d = z - h[0].z
    if d > 0.5:
        k = (round(x * 2), round(y * 2))
        hi.setdefault(k, []).append((x, y, z, h[0].z))
# connected components on the 0.5 m grid
seen, vents = set(), []
for k in hi:
    if k in seen:
        continue
    stack, comp = [k], []
    seen.add(k)
    while stack:
        c = stack.pop()
        comp += hi[c]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (c[0] + dx, c[1] + dy)
                if n in hi and n not in seen:
                    seen.add(n)
                    stack.append(n)
    xs = [p[0] for p in comp]
    ys = [p[1] for p in comp]
    ext = max(max(xs) - min(xs), max(ys) - min(ys))
    if len(comp) < 4 or ext > 3.5:
        continue
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    top = sorted(p[2] for p in comp)[int(0.9 * (len(comp) - 1))]
    base = min(p[3] for p in comp)
    vents.append(dict(x=round(cx, 2), y=round(cy, 2), r=round(max(0.35, min(0.9, ext / 2)), 2),
                      z0=round(base - 0.3, 2), h=round(top - base + 0.3, 2), n=len(comp)))
out = ROOT / "blender/reference/hamburg_hall/src/vents.json"
json.dump(vents, open(out, "w"), indent=1)
print("VENTS", len(vents), [(v["x"], v["y"], v["h"]) for v in vents])
