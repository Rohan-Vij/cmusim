"""Independent review audit for posvar_hall (read-only: never saves the .blend).

    blender -b blender/posvar_hall.blend --python blender/reference/posvar_hall/renders/review/audit.py -- <out.txt>
Builds the real collider (kit.proxies), walks each entrance approach and the passage on it, checks ground contact,
coplanar same-facing overlaps (z-fighting), open edges and inward normals of massing volumes.
"""
import bpy, bmesh, json, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
OUT = sys.argv[sys.argv.index("--") + 1]
LOG = []
def P(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print(s)
TH = math.radians(18.6); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def UV(x, y): return (x * C + y * S, -x * S + y * C)
ref = json.load(open(ROOT + "/blender/reference/posvar_hall/ref.json"))
d = ref["dem"]
def dem(x, y):
    fx, fy = (x - d["x0"]) / d["cell"], (y - d["y0"]) / d["cell"]
    i0, j0 = int(math.floor(fx)), int(math.floor(fy)); tx, ty = fx - i0, fy - j0
    def z(i, j):
        i = min(max(i, 0), d["nx"] - 1); j = min(max(j, 0), d["ny"] - 1); return d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
top = bpy.data.collections["POSVAR_HALL"]
def objs(c):
    o = list(c.objects)
    for ch in c.children: o += objs(ch)
    return o
ALL = [o for o in objs(top) if o.type == "MESH"]
deps = bpy.context.evaluated_depsgraph_get()

# ---------------------------------------------------------------- inventory
P("== inventory")
for o in sorted(ALL, key=lambda o: (o.users_collection[0].name, o.name)):
    me = o.data; me.calc_loop_triangles()
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    zs = [p.z for p in bb]
    P(f"{o.users_collection[0].name:28s} {o.name:24s} tris {len(me.loop_triangles):5d} z {min(zs):6.2f}..{max(zs):6.2f}"
      f" collide={o.get('cm_collide', 1)} mats={[s.material.name for s in o.material_slots if s.material]}")

# ---------------------------------------------------------------- massing: closed + outward
P("== massing volumes (open edges / signed volume)")
for o in bpy.data.collections["POSVAR_HALL_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    openE = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    vol = bm.calc_volume(signed=True)
    if openE or nonman or vol <= 0:
        P(f"  {o.name}: open {openE} nonmanifold {nonman} vol {vol:.1f}")
    bm.free()

# ---------------------------------------------------------------- z-fighting: coplanar same-facing overlaps
P("== coplanar same-facing overlaps > 0.02 m2 (z-fight candidates)")
faces = []
for o in ALL:
    mw = o.matrix_world; me = o.data
    for p in me.polygons:
        n = (mw.to_3x3() @ p.normal).normalized()
        pts = [mw @ me.vertices[i].co for i in p.vertices]
        dd = n.dot(pts[0])
        faces.append((o.name, p.index, n, dd, pts, p.area))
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
    if len(fl) < 2: continue
    n = fl[0][2]; t, b = basis(n)
    pr = [([(p.dot(t), p.dot(b)) for p in f[4]], f) for f in fl]
    for i in range(len(pr)):
        for j in range(i + 1, len(pr)):
            A, fa = pr[i]; B, fb = pr[j]
            ax0, ax1 = min(p[0] for p in A), max(p[0] for p in A); ay0, ay1 = min(p[1] for p in A), max(p[1] for p in A)
            bx0, bx1 = min(p[0] for p in B), max(p[0] for p in B); by0, by1 = min(p[1] for p in B), max(p[1] for p in B)
            x0, x1, y0, y1 = max(ax0, bx0), min(ax1, bx1), max(ay0, by0), min(ay1, by1)
            if x1 - x0 < 0.05 or y1 - y0 < 0.05: continue
            nn = 6; cnt = 0
            for ii in range(nn):
                for jj in range(nn):
                    q = (x0 + (x1 - x0) * (ii + .5) / nn, y0 + (y1 - y0) * (jj + .5) / nn)
                    if pip(q, A) and pip(q, B): cnt += 1
            area = (x1 - x0) * (y1 - y0) * cnt / nn / nn
            if area > 0.02:
                k2 = tuple(sorted((fa[0], fb[0])))
                h = hits.setdefault(k2, [0, 0.0, None]); h[0] += 1; h[1] += area
                if h[2] is None or area > h[2][0]:
                    c = sum(fa[4], Vector()) / len(fa[4]); h[2] = (area, tuple(round(v, 2) for v in c), tuple(round(v, 2) for v in n))
for k2, (cnt, area, ex) in sorted(hits.items(), key=lambda kv: -kv[1][1]):
    cx, cy, cz = ex[1]; u, v = UV(cx, cy)
    P(f"  {k2[0]} x {k2[1]}: {cnt} face pairs, {area:.2f} m2; largest {ex[0]:.2f} m2 at world {ex[1]} (u {u:.1f}, v {v:.1f}) n {ex[2]}")

# ---------------------------------------------------------------- collider
built, report = proxies.build_all(top, "posvar_hall")
col = next(o for o in built if o.name.startswith("COLLIDER"))
bm = bmesh.new(); bm.from_mesh(col.data); bm.transform(col.matrix_world)
bvh = BVHTree.FromBMesh(bm)
P("== collider", json.dumps({k: {kk: vv for kk, vv in v.items() if not isinstance(vv, dict)} for k, v in report.items()}))
def surf(x, y, zmax):
    """highest collider surface below zmax at (x, y), else the DEM."""
    g = dem(x, y)
    h = bvh.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), 200)
    if h[0] is not None and h[0].z > g - 0.05:
        return h[0].z, "col"
    return g, "dem"
def wall_hit(p0, p1, z):
    dv = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)); L = dv.length
    h = bvh.ray_cast(Vector((p0[0], p0[1], z)), dv.normalized(), L)
    return h
def walk(name, a, b, step=0.1, headroom=1.7):
    """Follow the walk from a to b (u, v): track the standing height; report risers and the stop."""
    (ua, va), (ub, vb) = a, b
    L = math.hypot(ub - ua, vb - va); n = int(L / step)
    x0, y0 = W(ua, va); z = surf(x0, y0, dem(x0, y0) + 1.0)[0]
    maxr, stop, prof = 0.0, None, []
    for i in range(1, n + 1):
        u = ua + (ub - ua) * i / n; v = va + (vb - va) * i / n; x, y = W(u, v)
        zn, src = surf(x, y, z + 0.6)        # what a 0.6 m step-up probe lands on
        rise = zn - z
        # body test: a wall between knee and head
        px, py = W(ua + (ub - ua) * (i - 1) / n, va + (vb - va) * (i - 1) / n)
        blk = None
        for zz in (z + 0.36, z + 1.0, z + 1.6):
            h = wall_hit((px, py), (x, y), zz)
            if h[0] is not None: blk = round(zz - z, 2); break
        if blk is not None:
            stop = (round(u, 2), round(v, 2), round(z, 2), f"blocked at +{blk}"); break
        if rise > 0.35:
            stop = (round(u, 2), round(v, 2), round(z, 2), f"riser {rise:.2f}"); break
        maxr = max(maxr, rise); z = zn
        if i % max(1, n // 12) == 0: prof.append((round(u, 1), round(v, 1), round(z, 2), src))
    P(f"  {name}: max riser {maxr:.2f}, stop {stop}, final z {z:.2f}; profile {prof}")
    return stop
P("== entrance walks after fixes (u, v)")
walk("east Schenley Dr", (-715.0, -126.0), (-738.0, -126.0))
walk("east, off-axis v -131", (-715.0, -131.0), (-738.0, -131.0))
for k, uc in ((1, -802.3), (2, -783.9), (3, -763.8)):
    walk(f"pavilion {k}", (uc, -80.0), (uc, -92.5))
walk("west Bouquet St (new doors v -118.35)", (-885.0, -118.35), (-869.2, -118.35))
walk("west Bouquet St at the stair base v -124", (-885.0, -124.0), (-865.0, -124.0))
walk("passage door", (-856.6, -89.0), (-856.6, -93.9))
walk("passage through (v -77)", (-895.0, -77.0), (-825.0, -77.0))
walk("passage through (v -83)", (-895.0, -83.0), (-825.0, -83.0))
walk("south from v -165, u -780", (-780.0, -165.0), (-780.0, -140.0))
walk("south from v -165, u -760", (-760.0, -165.0), (-760.0, -140.0))
walk("SW block south from v -170, u -835", (-835.0, -170.0), (-835.0, -150.0))
walk("SW loggia from Bouquet St v -157", (-885.0, -157.0), (-855.0, -157.0))
walk("SW loggia from the south u -864.5", (-864.5, -172.0), (-864.5, -145.0))
walk("SW block west face v -140", (-890.0, -140.0), (-860.0, -140.0))
walk("north wall test u -820 (low block)", (-820.0, -80.0), (-820.0, -105.0))
walk("NW lobby u -838", (-838.0, -85.0), (-838.0, -105.0))
walk("NE corner path", (-720.0, -95.0), (-760.0, -95.0))

# door detail vs landing
P("== doors: bottom of door frames vs landing top vs DEM")
for o in ALL:
    if "Doors" not in o.name: continue
    zs = [ (o.matrix_world @ v.co) for v in o.data.vertices]
    zb = min(p.z for p in zs); c = sum(zs, Vector()) / len(zs); u, v = UV(c.x, c.y)
    land = surf(c.x, c.y, zb + 0.5)
    P(f"  {o.name}: door bottom {zb:.2f} at (u {u:.1f}, v {v:.1f}); surface under {land[0]:.2f} ({land[1]}); DEM {dem(c.x, c.y):.2f}")

# ---------------------------------------------------------------- ground contact: lowest vertex vs DEM per object
P("== ground contact (objects whose bottom edge is above grade somewhere)")
for o in ALL:
    mw = o.matrix_world; me = o.data
    zmin = min((mw @ v.co).z for v in me.vertices)
    worst = 0; wp = None
    for v in me.vertices:
        p = mw @ v.co
        if abs(p.z - zmin) < 0.02:
            g = dem(p.x, p.y)
            if p.z - g > worst: worst, wp = p.z - g, p
    if worst > 0.1 and zmin < 8:
        u, vv = UV(wp.x, wp.y)
        P(f"  {o.name}: bottom {zmin:.2f} is {worst:.2f} m above the DEM at (u {u:.1f}, v {vv:.1f})")
proxies.remove(built)
open(OUT, "w").write("\n".join(LOG))
