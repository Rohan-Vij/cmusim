"""Read-only probe (never saves): dump faces of objects inside a grid-G box.
    blender -b blender/devonshire_1004.blend --python .../probe.py -- u0 u1 v0 v1 z0 z1 [name-substring]
"""
import bpy, sys, math
a = sys.argv[sys.argv.index("--") + 1:]
u0, u1, v0, v1, z0, z1 = map(float, a[:6]); sub = a[6] if len(a) > 6 else ""
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 122.5, 233.0
def G(x, y): return ((x - OX) * C + (y - OY) * S + OX, -(x - OX) * S + (y - OY) * C + OY)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for c in walk(bpy.data.collections["DEVONSHIRE_1004"]):
    for o in c.objects:
        if o.type != "MESH" or sub not in o.name: continue
        M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
        for p in me.polygons:
            pts = [M @ me.vertices[i].co for i in p.vertices]
            g = [G(q.x, q.y) for q in pts]
            us = [q[0] for q in g]; vs = [q[1] for q in g]; zs = [q.z for q in pts]
            if max(us) < u0 or min(us) > u1 or max(vs) < v0 or min(vs) > v1 or max(zs) < z0 or min(zs) > z1: continue
            n = R @ p.normal; nu, nv = G(n.x + OX, n.y + OY); nu -= OX; nv -= OY
            print(o.name, me.materials[p.material_index].name if me.materials else "?", "n(%.2f,%.2f,%.2f)" % (nu, nv, n.z),
                  "u %.2f-%.2f v %.2f-%.2f z %.2f-%.2f" % (min(us), max(us), min(vs), max(vs), min(zs), max(zs)), "A %.3f" % p.area)
