"""Read-only probe for mm_house_27591674: handrail faces vs the stoop cheek-wall faces (coplanar check from audit.py).
    blender -b blender/mm_house_27591674.blend --python blender/reference/mm_house_27591674/renders/review/rail_probe.py
"""
import bpy, math
TH = math.radians(29.0); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for nm in ("F_Entry_detail", "F_Entry"):
    o = bpy.data.objects[nm]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        n = (R @ p.normal).normalized(); nu = n.x * C + n.y * S
        if abs(nu) < 0.99: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]; uv = [G(q.x, q.y) for q in pts]
        u = sum(a for a, b in uv) / len(uv)
        if not (325.5 < u < 328.4 or 317.9 < u < 321.0): continue
        print("FACE", nm, me.materials[p.material_index].name, "nu", round(nu), "u", round(u, 3),
              "v", round(min(b for a, b in uv), 2), round(max(b for a, b in uv), 2),
              "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), "area", round(p.area, 3))
