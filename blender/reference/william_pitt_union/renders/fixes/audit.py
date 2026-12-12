"""Independent review audit for william_pitt_union (read-only: never saves the .blend).

    blender -b blender/william_pitt_union.blend --python blender/reference/william_pitt_union/renders/review/audit.py -- <out.txt>
Inventory, massing closure, coplanar same-facing overlaps, glass-over-opaque gaps, the real collider (kit.proxies) with
walk profiles to every door, ground contact, and a horizontal see-through probe. Frame L per NOTES.md.
"""
import bpy, bmesh, json, math, sys, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
OUT = sys.argv[sys.argv.index("--") + 1]
LOG = []
def P(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print(s)
OX, OY, TH = -790.0, -180.0, math.radians(43.55); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def UV(x, y):
    dx, dy = x - OX, y - OY; return (dx * C + dy * S, -dx * S + dy * C)
d = json.load(open(ROOT + "/blender/reference/william_pitt_union/ref.json"))["dem"]
def dem(x, y):
    fx, fy = (x - d["x0"]) / d["cell"], (y - d["y0"]) / d["cell"]
    i0, j0 = int(math.floor(fx)), int(math.floor(fy)); tx, ty = fx - i0, fy - j0
    def z(i, j):
        i = min(max(i, 0), d["nx"] - 1); j = min(max(j, 0), d["ny"] - 1); return d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
TOPN = "WILLIAM_PITT_UNION"
top = bpy.data.collections[TOPN]
def objs(c):
    o = list(c.objects)
    for ch in c.children: o += objs(ch)
    return o
ALL = [o for o in objs(top) if o.type == "MESH" and not o.hide_render]

P("== inventory")
for o in sorted(ALL, key=lambda o: (o.users_collection[0].name, o.name)):
    me = o.data; me.calc_loop_triangles()
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    zs = [p.z for p in bb]
    P(f"{o.users_collection[0].name:34s} {o.name:26s} tris {len(me.loop_triangles):5d} z {min(zs):6.2f}..{max(zs):6.2f}"
      f" collide={o.get('cm_collide', 1)} uv={len(me.uv_layers)} mats={[s.material.name for s in o.material_slots if s.material]}")

P("== massing volumes (open edges / nonmanifold / signed volume)")
for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    openE = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    vol = bm.calc_volume(signed=True)
    P(f"  {o.name:20s} open {openE} nonmanifold {nonman} vol {vol:9.1f} z_base {o.get('z_base')} z_top {o.get('z_top')}")
    bm.free()

P("== degenerate faces")
for o in ALL:
    n = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if n: P(f"  {o.name}: {n} faces < 1e-6 m2")

# ---------------------------------------------------------------- coplanar same-facing overlaps
P("== coplanar same-facing overlaps > 0.05 m2 (z-fight candidates)")
faces = []
for o in ALL:
    mw = o.matrix_world; me = o.data; R = mw.to_3x3()
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        pts = [mw @ me.vertices[i].co for i in p.vertices]
        mn = me.materials[p.material_index].name if me.materials else ""
        faces.append((o.name, p.index, n, n.dot(pts[0]), pts, mn))
buckets = {}
for f in faces:
    n = f[2]; key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(f[3] / 0.004))
    buckets.setdefault(key, []).append(f)
def basis(n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t = n.cross(a).normalized(); return t, n.cross(t)
def pip(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: c = not c
    return c
hits = {}
for key, fl in buckets.items():
    if len(fl) < 2 or len(fl) > 4000: continue
    n = fl[0][2]; t, b = basis(n)
    pr = [([(p.dot(t), p.dot(b)) for p in f[4]], f) for f in fl]
    for i in range(len(pr)):
        A, fa = pr[i]
        ax0, ax1 = min(p[0] for p in A), max(p[0] for p in A); ay0, ay1 = min(p[1] for p in A), max(p[1] for p in A)
        for j in range(i + 1, len(pr)):
            B, fb = pr[j]
            if fa[0] == fb[0] and fa[5] == fb[5]: continue
            bx0, bx1 = min(p[0] for p in B), max(p[0] for p in B); by0, by1 = min(p[1] for p in B), max(p[1] for p in B)
            x0, x1, y0, y1 = max(ax0, bx0), min(ax1, bx1), max(ay0, by0), min(ay1, by1)
            if x1 - x0 < 0.05 or y1 - y0 < 0.05: continue
            nn = 6; cnt = 0
            for ii in range(nn):
                for jj in range(nn):
                    q = (x0 + (x1 - x0) * (ii + .5) / nn, y0 + (y1 - y0) * (jj + .5) / nn)
                    if pip(q, A) and pip(q, B): cnt += 1
            area = (x1 - x0) * (y1 - y0) * cnt / nn / nn
            if area > 0.05:
                k2 = (fa[0], fa[5], fb[0], fb[5]) if fa[0] <= fb[0] else (fb[0], fb[5], fa[0], fa[5])
                h = hits.setdefault(k2, [0, 0.0, None]); h[0] += 1; h[1] += area
                if h[2] is None or area > h[2][0]:
                    c = sum(fa[4], Vector()) / len(fa[4]); h[2] = (area, tuple(round(v, 2) for v in c), tuple(round(v, 2) for v in n))
for k2, (cnt, area, ex) in sorted(hits.items(), key=lambda kv: -kv[1][1])[:60]:
    cx, cy, cz = ex[1]; u, v = UV(cx, cy)
    P(f"  {k2[0]}[{k2[1]}] x {k2[2]}[{k2[3]}]: {cnt} pairs, {area:.2f} m2; largest {ex[0]:.2f} at z {cz} (u {u:.1f}, v {v:.1f}) n {ex[2]}")

# ---------------------------------------------------------------- glass over opaque
P("== glass faces with an opaque face 0.005..0.10 m behind (z-fight at distance)")
ov, ot, owner = [], [], []
glass = []
for o in ALL:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials else ""
        pts = [M @ me.vertices[i].co for i in p.vertices]
        if "Glass" in mn:
            glass.append((o.name, mn, (R @ p.normal).normalized(), sum(pts, Vector()) / len(pts), p.area))
        else:
            b0 = len(ov); ov += pts
            for k in range(1, len(pts) - 1): ot.append((b0, b0 + k, b0 + k + 1)); owner.append((o.name, mn))
obvh = BVHTree.FromPolygons(ov, ot)
gaps = collections.Counter(); by = collections.Counter(); area_tot = 0.0; nfaces = 0; rows = []
for on, mn, n, c, a in glass:
    hb = obvh.ray_cast(c + n * 0.001, -n, 2.0)
    if hb[0] is None: continue
    dd = hb[3] - 0.001
    if 0.005 <= dd < 0.10:
        gaps[round(dd, 3)] += 1; by[(mn, owner[hb[2]][0].split("_")[0] + "_" + owner[hb[2]][0].split("_")[1] if "_" in owner[hb[2]][0] else owner[hb[2]][0], owner[hb[2]][1])] += a
        area_tot += a; nfaces += 1
        u, v = UV(c.x, c.y)
        rows.append((round(a, 1), on, mn, round(u, 1), round(v, 1), round(c.z, 1), round(dd, 3), owner[hb[2]][0]))
P(f"  {nfaces} glass faces, {area_tot:.0f} m2; gaps {sorted(gaps.items())[:12]}")
for k, v in by.most_common(15): P("  BEHIND", k, round(v, 1))
rows.sort(reverse=True)
for r in rows[:12]: P("  BIG", *r)
P(f"  total glass faces {len(glass)}, area {sum(g[4] for g in glass):.0f} m2")
for dist in (100, 150, 200, 300):
    P(f"  depth step at {dist} m (near 0.1, 24-bit): {dist * dist / (0.1 * 2 ** 24):.3f} m")

# ---------------------------------------------------------------- collider
built, report = proxies.build_all(top, "william_pitt_union")
col = next(o for o in built if o.name.startswith("COLLIDER"))
shd = next(o for o in built if o.name.startswith("SHADOW"))
bm = bmesh.new(); bm.from_mesh(col.data); bm.transform(col.matrix_world)
bvh = BVHTree.FromBMesh(bm)
P("== collider", json.dumps({k: {kk: vv for kk, vv in v.items() if not isinstance(vv, (dict, list))} for k, v in report.items()}))
def surf(x, y, zmax):
    g = dem(x, y)
    h = bvh.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), 200)
    if h[0] is not None and h[0].z > g - 0.05:
        return h[0].z, "col"
    return g, "dem"
def wall_hit(p0, p1, z):
    dv = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)); L = dv.length
    return bvh.ray_cast(Vector((p0[0], p0[1], z)), dv.normalized(), L)
def walk(name, a, b, step=0.1):
    (ua, va), (ub, vb) = a, b
    L = math.hypot(ub - ua, vb - va); n = int(L / step)
    x0, y0 = W(ua, va); z = surf(x0, y0, dem(x0, y0) + 1.0)[0]
    maxr, stop, prof = 0.0, None, []
    risers = []
    for i in range(1, n + 1):
        u = ua + (ub - ua) * i / n; v = va + (vb - va) * i / n; x, y = W(u, v)
        zn, src = surf(x, y, z + 0.6)
        rise = zn - z
        px, py = W(ua + (ub - ua) * (i - 1) / n, va + (vb - va) * (i - 1) / n)
        blk = None
        for zz in (z + 0.36, z + 1.0, z + 1.6):
            h = wall_hit((px, py), (x, y), zz)
            if h[0] is not None: blk = round(zz - z, 2); break
        if blk is not None:
            stop = (round(u, 2), round(v, 2), round(z, 2), f"blocked at +{blk}"); break
        if rise > 0.35:
            stop = (round(u, 2), round(v, 2), round(z, 2), f"riser {rise:.2f}"); break
        if rise > 0.04: risers.append(round(rise, 2))
        maxr = max(maxr, rise); z = zn
        if i % max(1, n // 10) == 0: prof.append((round(u, 1), round(v, 1), round(z, 2), src))
    P(f"  {name}: max riser {maxr:.2f}, risers {risers}, stop {stop}, final z {z:.2f}; profile {prof}")
P("== entrance walks (u, v)")
for uc in (6.13, 11.20, 16.27):
    walk(f"portico door u {uc}", (uc, 46.0), (uc, 32.2))
walk("portico outer bay u 4.8", (4.8, 46.0), (4.8, 32.2))
walk("portico from the side (v 34.5, from u -2)", (-2.0, 34.5), (10.0, 34.5))
walk("portico from the side (v 34.5, from u 26)", (26.0, 34.5), (12.0, 34.5))
walk("Bigelow porch centre v 5.7", (54.0, 5.7), (39.25, 5.7))
walk("Bigelow porch v 3.0", (54.0, 3.0), (39.25, 3.0))
walk("Bigelow porch off steps v 12", (54.0, 12.0), (39.25, 12.0))
walk("Forbes entrance u 12.95", (12.95, -36.0), (12.95, -25.6))
walk("Forbes entrance u 9.0", (9.0, -36.0), (9.0, -25.6))
walk("west door v -0.5", (-58.0, -0.5), (-41.9, -0.5))
walk("west door v 0.3", (-58.0, 0.3), (-41.9, 0.3))
walk("west door v 1.2 (moved)", (-58.0, 1.2), (-41.9, 1.2))
walk("service door (u -46.0, from v 8)", (-46.0, 8.0), (-46.0, -0.5))
walk("SE terrace approach u -5", (-5.0, -36.0), (-5.0, -21.0))
walk("SE terrace approach v -23 from u -20", (-20.0, -23.0), (2.0, -23.0))
walk("NE slab wall above wing (v 25, from u 40)", (40.0, 25.0), (24.0, 25.0))
walk("NE terrace S (v -15 from u 40)", (40.0, -15.0), (24.0, -15.0))
walk("light well from SE (u 6, v -40)", (6.0, -40.0), (6.0, -3.0))

P("== door glass bottoms vs the collider surface in front")
for o in ALL:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials else ""
        if "Glass" not in mn: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.2 or zt - zb < 2.4 or zb > 10.0: continue
        c = sum(pts, Vector()) / len(pts)
        f = c + n * 0.6
        land = surf(f.x, f.y, zb + 0.5)
        u, v = UV(c.x, c.y)
        if abs(land[0] - zb) > 0.12:
            P(f"  {o.name} {mn} glass {zb:.2f}..{zt:.2f} at (u {u:.1f}, v {v:.1f}); 0.6 m out: {land[0]:.2f} ({land[1]}) DEM {dem(f.x, f.y):.2f}")

# ---------------------------------------------------------------- ground contact
P("== ground contact (bottom > 0.1 m above the DEM; objects reaching below 10 m)")
for o in ALL:
    mw = o.matrix_world; me = o.data
    zmin = min((mw @ v.co).z for v in me.vertices)
    if zmin > 10: continue
    worst = 0; wp = None
    for v in me.vertices:
        p = mw @ v.co
        if abs(p.z - zmin) < 0.02:
            g = dem(p.x, p.y)
            if p.z - g > worst: worst, wp = p.z - g, p
    if worst > 0.1:
        u, vv = UV(wp.x, wp.y)
        P(f"  {o.name}: bottom {zmin:.2f} is {worst:.2f} m above the DEM at (u {u:.1f}, v {vv:.1f})")

# ---------------------------------------------------------------- see-through probe on the visual model (backface culled)
P("== see-through probe: horizontal rays at the building that cross the footprint without a front-facing hit")
vv, vt = [], []
for o in ALL:
    me = o.data; M = o.matrix_world
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        b0 = len(vv); vv += pts
        for k in range(1, len(pts) - 1): vt.append((b0, b0 + k, b0 + k + 1))
vbvh = BVHTree.FromPolygons(vv, vt)
cx, cy = W(0.0, 6.0)
nthru = 0
for hd in range(0, 360, 5):
    dvec = Vector((math.sin(math.radians(hd)), math.cos(math.radians(hd)), 0))
    for zz in [8 + 2 * k for k in range(19)]:
        for off in (-20, -10, 0, 10, 20):
            perp = Vector((dvec.y, -dvec.x, 0))
            o0 = Vector((cx, cy, zz)) - dvec * 90 + perp * off
            h = vbvh.ray_cast(o0, dvec, 180)
            if h[0] is None: continue
            if h[1].dot(dvec) > 0:   # first hit is a back face: we see through
                u, v = UV(h[0].x, h[0].y); nthru += 1
                if nthru < 40: P(f"  hdg {hd} z {zz} off {off}: first hit back face at (u {u:.1f}, v {v:.1f}, z {h[0].z:.1f})")
P(f"  back-face first hits: {nthru}")

proxies.remove(built)
open(OUT, "w").write("\n".join(LOG))
