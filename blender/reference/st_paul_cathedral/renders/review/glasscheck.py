"""Read-only: distance from each glass face back to the nearest opaque surface behind it (z-fight risk). Never saves."""
import bpy, math, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TOPN = "ST_PAUL_CATHEDRAL"
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 1), round(-x * S + y * C, 1))
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections[TOPN]) for o in c.objects if o.type == "MESH" and not o.hide_render]
ov, ot = [], []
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
            for k in range(1, len(pts) - 1): ot.append((b, b + k, b + k + 1))
bvh = BVHTree.FromPolygons(ov, ot)
hist = collections.Counter(); area = collections.Counter(); front = collections.Counter(); ex = collections.defaultdict(list)
for on, mn, n, c, a in glass:
    hb = bvh.ray_cast(c + n * 0.001, -n, 2.0)   # behind
    hf = bvh.ray_cast(c + n * 0.001, n, 0.05)    # opaque just in front (glass buried behind a face)
    d = None if hb[0] is None else hb[3]
    k = "none<2m" if d is None else ("<1cm" if d < 0.01 else "<3cm" if d < 0.03 else "<10cm" if d < 0.10 else "<30cm" if d < 0.3 else ">=30cm")
    hist[(mn, k)] += 1; area[(mn, k)] += a
    if hf[0] is not None: front[mn] += 1
    if k in ("<1cm", "<3cm") and len(ex[(mn, k)]) < 6: ex[(mn, k)].append((G(c.x, c.y), round(c.z, 2), round(d, 3)))
print("GLASSFACES", len(glass))
for k in sorted(hist): print("GLASS", k, hist[k], "area", round(area[k], 1), ex.get(k, ""))
print("GLASS_OCCLUDED_FRONT", dict(front))
