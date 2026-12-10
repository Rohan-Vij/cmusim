"""Read-only probe: detail faces whose plane matches the S-face double-window E jamb (u -123.525, normal -u)."""
import bpy, math
TH = math.radians(5.71); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
o = bpy.data.objects["F_W0_S_detail"]; me = o.data; M = o.matrix_world
for p in me.polygons:
    n = p.normal; nu = n.x * C + n.y * S
    if abs(nu) < 0.99: continue
    vs = [M @ me.vertices[i].co for i in p.vertices]
    us = [G(q.x, q.y)[0] for q in vs]
    if abs(sum(us) / len(us) + 123.525) < 0.01 or abs(sum(us) / len(us) + 124.875) < 0.01:
        print("DFACE", me.materials[p.material_index].name, "nu", round(nu, 2), "u", [round(x, 3) for x in us], "v",
              [round(G(q.x, q.y)[1], 3) for q in vs], "z", [round(q.z, 2) for q in vs], "area", round(p.area, 3))
