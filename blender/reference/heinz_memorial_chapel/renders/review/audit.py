"""Review audit for heinz_memorial_chapel (read-only: never saves the .blend). Adapted from the beeler_5111 review.

    blender -b blender/heinz_memorial_chapel.blend --python blender/reference/heinz_memorial_chapel/renders/review/audit.py
Plan frame (u, v) from NOTES.md: TH = 43.26 deg, no origin offset. u NE along the nave, v NW.
"""
import bpy, bmesh, math, json, sys, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
SLUG, TOPN = "heinz_memorial_chapel", "HEINZ_MEMORIAL_CHAPEL"
TH = math.radians(43.26); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
def guv(u, v): return gz(*W(u, v))
def mname(me, i):
    if not me.materials or i >= len(me.materials) or me.materials[i] is None: return "NONE"
    return me.materials[i].name
top = bpy.data.collections[TOPN]
def walk(c, path=()):
    yield c, path + (c.name,)
    for ch in c.children: yield from walk(ch, path + (c.name,))
objs = []
for c, path in walk(top):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render: objs.append((c.name, o))
print("NOBJ", len(objs))
for c, path in walk(top): print("COLL", c.name, "cm_collide", c.get("cm_collide"))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "users", m.users, "cull", m.use_backface_culling, tuple(round(v, 2) for v in m.diffuse_color))
for cn, o in sorted(objs, key=lambda t: t[0]):
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    gu = [G(v.x, v.y) for v in vs]
    us = [p[0] for p in gu]; vv = [p[1] for p in gu]
    mats = collections.Counter(mname(me, p.material_index) for p in me.polygons)
    slots = [m.name if m else None for m in me.materials]
    tri = sum(len(p.vertices) - 2 for p in me.polygons)
    print("OBJ", o.name, cn, tri, "u", round(min(us), 2), round(max(us), 2), "v", round(min(vv), 2), round(max(vv), 2),
          "z", round(min(v.z for v in vs), 2), round(max(v.z for v in vs), 2), "collide", o.get("cm_collide"), "text", repr(o.get("text")),
          "slots", slots, dict(mats), "ident", M.is_identity if hasattr(M, "is_identity") else None)
for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.transform(o.matrix_world)
    vol = bm.calc_volume(signed=True)
    if nm or vol <= 0: print("MASSBAD", o.name, "nonmanifold", nm, "vol", round(vol, 2))
    bm.free()
for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)
    # flipped normals: faces in MB solids are oriented away from centroid; spot-check: downward-facing faces high up on roofs
# ---- buried glass
for cn, o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        if "Glass" not in mname(me, p.material_index): continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3 or p.area < 0.05: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); cen = sum(pts, Vector()) / len(pts)
        g = gz(cen.x + n.x * 0.6, cen.y + n.y * 0.6)
        if g > zb + 0.15: print("BURIED", o.name, [round(c, 1) for c in G(cen.x, cen.y)], round(zb, 2), round(g, 2))
# ---- coplanar overlaps across objects / materials
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.02: continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        faces.append((o.name, n, n.dot(pts[0]), pts, mname(me, p.material_index)))
buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]; buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)
def proj(pts, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); t2 = n.cross(t1)
    return [(p.dot(t1), p.dot(t2)) for p in pts]
def bbox(P): return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
hits = collections.Counter(); ex = {}
for key, idx in buck.items():
    if len(idx) < 2 or len(idx) > 3000: continue
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[4] == fb[4]: continue          # same material: invisible even if coplanar
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005: continue
            A, B = bbox(proj(fa[3], fa[1])), bbox(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.03 and oy > 0.03:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                if k not in ex:
                    cen = sum(fa[3], Vector()) / len(fa[3])
                    ex[k] = (round(ox, 2), round(oy, 2), tuple(round(c, 2) for c in G(cen.x, cen.y)), round(cen.z, 2), tuple(round(c, 2) for c in fa[1]))
for k, n in hits.most_common(60): print("COPLANAR", n, k, ex[k])

# ---- collider: build the kit proxies in memory and walk the approaches on it
built, report = proxies.build_all(top, SLUG)
col = next(o for o in built if o.name.startswith("COLLIDER"))
me = col.data; M = col.matrix_world
cv = [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
cbvh = BVHTree.FromPolygons(cv, [tuple(t.vertices) for t in me.loop_triangles])
print("COLLIDER tris", len(me.loop_triangles))
def down(u, v, ztop):
    x, y = W(u, v)
    h = cbvh.ray_cast(Vector((x, y, ztop)), Vector((0, 0, -1)), ztop - 5.0)
    return None if h[0] is None else round(h[0].z, 3)
def profile(name, p0, p1, n, ztop):
    prev = None
    for k in range(n + 1):
        t = k / n; u = p0[0] + (p1[0] - p0[0]) * t; v = p0[1] + (p1[1] - p0[1]) * t
        z = down(u, v, ztop); g = guv(u, v)
        top = z if z is not None else g
        step = None if prev is None else round(top - prev, 3)
        print("WALK", name, round(u, 2), round(v, 2), "coll", z, "dem", round(g, 2), "step", step)
        prev = top
def horiz(name, p0, p1, zs):
    x0, y0 = W(*p0); x1, y1 = W(*p1)
    dvec = Vector((x1 - x0, y1 - y0, 0)); L = dvec.length; dvec.normalize()
    for z in zs:
        h = cbvh.ray_cast(Vector((x0, y0, z)), dvec, L)
        print("HORIZ", name, "z", z, "hit", None if h[0] is None else (tuple(round(c, 2) for c in G(h[0].x, h[0].y)), round(h[3], 2)))
profile("west_axis", (-401.0, 390.95), (-393.8, 390.95), 36, 12.0)
profile("west_off", (-401.0, 389.3), (-393.8, 389.3), 36, 12.0)
profile("west_edge", (-401.0, 387.0), (-394.6, 387.0), 32, 12.0)
for zr in (8.05, 8.35, 8.85, 9.6):
    horiz("west_to_door_v389.3", (-401.0, 389.3), (-393.0, 389.3), [zr])
    horiz("west_to_door_v392.6", (-401.0, 392.6), (-393.0, 392.6), [zr])
profile("north_acc", (-366.2, 412.0), (-366.2, 406.2), 29, 12.0)
profile("north_acc_off", (-365.4, 412.0), (-365.4, 406.2), 29, 12.0)
for zr in (7.45, 7.7, 8.0, 8.5, 9.0):
    horiz("north_to_door", (-366.2, 412.0), (-366.2, 405.0), [zr])
    horiz("north_to_door_off", (-365.4, 412.0), (-365.4, 405.0), [zr])
# bottom faces of the north door leaves and the water table near it (render geometry)
for cn, o in objs:
    if o.name not in (TOPN + "_FACADE_N",): continue
    me = o.data; M = o.matrix_world
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        cen = sum(pts, Vector()) / len(pts); uu, vv = G(cen.x, cen.y)
        if -368.5 < uu < -364.0 and vv > 406.0 and cen.z < 9.0 and p.normal.z < -0.5 or (-368.5 < uu < -364.0 and vv > 406.3 and abs(p.normal.z) < 0.1 and cen.z < 8.6 and abs(p.normal.y*0)+1):
            if -368.5 < uu < -364.0 and vv > 406.0:
                print("NFACE", mname(me, p.material_index), round(uu, 2), round(vv, 2), round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), tuple(round(c, 2) for c in p.normal), round(p.area, 2))
proxies.remove(built)
