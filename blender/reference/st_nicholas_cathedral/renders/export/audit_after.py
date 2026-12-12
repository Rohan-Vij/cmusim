"""Export-pass re-audit (copy of renders/review/audit.py) for st_nicholas_cathedral (read-only: never saves the .blend). Adapted from the First Baptist review.

    blender -b blender/st_nicholas_cathedral.blend --python blender/reference/st_nicholas_cathedral/renders/review/audit.py
"""
import bpy, bmesh, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOPN = "st_nicholas_cathedral", "ST_NICHOLAS_CATHEDRAL"
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]; dsm = ref["dsm"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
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
json.dump(rowsl, open(ROOT + f"/blender/reference/{SLUG}/renders/export/lidar_only_after.json", "w"))

# ---- PAA additions: sign, materials per object, collider objects, walk profiles to each door
for cn, o in objs:
    if o.name.startswith("SIGN_"):
        print("SIGN", o.name, repr(o.get("text")), "tris", sum(len(p.vertices) - 2 for p in o.data.polygons), "coll", cn)
col_objs = [(cn, o) for cn, o in objs if "_DETAIL" not in cn and o.get("cm_collide", 1) != 0 and not o.name.startswith("SIGN_")]
print("COLLIDER_SOURCES", len(col_objs), sorted(o.name for cn, o in col_objs))
cv, ct = [], []
for cn, o in col_objs:
    me = o.data; M = o.matrix_world; base = len(cv)
    cv += [M @ v.co for v in me.vertices]; me.calc_loop_triangles(); ct += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
cbvh = BVHTree.FromPolygons(cv, ct)
vis_bvh = bvh
def profile(name, u0, v0, u1, v1, n=60):
    """top surface (collider sources, and all visual) along a straight walk line in G, plus DEM"""
    print("WALK", name)
    last = None
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t; x, y = W(u, v)
        hc = cbvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        hv = vis_bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
        zc = None if hc[0] is None else round(hc[0].z, 3); zv = None if hv[0] is None else round(hv[0].z, 3)
        jump = None if (zc is None or last is None) else round(zc - last, 3)
        print("  P", round(u, 2), round(v, 2), "dem", round(gz(x, y), 3), "coll", zc, "vis", zv, "dz", jump)
        last = zc
# ---- St Paul additions: the real collider (kit/proxies.build_all, in memory), walk profiles, hole probe
import sys
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies as PX
built, rep = PX.build_all(top, SLUG)
print("PROXIES", json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("tris", "smallObjects", "walkZoneM", "walkZoneTris", "upperTris")} for k, v in rep.items()}))
col = next(o for o in built if o.name.startswith("COLLIDER_"))
me = col.data; M = col.matrix_world; me.calc_loop_triangles()
cv = [M @ v.co for v in me.vertices]; ct = [tuple(t.vertices) for t in me.loop_triangles]
cbvh = BVHTree.FromPolygons(cv, ct)
terr = bpy.data.objects.get("REF_terrain")
tv, tt = [], []
if terr:
    tm = terr.data; tm.calc_loop_triangles(); TM = terr.matrix_world
    tv = [TM @ v.co for v in tm.vertices]; tt = [tuple(t.vertices) for t in tm.loop_triangles]
tbvh = BVHTree.FromPolygons(tv, tt) if tv else None
def top_at(bv, x, y, zmax):
    h = bv.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)))
    return None if h[0] is None else h[0].z
def walkprof(name, u0, v0, u1, v1, n=80, zcap=13.5):
    """highest walkable surface (collider or terrain) under a 2 m headroom cap, along a line"""
    print("WALK", name)
    last = None; maxstep = 0; worst = None
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t; x, y = W(u, v)
        zc = top_at(cbvh, x, y, zcap); zt = top_at(tbvh, x, y, zcap) if tbvh else gz(x, y)
        zs = max([z for z in (zc, zt) if z is not None], default=None)
        # headroom: is there collider just above this floor within 1.8 m (a wall)?
        wall = None
        if zs is not None:
            hu = cbvh.ray_cast(Vector((x, y, zs + 0.05)), Vector((0, 0, 1)), 1.8)
            wall = None if hu[0] is None else round(hu[0].z - zs, 2)
        dz = None if (zs is None or last is None) else zs - last
        if dz is not None and abs(dz) > maxstep: maxstep = abs(dz); worst = (round(u, 2), round(v, 2), round(dz, 3))
        print("  P", round(u, 2), round(v, 2), "terr", None if zt is None else round(zt, 3), "coll", None if zc is None else round(zc, 3),
              "floor", None if zs is None else round(zs, 3), "dz", None if dz is None else round(dz, 3), "overhead", wall)
        last = zs
    print("WALKMAX", name, round(maxstep, 3), worst)
# ---- St Nicholas: walk profiles to every door (plan u,v in the NOTES frame, TH 5.0; doors per NOTES "Entrances")
walkprof("portico_axis", -406.0, -22.65, -394.0, -22.65, 120, zcap=9.5)
walkprof("portico_v-22.0", -406.0, -22.0, -394.0, -22.0, 120, zcap=9.5)
walkprof("portico_v-23.4", -406.0, -23.4, -394.0, -23.4, 120, zcap=9.5)
walkprof("portico_outer_s", -406.0, -29.65, -394.0, -29.65, 120, zcap=9.5)
walkprof("portico_outer_n", -406.0, -15.65, -394.0, -15.65, 120, zcap=9.5)
walkprof("portico_lowtreads_s", -406.0, -32.5, -398.0, -32.5, 80, zcap=9.5)
walkprof("glass_419", -402.0, -7.4, -392.0, -7.4, 100, zcap=8.5)
walkprof("glass_419_v-9", -402.0, -9.0, -392.0, -9.0, 100, zcap=8.5)
walkprof("glass_419_v-5", -402.0, -5.0, -392.0, -5.0, 100, zcap=8.5)
walkprof("glass_419_v-10", -402.0, -10.0, -392.0, -10.0, 100, zcap=8.5)
walkprof("forbes_sidedoor", -390.6, -42.0, -390.6, -33.8, 80, zcap=7.0)
walkprof("wing_arch_door", -366.8, -42.0, -366.8, -33.6, 80, zcap=6.8)
walkprof("plank_door_w", -362.6, -42.0, -362.6, -33.6, 80, zcap=6.0)
walkprof("plank_door_e", -359.7, -42.0, -359.7, -33.6, 80, zcap=6.0)
walkprof("rear_service", -350.0, -3.8, -359.6, -3.8, 80, zcap=7.5)
walkprof("hall_north", -381.3, 42.0, -381.3, 33.3, 80, zcap=8.7)
walkprof("hall_east", -350.0, 28.2, -359.6, 28.2, 80, zcap=8.5)
walkprof("dithridge_walk_along", -403.0, -40.0, -403.0, 6.0, 120, zcap=9.0)
CU, CV = -378.0, -5.0
holes = []
for zi in range(0, 24):
    z = 4.5 + zi * 0.85
    for hk in range(72):
        a = math.radians(hk * 5); u0, v0 = CU + 80 * math.cos(a), CV + 80 * math.sin(a)
        x0, y0 = W(u0, v0); xc, yc = W(CU, CV)
        dvec = Vector((xc - x0, yc - y0, 0)).normalized()
        hv = bvh.ray_cast(Vector((x0, y0, z)), dvec, 200); hc = cbvh.ray_cast(Vector((x0, y0, z)), dvec, 200)
        if hv[0] is None: continue
        if hc[0] is None or hc[3] - hv[3] > 1.5:
            holes.append((hk * 5, round(z, 1), round(hv[3], 1), None if hc[0] is None else round(hc[3], 1), tuple(round(c, 1) for c in G(hv[0].x, hv[0].y))))
print("HOLES", len(holes))
for h in holes[:120]: print("  HOLE", *h)
PX.remove(built)
