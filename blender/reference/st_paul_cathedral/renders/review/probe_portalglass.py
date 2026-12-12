"""Read-only: what sits behind the side-portal glazing (MAT_GlassDark) and the tympanum glass. Never saves."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 2), round(-x * S + y * C, 3))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections["ST_PAUL_CATHEDRAL"]) for o in c.objects if o.type == "MESH"]
ov, ot, own = [], [], []
gl = []
for o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        mn = me.materials[p.material_index].name; pts = [M @ me.vertices[i].co for i in p.vertices]
        if "Glass" in mn:
            gl.append((o.name, mn, (R @ p.normal).normalized(), sum(pts, Vector()) / len(pts), p.area))
        else:
            b = len(ov); ov += pts
            for k in range(1, len(pts) - 1): ot.append((b, b + k, b + k + 1)); own.append((o.name, mn))
bvh = BVHTree.FromPolygons(ov, ot)
for on, mn, n, c, a in gl:
    if mn != "MAT_GlassDark" and not (abs(G(c.x, c.y)[1] - 263.8) < 0.1 and c.z < 17): continue
    if abs(n.z) > 0.5: continue
    hb = bvh.ray_cast(c + n * 0.0005, -n, 1.0)
    print("PG", mn, G(c.x, c.y), round(c.z, 2), "n", tuple(round(v, 2) for v in n), "area", round(a, 2),
          "behind", None if hb[0] is None else (round(hb[3], 4), own[hb[2]], tuple(round(v, 2) for v in hb[1])))
