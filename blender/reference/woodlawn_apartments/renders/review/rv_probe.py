"""Dump faces of an object inside a grid-G box (read-only).
    blender -b blender/woodlawn_apartments.blend --python .../rv_probe.py -- OBJ u0 u1 v0 v1 z0 z1 [MATSUBSTR]"""
import bpy, math, sys
argv = sys.argv[sys.argv.index("--") + 1:]
name = argv[0]; u0, u1, v0, v1, z0, z1 = map(float, argv[1:7]); ms = argv[7] if len(argv) > 7 else ""
TH = math.radians(29.1); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
for p in me.polygons:
    mn = me.materials[p.material_index].name if me.materials else "?"
    if ms and ms not in mn: continue
    pts = [M @ me.vertices[i].co for i in p.vertices]
    g = [G(q.x, q.y) for q in pts]
    if not all(u0 <= a <= u1 and v0 <= b <= v1 and z0 <= q.z <= z1 for (a, b), q in zip(g, pts)): continue
    n = R @ p.normal; nu, nv = G(n.x, n.y)
    print("F", mn, "n", round(nu, 2), round(nv, 2), round(n.z, 2), "area", round(p.area, 3),
          " ".join(f"({a:.3f},{b:.3f},{q.z:.2f})" for (a, b), q in zip(g, pts)))
