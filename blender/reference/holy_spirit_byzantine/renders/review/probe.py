"""Review probes for holy_spirit_byzantine (read-only: never saves the .blend).

    blender -b blender/holy_spirit_byzantine.blend --python blender/reference/holy_spirit_byzantine/renders/review/probe.py

EXACT coplanar overlaps (triangle centroids of face A strictly inside a coplanar, same-facing face B of a different
material or object), material slot audit, mosaic/glass normals, door sills vs landings, entrance step risers.
"""
import bpy, math, json, collections
from mathutils import Vector
from mathutils.geometry import intersect_point_tri_2d

TOPN = "HOLY_SPIRIT_BYZANTINE"
TH = math.radians(35.2); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
top = bpy.data.collections[TOPN]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(top) for o in c.objects if o.type == "MESH" and not o.hide_render]
def mname(me, i):
    if not me.materials or i >= len(me.materials) or me.materials[i] is None: return "NONE"
    return me.materials[i].name
for o in objs:
    slots = [m.name if m else None for m in o.data.materials]
    if None in slots: print("NONESLOT", o.name, slots)
    used = {p.material_index for p in o.data.polygons}
    bad = [i for i in used if i >= len(slots) or slots[i] is None]
    if bad: print("NONEFACE", o.name, bad)

# ---- exact coplanar overlaps
tris = []   # (obj, mat, n, d, (a,b,c) world, centroid, area)
for o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        if t.area < 1e-5: continue
        pts = [M @ me.vertices[i].co for i in t.vertices]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length < 1e-9: continue
        n.normalize()
        tris.append((o.name, mname(me, t.material_index), n, n.dot(pts[0]), pts, sum(pts, Vector()) / 3, (pts[1] - pts[0]).cross(pts[2] - pts[0]).length / 2))
buck = collections.defaultdict(list)
for i, t in enumerate(tris):
    n = t[2]; buck[(round(n.x * 50), round(n.y * 50), round(n.z * 50), round(t[3] * 100))].append(i)
def basis(n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); return t1, n.cross(t1)
hits = collections.defaultdict(float); ex = {}
keys = list(buck)
for key in keys:
    # neighbouring buckets too (rounding edges)
    cand = []
    for dk in (-1, 0, 1):
        cand += buck.get((key[0], key[1], key[2], key[3] + dk), [])
    own = buck[key]
    for ia in own:
        A = tris[ia]
        t1, t2 = basis(A[2])
        ca = A[5]; pa = Vector((ca.dot(t1), ca.dot(t2)))
        for ib in cand:
            if ib == ia: continue
            B = tris[ib]
            if A[0] == B[0] and A[1] == B[1]: continue
            if A[2].dot(B[2]) < 0.99995 or abs(B[2].dot(A[5] - B[4][0])) > 0.004: continue   # centroid-to-plane distance (not n.p: |p| ~ 300 m)
            q = [Vector((p.dot(t1), p.dot(t2))) for p in B[4]]
            if intersect_point_tri_2d(pa, *q):
                k = (A[0], A[1], B[0], B[1]); hits[k] += A[6]
                if k not in ex:
                    u, v = G(ca.x, ca.y); cb = B[5]; ub, vb = G(cb.x, cb.y)
                    ex[k] = (round(u, 3), round(v, 3), round(ca.z, 2), tuple(round(c, 3) for c in A[2]), round(A[3], 4), "B", round(ub, 3), round(vb, 3), round(cb.z, 2), tuple(round(c, 3) for c in B[2]), round(B[3], 4))
                break
for k, a in sorted(hits.items(), key=lambda t: -t[1]):
    print("EXACT_COPLANAR area %.3f" % a, k, ex[k])

# ---- mosaic and glass orientation (outward = away from the building centre)
cu, cv = 214.0, 199.6
for o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        mn = mname(me, p.material_index)
        if mn not in ("MAT_Mosaic",) or p.area < 0.3: continue
        c = M @ p.center; n = R @ p.normal
        u, v = G(c.x, c.y); nu, nv = G(n.x, n.y)
        print("MOSAIC", o.name, round(u, 2), round(v, 2), round(c.z, 2), "area", round(p.area, 2), "n_uv", round(nu, 2), round(nv, 2))

# ---- degenerate faces
for o in objs:
    for p in o.data.polygons:
        if p.area < 1e-6:
            c = o.matrix_world @ p.center; print("DEGEN", o.name, p.index, len(p.vertices), tuple(round(x, 2) for x in (*G(c.x, c.y), c.z)))

# ---- horizontal top surfaces near the entrances (walkable treads / landings), sorted by height
def tops(region):
    out = []
    for o in objs:
        if o.get("cm_collide") == 0: continue
        me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
        for p in me.polygons:
            n = R @ p.normal
            if n.z < 0.9: continue
            c = M @ p.center; u, v = G(c.x, c.y)
            if region(u, v): out.append((round(c.z, 3), o.name, round(u, 2), round(v, 2), round(p.area, 2)))
    return sorted(set(out))
print("TOPS west", tops(lambda u, v: 178 < u < 187 and 196 < v < 203))
print("TOPS south", tops(lambda u, v: 213 < u < 219 and 179 < v < 185.5))
print("TOPS north", tops(lambda u, v: 213 < u < 219 and 213 < v < 217))
print("TOPS rect", tops(lambda u, v: 229 < u < 234 and 177 < v < 182))
print("TOPS sacS", tops(lambda u, v: 222.5 < u < 225 and 185.5 < v < 188))
