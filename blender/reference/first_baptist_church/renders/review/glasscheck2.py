"""Read-only: sample points on every glass face; any FRONT-facing opaque face (same facing as the glass) within 0.12 m
behind the sample is a z-fight candidate. Also any opaque face in front of glass within 0.005 (glass hidden). Never saves."""
import bpy, math, collections, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TOPN = "FIRST_BAPTIST_CHURCH"
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 2), round(-x * S + y * C, 2))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections[TOPN]) for o in c.objects if o.type == "MESH" and not o.hide_render]
ov, ot, owner, onorm = [], [], [], []
glass = []
for o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        mn = me.materials[t.material_index].name if me.materials else ""
        pts = [M @ me.vertices[i].co for i in t.vertices]
        n = (R @ t.normal).normalized()
        if "Glass" in mn:
            glass.append((o.name, pts, n, t.area))
        else:
            b = len(ov); ov += pts; ot.append((b, b + 1, b + 2)); owner.append((o.name, mn)); onorm.append(n)
bvh = BVHTree.FromPolygons(ov, ot)
random.seed(1)
tot = 0.0; bad = collections.Counter(); ex = {}
for on, pts, n, a in glass:
    k = max(3, int(a * 4))
    for _ in range(k):
        r1, r2 = random.random(), random.random()
        if r1 + r2 > 1: r1, r2 = 1 - r1, 1 - r2
        p = pts[0] + (pts[1] - pts[0]) * r1 + (pts[2] - pts[0]) * r2
        tot += a / k
        o = p + n * 0.0005
        hb = bvh.ray_cast(o, -n, 0.12)
        if hb[0] is not None and onorm[hb[2]].dot(n) > 0.5:
            key = (on, owner[hb[2]][0], owner[hb[2]][1], round(hb[3], 3)); bad[key] += a / k
            ex.setdefault(key, (G(p.x, p.y), round(p.z, 2), tuple(round(c, 2) for c in n)))
print("GLASS_AREA", round(tot, 1))
for k, v in bad.most_common(40): print("ZFIGHT_CAND", k, round(v, 2), ex[k])
