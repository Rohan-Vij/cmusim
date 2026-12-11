"""Read-only probe: faces of named objects in a grid-G box (gladstone_99 review). Never saves."""
import bpy, math, sys
TH = math.radians(28.87); C, S = math.cos(TH), math.sin(TH); OX, OY = 654.745, -379.095
def G(x, y): x, y = x - OX, y - OY; return (x * C + y * S, -x * S + y * C)
argv = sys.argv[sys.argv.index("--") + 1:]
names = argv[0].split(","); u0, u1, v0, v1, z0, z1 = map(float, argv[1:7])
for n in names:
    o = bpy.data.objects[n]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]
        if max(a for a, b in g) < u0 or min(a for a, b in g) > u1 or max(b for a, b in g) < v0 or min(b for a, b in g) > v1: continue
        if max(q.z for q in pts) < z0 or min(q.z for q in pts) > z1: continue
        nn = (R @ p.normal).normalized(); nu, nv = G(nn.x + OX, nn.y + OY)
        print("F", n, me.materials[p.material_index].name, "n(u,v,z)", round(nu, 2), round(nv, 2), round(nn.z, 2),
              "u", round(min(a for a, b in g), 3), round(max(a for a, b in g), 3), "v", round(min(b for a, b in g), 3), round(max(b for a, b in g), 3),
              "z", round(min(q.z for q in pts), 3), round(max(q.z for q in pts), 3))
