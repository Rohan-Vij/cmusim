"""Read-only: top surfaces of F_Porches E of the porches (u > 379.1) sampled against the bilinear DEM.
    blender -b blender/roselawn_houses_28.blend --python blender/reference/roselawn_houses_28/renders/review/walk_probe.py
"""
import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_28/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
o = bpy.data.objects["F_Porches"]; M = o.matrix_world
bvh = BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
for vc in (-612.22, -611.5, -613.0, -600.45):
    for k in range(0, 40):
        u = 379.2 + k * 0.2
        x, y = W(u, vc)
        h = bvh.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))
        if h[0] is None: continue
        print("WALK v", vc, "u", round(u, 2), "top", round(h[0].z, 2), "dem", round(gz(x, y), 2), "rel", round(h[0].z - gz(x, y), 2))
