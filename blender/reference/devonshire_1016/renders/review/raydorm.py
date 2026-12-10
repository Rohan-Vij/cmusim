"""Read-only: horizontal rays from the S into the dormer's SE foot (never saves)."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 125.0, 197.0
def W(u, v): return ((u - OX) * C - (v - OY) * S + OX, (u - OX) * S + (v - OY) * C + OY)
def G(x, y): return ((x - OX) * C + (y - OY) * S + OX, -(x - OX) * S + (y - OY) * C + OY)
verts, tris, names = [], [], []
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for c in walk(bpy.data.collections["DEVONSHIRE_1016"]):
    for o in c.objects:
        if o.type != "MESH": continue
        me = o.data; M = o.matrix_world; b = len(verts); verts += [M @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            tris.append(tuple(b + i for i in t.vertices)); names.append((o.name, me.materials[t.material_index].name, (M.to_3x3() @ t.normal).normalized()))
bvh = BVHTree.FromPolygons(verts, tris)
d = Vector((*W(OX, OY + 1), 0)) - Vector((*W(OX, OY), 0)); d.normalize()
for u in (126.4, 126.7, 126.9, 127.05, 127.12):
    for z in (14.78, 14.85, 14.92, 15.0):
        x, y = W(u, 192.0)
        h = bvh.ray_cast(Vector((x, y, z)), d)
        if h[0] is None: print(u, z, "MISS"); continue
        n, mt, nr = names[h[2]]; gu, gv = G(h[0].x, h[0].y)
        print(u, z, "hit", n, mt, "v %.2f" % gv, "front" if nr.dot(d) < 0 else "BACKFACE")
