"""Read-only probe: south-facing faces on the west aisle front (left of the W tower), and the chimney shape. Never saves."""
import bpy, math, collections
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
cnt = collections.Counter(); zr = {}
for c in walk(bpy.data.collections["ST_PAUL_CATHEDRAL"]):
    for o in c.objects:
        if o.type != "MESH": continue
        M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
        for p in me.polygons:
            n = R @ p.normal; cc = M @ p.center; u, v = G(cc.x, cc.y)
            nv = -n.x * S + n.y * C
            if -362.5 < u < -355.9 and 269.5 < v < 277 and nv < -0.9 and 9 < cc.z < 22:
                m = me.materials[p.material_index].name
                k = (c.name, m, round(v, 1)); cnt[k] += p.area
                zr.setdefault(k, [99, 0]); zr[k][0] = min(zr[k][0], cc.z); zr[k][1] = max(zr[k][1], cc.z)
for k, a in sorted(cnt.items()): print("SWFACE", k, round(a, 2), [round(z, 1) for z in zr[k]])
