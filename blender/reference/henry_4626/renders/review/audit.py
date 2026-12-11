"""Review audit for henry_4626 (read-only: never saves the .blend). Adapted from the henry_4618 review (grid G of henry_4626 NOTES.md: origin (-186.85, 138.495), +5.31 deg).

    blender -b blender/henry_4626.blend --python blender/reference/henry_4626/renders/review/audit.py
"""
import bpy, bmesh, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOPN = "henry_4626", "HENRY_4626"
TH = math.radians(5.31); C, S = math.cos(TH), math.sin(TH); OX, OY = -186.85, 138.495
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]; dsm = ref["dsm"]
def G(x, y): x, y = x - OX, y - OY; return (x * C + y * S, -x * S + y * C)
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    # bilinear DEM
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
          "z", round(zmin, 2), round(zmax, 2), "bot-dem", round(min(gaps), 2), round(max(gaps), 2), "collide", o.get("cm_collide"), "text", o.get("text"), ",".join(mats))

for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.transform(o.matrix_world)
    print("MASS", o.name, "nonmanifold", nm, "vol", round(bm.calc_volume(signed=True), 1), "faces", len(bm.faces))
    bm.free()

for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# ---- buried openings: glass faces whose bottom edge is below grade (measured 0.6 m outward of the face)
bur = collections.Counter(); bex = {}
for cn, o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        if not me.materials: continue
        mn = me.materials[p.material_index].name
        if "Glass" not in mn: continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3 or p.area < 0.05: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        cen = sum(pts, Vector()) / len(pts)
        g = gz(cen.x + n.x * 0.6, cen.y + n.y * 0.6)
        if g > zb + 0.15:
            k = o.name
            bur[k] += 1
            uu, vv_ = G(cen.x, cen.y)
            bex.setdefault(k, []).append((round(uu, 1), round(vv_, 1), round(zb, 2), round(zt, 2), round(g, 2), round(min(g, zt) - zb, 2)))
for k, n in bur.most_common():
    ex = bex[k]
    full = sum(1 for e in ex if e[4] >= e[3] - 0.05)
    print("BURIED", k, "faces", n, "fully_below", full, "max_depth", max(e[5] for e in ex))
    for e in ex: print("  BUR", k, *e)

# ---- coplanar overlaps across objects
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.02: continue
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
def bbox(P): return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
hits = collections.Counter(); ex = {}
for key, idx in buck.items():
    if len(idx) < 2 or len(idx) > 4000: continue
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[0] == fb[0] and fa[4] == fb[4]: continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005: continue
            A, B = bbox(proj(fa[3], fa[1])), bbox(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.02 and oy > 0.02:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                if k not in ex:
                    cen = sum(fa[3], Vector()) / len(fa[3])
                    ex[k] = (round(ox, 2), round(oy, 2), tuple(round(c, 2) for c in G(cen.x, cen.y)), round(cen.z, 2), tuple(round(c, 2) for c in fa[1]))
for k, n in hits.most_common(60): print("COPLANAR", n, k, ex[k])

# ---- lidar-only classification (same masks as verify_against_lidar.py)
deps = bpy.context.evaluated_depsgraph_get()
verts, tris = [], []
for cn, o in objs:
    ev = o.evaluated_get(deps); me = ev.to_mesh(); M = o.matrix_world
    base = len(verts); verts += [M @ v.co for v in me.vertices]
    me.calc_loop_triangles(); tris += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris)
def pir(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ins = not ins
    return ins
def segd(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
FP = ref["footprint"][0]
def dist_fp(x, y): return min(segd(x, y, FP[i], FP[(i + 1) % len(FP)]) for i in range(len(FP)))
P = np.array(ref["points"]).reshape(-1, 3)
cellpts = collections.defaultdict(list)
for x, y, z in P:
    cellpts[(int(round((x - dsm["x0"]) / dsm["cell"])), int(round((y - dsm["y0"]) / dsm["cell"])))].append(z)
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
cov_m, cov_l, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        ins = pir(x, y, FP)
        if not ins and dist_fp(x, y) > 6.0: continue
        zd, zg = dsm["z"][j * nx + i], d["z"][j * nx + i]
        hit = bvh.ray_cast(Vector((x, y, 500.0)), Vector((0, 0, -1)))
        zm = hit[0].z if hit[0] is not None else None
        if zm is not None and zm - zg > 2.0: cov_m.add((i, j))
        if zd - zg > 2.5: cov_l.add((i, j))
        info[(i, j)] = (x, y, ins, zd, zg, zm)
dil = lambda s: {(i + a, j + b) for (i, j) in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m))
print("COV model", len(cov_m), "lidar", len(cov_l), "only_lidar", len(only_l))
nbs = [(n["name"] or n["id"], n["outer"]) for n in ref["neighbors"]]
cls = collections.Counter(); rowsl = []
for k in only_l:
    x, y, ins, zd, zg, zm = info[k]
    pts = cellpts.get(k, [])
    nb = next((nm for nm, ring in nbs if pir(x, y, ring)), None)
    spread = (max(pts) - min(pts)) if pts else 0
    u, v = G(x, y)
    if nb: lab = "neighbour:" + nb
    elif not pts: lab = "nopoints(dsm only)"
    elif len(pts) >= 2 and spread > 1.5: lab = "multi-return(tree)"
    elif zd - zg < 4.0: lab = "low<4m"
    elif zd - zg > 14.0: lab = "high>14m(crown)"
    else: lab = "solid>4m"
    cls[(lab, "inside" if ins else "ring")] += 1
    rowsl.append((lab, ins, round(u, 1), round(v, 1), round(zd, 2), round(zg, 2), round(zd - zg, 2), len(pts), round(spread, 2), None if zm is None else round(zm, 2)))
for k, n in sorted(cls.items(), key=lambda t: -t[1]): print("LIDARONLY", n, *k)
for r in rowsl:
    if r[1] or r[0] in ("solid>4m", "low<4m"): print("LO", *r)
json.dump(rowsl, open(ROOT + f"/blender/reference/{SLUG}/renders/review/lidar_only.json", "w"))

# ---- raw lidar points against the model: ray-cast each raw point's xy straight down onto the model, per region in G.
H0 = 4.92
reg = {"chimney_S": lambda u, v: 5.94 < u < 6.85 and 4.76 < v < 6.0,
       "chimney_N": lambda u, v: 6.23 < u < 6.8 and 8.93 < v < 10.02,
       "dormer": lambda u, v: 2.5 < u < 4.1 and 8.0 < v < 11.7,
       "front_slope": lambda u, v: 0.2 < u < 6.6 and 7.9 < v < 12.1 and not (2.2 < u < 4.4) and not (u > 6.0 and 8.7 < v < 10.3),
       "back_rise": lambda u, v: 0.2 < u < 6.6 and 6.25 < v < 7.65,
       "flat_main": lambda u, v: 0.2 < u < 5.7 and 4.8 < v < 6.0,
       "flat_rear": lambda u, v: 0.2 < u < 5.55 and 2.35 < v < 4.6,
       "se_corner": lambda u, v: 5.85 < u < 6.7 and 2.35 < v < 4.6,
       "ell_W": lambda u, v: 0.2 < u < 2.35 and -1.7 < v < 2.05,
       "ell_E": lambda u, v: 2.65 < u < 5.15 and -1.7 < v < -0.35,
       "deck": lambda u, v: 2.65 < u < 5.15 and -0.05 < v < 2.05,
       "porch_roof": lambda u, v: 0.2 < u < 6.6 and 13.0 < v < 14.55,
       "cornice": lambda u, v: 0.2 < u < 6.6 and 12.35 < v < 12.8}
res = collections.defaultdict(list)
for x, y, z in P:
    u, v = G(x, y)
    for name, f in reg.items():
        if f(u, v):
            hit = bvh.ray_cast(Vector((x, y, 500.0)), Vector((0, 0, -1)))
            if hit[0] is not None: res[name].append(z - hit[0].z)
            break
for name in reg:
    r = np.array(res[name])
    if len(r): print("RAWFIT", name, "n", len(r), "median", round(float(np.median(r)), 3), "p5", round(float(np.percentile(r, 5)), 3), "p95", round(float(np.percentile(r, 95)), 3), "medabs", round(float(np.median(np.abs(r))), 3), "inlier(|r|<0.3)", int((np.abs(r) < 0.3).sum()), "inl_median", round(float(np.median(r[np.abs(r) < 0.3])), 3) if (np.abs(r) < 0.3).any() else None)
    else: print("RAWFIT", name, "n 0")
Pg = np.array([(*G(x, y), z) for x, y, z in P])
hh = Pg[:, 2] - H0
fw = Pg[(Pg[:, 0] > 0.3) & (Pg[:, 0] < 6.5) & (Pg[:, 1] > 11.6) & (Pg[:, 1] < 12.6) & (hh > 4.5) & (hh < 7.0)]
if len(fw): print("WALL front v p10/50/90", *np.round(np.percentile(fw[:, 1], [10, 50, 90]), 2), "n", len(fw))
ew = Pg[(Pg[:, 1] > 2.5) & (Pg[:, 1] < 12) & (Pg[:, 0] > 6.3) & (Pg[:, 0] < 7.3) & (hh > 1.5) & (hh < 7.0)]
if len(ew): print("WALL E u p10/50/90", *np.round(np.percentile(ew[:, 0], [10, 50, 90]), 2), "n", len(ew))
