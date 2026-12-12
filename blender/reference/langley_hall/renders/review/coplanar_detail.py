"""Review: list the faces behind the visible coplanar pairs in audit.txt (read-only, never saves)."""
import bpy, math
from mathutils import Vector
TH = math.radians(42.9); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
Q = [("F_Bar_NE", "MAT_Louvre", 0, -363.0), ("F_Bridge_NE", "MAT_GlassDark", 0, -366.0), ("D_Bar_NE", "MAT_MullionGrey", 0, -363.0),
     ("F_Bar_NE", "MAT_ExposedAggregate", 0, -363.0), ("F_Bar_NE", "MAT_Limestone", 0, -363.0), ("M_Bridge", "MAT_Limestone", 0, -366.0),
     ("D_Shafts", "MAT_MullionGrey", 0, -361.9), ("D_Shafts", "MAT_MetalPanel", 0, -361.9)]
for name, mat, axis, val in Q:
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    rows = []
    for p in me.polygons:
        if me.materials[p.material_index].name != mat: continue
        n = (R @ p.normal).normalized()
        if n.x * C + n.y * S < 0.99: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        us = [G(q.x, q.y)[0] for q in pts]
        if abs(sum(us) / len(us) - val) > 0.006: continue
        vs = [G(q.x, q.y)[1] for q in pts]; zs = [q.z for q in pts]
        rows.append((round(min(vs), 2), round(max(vs), 2), round(min(zs), 2), round(max(zs), 2), round(sum(us) / len(us), 3)))
    rows.sort()
    print("Q", name, mat, len(rows), rows[:12])
# what is M_Bridge's NE face material, and wall planes of F_Bridge_NE
o = bpy.data.objects["M_Bridge"]; print("M_Bridge mats", [m.name for m in o.data.materials])
for nm in ("F_Bridge_NE", "F_Bridge_SW"):
    o = bpy.data.objects[nm]; M = o.matrix_world
    us = sorted({round(G(*(M @ v.co).xy)[0], 2) for v in o.data.vertices})
    print(nm, "u planes", us[:20], [m.name for m in o.data.materials])
