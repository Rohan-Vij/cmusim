"""Read-only probe: faces of all model objects with ANY vertex in a G-box. -- u0 u1 v0 v1 z0 z1 [matsubstr]"""
import bpy, sys, math
a = sys.argv[sys.argv.index("--") + 1:]
TH = math.radians(-23.0); C, S = math.cos(TH), math.sin(TH)
G = lambda x, y: (x * C + y * S, -x * S + y * C)
u0, u1, v0, v1, z0, z1 = map(float, a[:6]); ms = a[6] if len(a) > 6 else ""
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for c in walk(bpy.data.collections["BRAMER_HOUSE"]):
  for o in c.objects:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if ms and ms not in mn: continue
        g = [G(q.x, q.y) + (q.z,) for q in (M @ me.vertices[i].co for i in p.vertices)]
        if any(u0 <= q[0] <= u1 and v0 <= q[1] <= v1 and z0 <= q[2] <= z1 for q in g):
            n = R @ p.normal; nu, nv = G(n.x, n.y)
            print("F", o.name, mn, "n", round(nu, 2), round(nv, 2), round(n.z, 2), [tuple(round(c, 2) for c in q) for q in g])
