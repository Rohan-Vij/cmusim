"""Read-only probes for the beeler_5111 review (never saves)."""
import bpy, bmesh, math
from mathutils import Vector
TH = math.radians(30.5); C, S = math.cos(TH), math.sin(TH); OX, OY = 597.25, -79.822
def G(x, y):
    x -= OX; y -= OY
    return (x * C + y * S, -x * S + y * C)
def mn(me, i):
    return me.materials[i].name if me.materials and i < len(me.materials) and me.materials[i] else "NONE"
for name in ("M_Bay_Roof", "M_Roof", "F_Roof_detail", "M_Rake_NE", "F_NE_skin", "F_NE_detail"):
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        gu = [G(q.x, q.y) for q in pts]
        u0 = min(a for a, b in gu); u1 = max(a for a, b in gu)
        if u1 > 4.12 and min(q.z for q in pts) < 28.0:
            n = R @ p.normal
            nu = n.x * C + n.y * S; nv = -n.x * S + n.y * C
            print("NEPROBE", name, mn(me, p.material_index), "u", round(u0, 2), round(u1, 2), "v", round(min(b for a, b in gu), 2), round(max(b for a, b in gu), 2),
                  "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), "n", round(nu, 2), round(nv, 2), round(n.z, 2), "area", round(p.area, 3))
# normals of open entrance meshes: count faces whose normal points toward the object's centre
for name in ("F_Stoop", "F_Rear_step", "F_Roof_trim", "SIGN_1"):
    o = bpy.data.objects[name]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    cen = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    inward = sum(1 for f in bm.faces if f.normal.dot(f.calc_center_median() - cen) < -1e-4)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    print("NORM", name, "faces", len(bm.faces), "inward", inward, "nonmanifold", nm, "vol", round(bm.calc_volume(signed=True), 3))
    if name == "F_Stoop":
        for f in bm.faces:
            c = f.calc_center_median(); u, v = G(c.x, c.y)
            nu = f.normal.x * C + f.normal.y * S; nv = -f.normal.x * S + f.normal.y * C
            print("  STOOPF", round(u, 2), round(v, 2), round(c.z, 2), "n", round(nu, 2), round(nv, 2), round(f.normal.z, 2), round(f.calc_area(), 3))
    bm.free()
