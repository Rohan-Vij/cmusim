"""Read-only probe: faces of the S-face skin/detail near the jamb of the double window (u -123.53), and the NW-bay
leaded/plain glass separation. Never saves."""
import bpy, math
TH = math.radians(5.71); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for on in ("F_W0_S_skin", "F_W0_S_detail"):
    o = bpy.data.objects[on]; me = o.data; M = o.matrix_world
    for p in me.polygons:
        c = M @ p.center; u, v = G(c.x, c.y)
        n = p.normal
        nu = n.x * C + n.y * S
        if abs(u + 123.53) < 0.02 and abs(nu) > 0.99 and 10.3 < c.z < 12.1:
            vs = [M @ me.vertices[i].co for i in p.vertices]
            print("FACE", on, me.materials[p.material_index].name, "nu", round(nu, 3), "u", round(u, 4), "v",
                  [round(G(q.x, q.y)[1], 3) for q in vs], "z", [round(q.z, 2) for q in vs])
for on in ("F_W7_W_skin", "F_W7_W_detail"):
    o = bpy.data.objects[on]; me = o.data; M = o.matrix_world
    us = {}
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if "Glass" in mn:
            c = M @ p.center; us.setdefault(mn, set()).add(round(G(c.x, c.y)[0], 4))
    print("GLASS", on, {k: sorted(v) for k, v in us.items()})
