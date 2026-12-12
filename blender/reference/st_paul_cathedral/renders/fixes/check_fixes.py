"""Read-only checks after the review fixes (never saves):
GLASS  every glass / louvre face: the nearest opaque face behind it (ray from the centroid); FAIL if 5 mm..0.10 m
MANIFOLD  every massing object closed (every edge has 2 faces)
UV     every model mesh has a UV layer"""
import bpy, math, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TOPN = "ST_PAUL_CATHEDRAL"
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections[TOPN]) for o in c.objects if o.type == "MESH" and not o.hide_render]
ov, ot, own, glass = [], [], [], []
for o in objs:
    me = o.data; M = o.matrix_world
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials else ""
        pts = [M @ me.vertices[i].co for i in p.vertices]
        if "Glass" in mn or (mn == "MAT_IronBlack" and p.area > 0.25 and abs(p.normal.z) < 0.1 and o.name.startswith("M_")):
            glass.append((o.name, mn, p.normal.copy(), sum(pts, Vector()) / len(pts), p.area))
        else:
            b = len(ov); ov += pts
            for k in range(1, len(pts) - 1): ot.append((b, b + k, b + k + 1)); own.append((o.name, mn))
bvh = BVHTree.FromPolygons(ov, ot)
bad = collections.Counter(); badA = 0.0; n = 0; area = 0.0
for on, mn, nrm, c, a in glass:
    n += 1; area += a
    h = bvh.ray_cast(c + nrm * 0.001, -nrm, 2.0)
    if h[0] is not None and 0.005 < h[3] < 0.10:
        bad[(on, mn, own[h[2]][0], round(h[3], 3))] += 1; badA += a
print(f"GLASS faces {n} area {area:.1f} m2; with opaque 5mm-10cm behind: {sum(bad.values())} faces {badA:.1f} m2")
for k, v in bad.most_common(20): print("  GLASSBAD", k, v)
nm = 0
for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    me = o.data
    cnt = collections.Counter()
    for p in me.polygons:
        for e in p.edge_keys: cnt[e] += 1
    open_ = sum(1 for v in cnt.values() if v != 2)
    if open_: print("  OPEN", o.name, open_); nm += 1
print("MANIFOLD massing objects not closed:", nm)
print("UV missing:", [o.name for o in objs if not o.data.uv_layers])
print("MATERIALS", sorted({s.material.name for o in objs for s in o.material_slots if s.material and any(p.material_index == s.slot_index for p in o.data.polygons)}) if False else sorted({o.data.materials[p.material_index].name for o in objs for p in o.data.polygons}))
