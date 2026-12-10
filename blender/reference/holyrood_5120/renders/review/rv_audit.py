"""Review audit for holyrood_5120 (read-only: never saves the .blend). Adapted from the Spirit House review.

    blender -b blender/holyrood_5120.blend --python blender/reference/holyrood_5120/renders/review/rv_audit.py
Grid G (NOTES.md): origin (562, 40), TH -13.2: u = dx cos + dy sin (+u ESE), v = -dx sin + dy cos (+v NNE, Holyrood Rd).
"""
import bpy, bmesh, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOPN = "holyrood_5120", "HOLYROOD_5120"
OX, OY = 562.0, 40.0
TH = math.radians(-13.2); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]
def G(x, y):
    dx, dy = x - OX, y - OY
    return (dx * C + dy * S, -dx * S + dy * C)
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty

top = bpy.data.collections[TOPN]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = []
for c in walk(top):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render: objs.append((c.name, o))
print("NOBJ", len(objs))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "users", m.users, "cull", m.use_backface_culling, tuple(round(v, 2) for v in m.diffuse_color))

for cn, o in sorted(objs, key=lambda t: t[0]):
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    gu = [G(v.x, v.y) for v in vs]
    us = [p[0] for p in gu]; vv = [p[1] for p in gu]
    zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    low = [v for v in vs if v.z < zmin + 0.05]
    gaps = [v.z - gz(v.x, v.y) for v in low]
    mats = sorted({me.materials[p.material_index].name for p in me.polygons if me.materials})
    tri = sum(len(p.vertices) - 2 for p in me.polygons)
    print("OBJ", o.name, cn, tri, "u", round(min(us), 2), round(max(us), 2), "v", round(min(vv), 2), round(max(vv), 2),
          "z", round(zmin, 2), round(zmax, 2), "bot-dem", round(min(gaps), 2), round(max(gaps), 2),
          "collide", o.get("cm_collide"), "uv", len(me.uv_layers), "loc", tuple(round(c, 2) for c in o.location), ",".join(mats))

massboxes = []
for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.transform(o.matrix_world)
    vol = bm.calc_volume(signed=True)
    print("MASS", o.name, "nonmanifold", nm, "vol", round(vol, 2), "faces", len(bm.faces))
    gu = [G(v.co.x, v.co.y) for v in bm.verts]
    massboxes.append((o.name, min(p[0] for p in gu), max(p[0] for p in gu), min(p[1] for p in gu), max(p[1] for p in gu),
                      min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts)))
    bm.free()

for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# ---- buried / high openings: glass and door faces
for cn, o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        if not me.materials: continue
        mn = me.materials[p.material_index].name
        if "Glass" not in mn and "Bronze" not in mn: continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3 or p.area < 0.3: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        cen = sum(pts, Vector()) / len(pts)
        g = gz(cen.x + n.x * 0.6, cen.y + n.y * 0.6)
        uu, vv_ = G(cen.x, cen.y)
        if g > zb + 0.15: print("BURIED", o.name, mn, round(uu, 2), round(vv_, 2), "z", round(zb, 2), round(zt, 2), "dem", round(g, 2))
        elif zb - g < 0.35 and "Glass" in mn and (zt - zb) < 1.9: print("LOWSILL", o.name, mn, round(uu, 2), round(vv_, 2), "z", round(zb, 2), round(zt, 2), "dem", round(g, 2))

# ---- coplanar overlaps across objects / materials
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.01: continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        mat = me.materials[p.material_index].name if me.materials else "?"
        faces.append((o.name, n, n.dot(pts[0]), pts, mat))
buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]; buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)
def proj(pts, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); t2 = n.cross(t1)
    return [(p.dot(t1), p.dot(t2)) for p in pts]
def clip(subj, clipp):
    def inside(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
    def inter(p, q, a, b):
        x1, y1 = p; x2, y2 = q; x3, y3 = a; x4, y4 = b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12: return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = subj
    for i in range(len(clipp)):
        a, b = clipp[i], clipp[(i + 1) % len(clipp)]
        inp = out; out = []
        if not inp: break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b): out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b): out.append(inter(s, e, a, b))
            s = e
    return out
def area2(P):
    return 0.5 * abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) if len(P) > 2 else 0
def ccw(P):
    a = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    return P if a > 0 else P[::-1]
hits = collections.Counter(); ex = {}
for key, idx in buck.items():
    if len(idx) < 2 or len(idx) > 6000: continue
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[0] == fb[0] and fa[4] == fb[4]: continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.004: continue
            A, B = ccw(proj(fa[3], fa[1])), ccw(proj(fb[3], fa[1]))
            ov = area2(clip(A, B))
            if ov > 0.002:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                cen = sum(fa[3], Vector()) / len(fa[3])
                ex.setdefault(k, []).append((round(ov, 3), tuple(round(c, 2) for c in G(cen.x, cen.y)), round(cen.z, 2), tuple(round(c, 2) for c in fa[1])))
for k, n in hits.most_common(120):
    print("COPLANAR", n, k, "area", round(sum(e[0] for e in ex[k]), 3), ex[k][:3])

# ---- BVH of everything
deps = bpy.context.evaluated_depsgraph_get()
verts, tris, tmat = [], [], []
for cn, o in objs:
    ev = o.evaluated_get(deps); me = ev.to_mesh(); M = o.matrix_world
    base = len(verts); verts += [M @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        tris.append(tuple(base + i for i in t.vertices)); tmat.append((o.name, me.materials[t.material_index].name if me.materials else "?"))
    ev.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris)

# ---- normals: large vertical skin faces whose outward ray hits geometry within 0.3 m (pointing into the wall)
inward = []
for cn, o in objs:
    if "FACADE" not in cn: continue
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.8: continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.2: continue
        c = M @ p.center
        h = bvh.ray_cast(c + n * 0.02, n, 0.5)
        if h[0] is not None and (h[0] - c).length > 0.03:
            on, mn = tmat[h[2]]
            # the face hit faces us? (its normal opposite ours) => we look into a solid
            inward.append((o.name, me.materials[p.material_index].name, round(p.area, 2), tuple(round(v, 2) for v in G(c.x, c.y)), round(c.z, 2), "hit", on, mn, round((h[0] - c).length, 2), round(h[1].dot(n), 2)))
print("FACING_INTO_SOLID", len(inward))
for r in inward[:60]: print("  IN", *r)

first = collections.Counter(); holes = []
inside_main = lambda u, v: (-20.3 < u < 4.5 and (-10.8 < v < 5.6) and not (-14.0 < u < -2.2 and v < -7.9))
for uu in np.arange(-22.0, 24.0, 0.25):
    for vv in np.arange(-17.0, 16.0, 0.25):
        x, y = W(uu, vv)
        h = bvh.ray_cast(Vector((x, y, 80.0)), Vector((0, 0, -1)))
        if h[0] is None: continue
        on, mn = tmat[h[2]]
        first[mn] += 1
        if inside_main(uu, vv) and h[0].z < 47 + 7.0: holes.append((round(uu, 2), round(vv, 2), round(h[0].z, 2), on, mn))
print("TOPDOWN_FIRSTHIT", dict(first))
print("ROOF_HOLES", len(holes), holes[:30])
# horizontal see-through test: rays along u and v at several heights through the main block
seethru = []
for z in (48.0, 49.5, 51.0, 52.5, 54.0, 56.0):
    for vv in np.arange(-10.5, 5.5, 0.5):
        x0, y0 = W(-30, vv); x1, y1 = W(15, vv)
        a = Vector((x0, y0, z)); dirv = (Vector((x1, y1, z)) - a).normalized()
        h = bvh.ray_cast(a, dirv, 60)
        if h[0] is None or G(h[0].x, h[0].y)[0] > -19.5: seethru.append(("u-ray", round(vv, 2), z, None if h[0] is None else round(G(h[0].x, h[0].y)[0], 2), None if h[0] is None else tmat[h[2]]))
print("SEETHRU_W", len(seethru), seethru[:20])
