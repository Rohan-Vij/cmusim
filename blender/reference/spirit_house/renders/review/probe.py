"""Read-only face probe for spirit_house: faces of <obj> (or all, '*') inside a grid-G box, with material and normal.
    blender -b blender/spirit_house.blend --python probe.py -- <obj|*> u0 u1 v0 v1 z0 z1 [mat-substring]
Also prints outer-plane faces whose normal points back into the house (NORMAL_IN) for every FACADE skin."""
import bpy, math, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
TH = math.radians(29.5); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
name = a[0]; u0, u1, v0, v1, z0, z1 = map(float, a[1:7]); ms = a[7] if len(a) > 7 else ""
for o in bpy.data.objects:
    if o.type != "MESH" or (name != "*" and o.name != name): continue
    if o.users_collection and o.users_collection[0].name == "REF": continue
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials else "?"
        if ms and ms not in mn: continue
        c = M @ p.center; u, v = G(c.x, c.y)
        if not (u0 <= u <= u1 and v0 <= v <= v1 and z0 <= c.z <= z1): continue
        n = (R @ p.normal).normalized(); nu, nv = G(n.x, n.y)
        pts = [M @ me.vertices[i].co for i in p.vertices]; gp = [G(q.x, q.y) for q in pts]
        print("F", o.name, mn, "c", round(u, 3), round(v, 3), round(c.z, 3), "n", round(nu, 2), round(nv, 2), round(n.z, 2), "area", round(p.area, 3),
              "u", round(min(q[0] for q in gp), 3), round(max(q[0] for q in gp), 3), "v", round(min(q[1] for q in gp), 3), round(max(q[1] for q in gp), 3),
              "z", round(min(q.z for q in pts), 3), round(max(q.z for q in pts), 3))
bad = 0
for o in bpy.data.objects:
    if o.type != "MESH" or not o.name.startswith("F_") or "skin" not in o.name: continue
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.2: continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.2: continue
        c = M @ p.center; u, v = G(c.x, c.y); nu, nv = G(n.x, n.y)
        wrong = (u > 415.70 and nu < -0.9) or (u < 407.50 and nu > 0.9) or (v > -570.30 and nv < -0.9 and not (409.2 < u < 414.3)) or (v < -583.93 and nv > 0.9)
        if wrong:
            bad += 1; print("NORMAL_IN", o.name, me.materials[p.material_index].name, round(u, 2), round(v, 2), round(c.z, 2), round(p.area, 2))
print("NORMAL_IN_TOTAL", bad)
