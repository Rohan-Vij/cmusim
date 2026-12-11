"""Read-only: what is under each chimney stack's footprint between the roof below and the stack bottom (never saves)."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
top = bpy.data.collections["PITT_MUSIC_BUILDING"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
deps = bpy.context.evaluated_depsgraph_get()
verts, tris, owner = [], [], []
for c in walk(top):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render or o.name.startswith("M_Chimney"): continue
        me = o.evaluated_get(deps).to_mesh(); M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
        for t in me.loop_triangles: tris.append(tuple(b + i for i in t.vertices)); owner.append(o.name)
bvh = BVHTree.FromPolygons(verts, tris)
CH = [("M_Chimney_SW", -286.9, -285.1, 527.9, 528.9), ("M_Chimney_SE", -288.9, -287.85, 520.4, 522.1),
      ("M_Chimney_NE_S", -276.8, -275.7, 522.9, 524.6), ("M_Chimney_NE_N", -276.9, -275.7, 530.2, 531.9),
      ("M_Chimney_NW_W", -286.1, -284.9, 537.7, 538.7), ("M_Chimney_NW_Mid", -282.5, -281.6, 536.9, 537.9),
      ("M_Chimney_Wing", -279.5, -278.4, 540.0, 541.5)]
for n, u0, u1, v0, v1 in CH:
    for fu in (0.1, 0.5, 0.9):
        for fv in (0.1, 0.5, 0.9):
            u = u0 + (u1 - u0) * fu; v = v0 + (v1 - v0) * fv
            x, y = W(u, v)
            h = bvh.ray_cast(Vector((x, y, 17.99)), Vector((0, 0, -1)), 30)
            zb = None if h[0] is None else round(h[0].z, 2)
            print("CHIM", n, round(u, 2), round(v, 2), "surface below stack bottom 18.0:", zb, owner[h[2]] if h[0] is not None else None, "gap", None if zb is None else round(18.0 - zb, 2))
