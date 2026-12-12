"""Read-only: the slots between the four transept turrets and the transept walls. Never saves."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def G(x, y): return (round(x * C + y * S, 2), round(-x * S + y * C, 2))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
ov, ot, own = [], [], []
for c in walk(bpy.data.collections["ST_PAUL_CATHEDRAL"]):
    for o in c.objects:
        if o.type != "MESH": continue
        M = o.matrix_world; me = o.data; me.calc_loop_triangles(); b = len(ov)
        ov += [M @ v.co for v in me.vertices]
        for t in me.loop_triangles: ot.append(tuple(b + i for i in t.vertices)); own.append(o.name)
bvh = BVHTree.FromPolygons(ov, ot)
def ray(u0, v0, u1, v1, z):
    x0, y0 = W(u0, v0); x1, y1 = W(u1, v1); d = Vector((x1 - x0, y1 - y0, 0)).normalized()
    h = bvh.ray_cast(Vector((x0, y0, z)), d, 200)
    return None if h[0] is None else (G(h[0].x, h[0].y), own[h[2]])
for name, (u0, u1, vs) in {"SE": (-300, -345, (300.15, 300.35, 300.5)), "NE": (-300, -345, (315.9, 316.3, 316.7)),
                           "SW": (-380, -335, (300.1, 300.35, 300.5)), "NW": (-380, -335, (315.9, 316.3, 316.6))}.items():
    for v in vs:
        for z in (12.0, 20.0, 30.0, 38.0):
            print("SLOT", name, v, z, ray(u0, v, u1, v, z))
