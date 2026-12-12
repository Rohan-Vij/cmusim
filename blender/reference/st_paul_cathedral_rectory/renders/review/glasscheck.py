"""Read-only: for glass 3-10 cm in front of opaque, which object is behind and the exact gap. Never saves."""
import bpy, math, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TOPN = "ST_PAUL_CATHEDRAL_RECTORY"
TH = math.radians(24.0); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 1), round(-x * S + y * C, 1))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections[TOPN]) for o in c.objects if o.type == "MESH" and not o.hide_render]
ov, ot, owner = [], [], []
glass = []
for o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials else ""
        pts = [M @ me.vertices[i].co for i in p.vertices]
        if "Glass" in mn:
            glass.append((o.name, mn, (R @ p.normal).normalized(), sum(pts, Vector()) / len(pts), p.area))
        else:
            b = len(ov); ov += pts
            for k in range(1, len(pts) - 1): ot.append((b, b + k, b + k + 1)); owner.append((o.name, mn))
bvh = BVHTree.FromPolygons(ov, ot)
gaps = collections.Counter(); by = collections.Counter(); rows = []
for on, mn, n, c, a in glass:
    hb = bvh.ray_cast(c + n * 0.001, -n, 2.0)
    if hb[0] is None: continue
    d = hb[3]
    if 0.0 <= d < 0.15:
        facing = 'out' if hb[1].dot(n) > 0 else 'in'
        gaps[(round(d, 3), facing)] += 1; by[(on, owner[hb[2]][0], owner[hb[2]][1])] += a
        rows.append((round(a, 1), G(c.x, c.y), round(c.z, 1), tuple(round(v, 2) for v in n), round(d, 3), owner[hb[2]][0]))
print("GAPS", sorted(gaps.items()))
for k, v in by.most_common(): print("BEHIND", k, round(v, 1))
rows.sort(reverse=True)
for r in rows[:25]: print("BIG", *r)
