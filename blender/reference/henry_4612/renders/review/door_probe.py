"""Faces around the front door (read-only). blender -b blender/henry_4612.blend --python <this>"""
import bpy, math
TH = math.radians(4.96); C, S = math.cos(TH), math.sin(TH); OX, OY = -245.064, 131.335
def G(x, y):
    x, y = x - OX, y - OY
    return (x * C + y * S, -x * S + y * C)
for on in ("F_N_skin", "F_N_detail"):
    o = bpy.data.objects[on]; me = o.data; M = o.matrix_world; R = M.to_3x3()
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]
        us = [a for a, b in g]; vs = [b for a, b in g]; zs = [q.z - 6.60 for q in pts]
        if min(us) > 7.4 and max(us) < 9.6 and max(zs) < 3.9 and min(vs) > 15.3 and max(vs) < 15.7:
            n = (R @ p.normal).normalized()
            nu = n.x * C + n.y * S; nv = -n.x * S + n.y * C
            if abs(nv) > 0.9:
                print(on, me.materials[p.material_index].name, "v", round(min(vs), 3), round(max(vs), 3), "u", round(min(us), 2), round(max(us), 2), "h", round(min(zs), 2), round(max(zs), 2), "nv", round(nv, 2))
