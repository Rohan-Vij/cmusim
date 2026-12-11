# read-only: list F_Porch / F_Porch_detail faces whose normal is along -u / +u near the porch ends (u 0.1-0.3, 5.45-5.65)
import bpy, math
TH = math.radians(-60.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 672.438, -317.176
def G(x, y):
    x -= OX; y -= OY
    return (x * C + y * S, -x * S + y * C)
for on in ("F_Porch", "F_Porch_detail"):
    o = bpy.data.objects[on]; M = o.matrix_world; R = M.to_3x3()
    for p in o.data.polygons:
        n = (R @ p.normal).normalized()
        nu = n.x * C + n.y * S
        if abs(nu) < 0.99 or p.area < 0.02: continue
        pts = [M @ o.data.vertices[i].co for i in p.vertices]
        us = [G(q.x, q.y)[0] for q in pts]; vs = [G(q.x, q.y)[1] for q in pts]
        u = sum(us) / len(us)
        if 0.1 < u < 0.3 or 5.45 < u < 5.65:
            print("F", on, "nu", round(nu), "u", round(u, 3), "v", round(min(vs), 2), round(max(vs), 2), "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), o.data.materials[p.material_index].name)
