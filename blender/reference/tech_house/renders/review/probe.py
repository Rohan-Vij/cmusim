"""Read-only probe: faces of named objects in a G-box. blender -b ... --python probe.py -- OBJ u0 u1 v0 v1 z0 z1"""
import bpy, sys, math
a = sys.argv[sys.argv.index("--") + 1:]
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
G = lambda x, y: (x * C + y * S, -x * S + y * C)
u0, u1, v0, v1, z0, z1 = map(float, a[1:7])
for name in a[0].split(","):
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) + (q.z,) for q in pts]
        if all(u0 <= q[0] <= u1 and v0 <= q[1] <= v1 and z0 <= q[2] <= z1 for q in g):
            n = R @ p.normal; nu, nv = G(n.x, n.y)
            print(name, me.materials[p.material_index].name, "n", round(nu, 2), round(nv, 2), round(n.z, 2), [tuple(round(c, 2) for c in q) for q in g])
