"""Read-only: N-facing faces of F_Front_skin / F_Front_detail around the front door (u 0.4..2.4) with their plane v, material
and extent, to find coplanar door-leaf / glass pairs. Never saves.
    blender -b blender/henry_4626.blend --python blender/reference/henry_4626/renders/review/door_probe.py
"""
import bpy, math
TH = math.radians(5.31); C, S = math.cos(TH), math.sin(TH); OX, OY = -186.85, 138.495
def G(x, y): x, y = x - OX, y - OY; return (x * C + y * S, -x * S + y * C)
for name in ("F_Front_skin", "F_Front_detail"):
    o = bpy.data.objects[name]; me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        g = [G(*(M @ me.vertices[i].co).xy) for i in p.vertices]
        zs = [(M @ me.vertices[i].co).z - 4.92 for i in p.vertices]
        us = [a for a, b in g]; vs = [b for a, b in g]
        if min(us) < 0.3 or max(us) > 2.5 or max(zs) < 0.6 or min(zs) > 3.6: continue
        nu = n.x * C + n.y * S; nv = -n.x * S + n.y * C
        if nv < 0.9: continue
        print(name, me.materials[p.material_index].name, "v", round(sum(vs) / len(vs), 3), "u", round(min(us), 2), round(max(us), 2), "h", round(min(zs), 2), round(max(zs), 2))
