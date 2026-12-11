"""Read-only probe for the forbes_5218 review: faces near given planes in grid G (never saves)."""
import bpy, math
TH = math.radians(-60.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 672.438, -317.176
def G(x, y):
    x -= OX; y -= OY
    return (x * C + y * S, -x * S + y * C)
def faces(objname, pred):
    o = bpy.data.objects[objname]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) + (q.z,) for q in pts]
        nu = n.x * C + n.y * S; nv = -n.x * S + n.y * C
        r = pred(g, (nu, nv, n.z))
        if r:
            us = [q[0] for q in g]; vs = [q[1] for q in g]; zs = [q[2] for q in g]
            print(objname, me.materials[p.material_index].name, "n", round(nu, 2), round(nv, 2), round(n.z, 2),
                  "u %.3f..%.3f v %.3f..%.3f z %.3f..%.3f" % (min(us), max(us), min(vs), max(vs), min(zs), max(zs)))
# 1. +u faces near u 2.85 on the stair
for ob in ("F_Porch", "F_Porch_detail"):
    faces(ob, lambda g, n: abs(n[0]) > 0.99 and all(2.80 < q[0] < 2.95 for q in g) and min(q[1] for q in g) < 17.3 and max(q[1] for q in g) > 16.9)
print("---- horizontal faces at the upper-porch door threshold (front, Z 24.2-24.25) and rear (24.28-24.33)")
for ob in ("F_Front_skin", "M_PorchFloor", "F_Rear_skin", "M_RearPorchFloor"):
    faces(ob, lambda g, n: n[2] > 0.99 and all(24.15 < q[2] < 24.35 for q in g))
print("---- 5220 door: faces with |nv|>0.99 at u 2.3-3.3, v 14.3-14.45, z 21.4-24.6")
for ob in ("F_Front_skin", "F_Front_detail"):
    faces(ob, lambda g, n: abs(n[1]) > 0.99 and all(2.3 < q[0] < 3.35 and 14.28 < q[1] < 14.5 and 21.4 < q[2] < 24.6 for q in g))
print("---- rear: the landing and the lower rear door")
for ob in ("F_RearPorch", "F_Rear_skin"):
    faces(ob, lambda g, n: all(1.8 < q[0] < 3.4 and -2.6 < q[1] < 1.4 and 21.0 < q[2] < 24.4 for q in g) and (abs(n[2]) > 0.99 or abs(n[1]) > 0.99) and ob != "F_Rear_skin" or (ob == "F_Rear_skin" and abs(n[1]) > 0.99 and all(2.0 < q[0] < 3.2 and q[2] < 24.4 for q in g)))
