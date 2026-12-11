"""Review probe (read-only): faces of an object inside a grid-G box.
    blender -b blender/winthrop_aux.blend --python .../probe.py -- OBJ u0 u1 v0 v1 z0 z1
"""
import bpy, sys, math
a = sys.argv[sys.argv.index("--") + 1:]
name = a[0]; u0, u1, v0, v1, z0, z1 = map(float, a[1:7])
c, s = math.cos(math.radians(4.5)), math.sin(math.radians(4.5))
o = bpy.data.objects[name]; M = o.matrix_world; me = o.data
for p in me.polygons:
    pts = [M @ me.vertices[i].co for i in p.vertices]
    G = [(q.x * c + q.y * s, -q.x * s + q.y * c, q.z) for q in pts]
    cu = sum(g[0] for g in G) / len(G); cv = sum(g[1] for g in G) / len(G); cz = sum(g[2] for g in G) / len(G)
    if u0 <= cu <= u1 and v0 <= cv <= v1 and z0 <= cz <= z1:
        n = (M.to_3x3() @ p.normal).normalized()
        nu, nv = n.x * c + n.y * s, -n.x * s + n.y * c
        mat = me.materials[p.material_index].name
        print("F", name, mat, "n", round(nu, 2), round(nv, 2), round(n.z, 2), "u", round(min(g[0] for g in G), 3), round(max(g[0] for g in G), 3),
              "v", round(min(g[1] for g in G), 3), round(max(g[1] for g in G), 3), "z", round(min(g[2] for g in G), 3), round(max(g[2] for g in G), 3), "area", round(p.area, 3))
