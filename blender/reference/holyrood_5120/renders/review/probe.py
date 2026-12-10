"""Dump faces inside a grid-G box (read-only).  -- u0 u1 v0 v1 z0 z1 [objsubstr]"""
import bpy, math, sys
argv = sys.argv[sys.argv.index("--") + 1:]
u0, u1, v0, v1, z0, z1 = map(float, argv[:6]); flt = argv[6] if len(argv) > 6 else ""
OX, OY = 562.0, 40.0; TH = math.radians(-13.2); C, S = math.cos(TH), math.sin(TH)
def G(x, y):
    dx, dy = x - OX, y - OY
    return (dx * C + dy * S, -dx * S + dy * C)
def Gn(n): return (n.x * C + n.y * S, -n.x * S + n.y * C, n.z)
for o in bpy.data.collections["HOLYROOD_5120"].all_objects:
    if o.type != "MESH" or flt not in o.name: continue
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]
        us = [a[0] for a in g]; vs = [a[1] for a in g]; zs = [q.z for q in pts]
        if max(us) < u0 or min(us) > u1 or max(vs) < v0 or min(vs) > v1 or max(zs) < z0 or min(zs) > z1: continue
        n = Gn((R @ p.normal).normalized())
        print(o.name, me.materials[p.material_index].name, "u %.3f..%.3f v %.3f..%.3f z %.3f..%.3f" % (min(us), max(us), min(vs), max(vs), min(zs), max(zs)),
              "n(%.2f,%.2f,%.2f)" % n, "A %.3f" % p.area)
