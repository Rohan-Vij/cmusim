# Review probe for pittsburgh_golf_club (read-only: never saves the .blend).
#   blender -b blender/pittsburgh_golf_club.blend --python blender/reference/pittsburgh_golf_club/renders/review/probe.py
import bpy, math, json, sys, collections
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies, common
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SLUG, TOPN = "pittsburgh_golf_club", "PITTSBURGH_GOLF_CLUB"
REFD = ROOT + "/blender/reference/" + SLUG
ref = json.load(open(REFD + "/ref.json")); d = ref["dem"]
def dem(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i = int(math.floor(fx)); j = int(math.floor(fy)); tx = fx - i; ty = fy - j
    def g(a, b):
        a = min(max(a, 0), d["nx"] - 1); b = min(max(b, 0), d["ny"] - 1); return d["z"][b * d["nx"] + a]
    return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty
THW, THE = math.radians(-13.3), math.radians(-14.9)
def UV(x, y, th): return (x * math.cos(th) + y * math.sin(th), -x * math.sin(th) + y * math.cos(th))
top = bpy.data.collections[TOPN]
def walkc(c):
    yield c
    for ch in c.children: yield from walkc(ch)
objs = [(c.name, o) for c in walkc(top) for o in c.objects if o.type == "MESH" and not o.hide_render]
print("NOBJ", len(objs))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "users", m.users, tuple(round(v, 3) for v in m.diffuse_color))
for cn, o in objs:
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    if not vs: print("EMPTY", o.name); continue
    mats = sorted({me.materials[p.material_index].name for p in me.polygons if me.materials})
    tri = sum(len(p.vertices) - 2 for p in me.polygons)
    props = {k: o[k] for k in o.keys() if not k.startswith("_")}
    print(f"OBJ {o.name:34s} {cn.replace(TOPN+'_',''):18s} tris={tri:6d} x[{min(v.x for v in vs):.2f},{max(v.x for v in vs):.2f}] y[{min(v.y for v in vs):.2f},{max(v.y for v in vs):.2f}] z[{min(v.z for v in vs):.2f},{max(v.z for v in vs):.2f}] {mats} {props}")
    bad = sum(1 for p in me.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# render-mesh BVH with material per face
deps = bpy.context.evaluated_depsgraph_get()
rv, rp, rm = [], [], []
for cn, o in objs:
    ev = o.evaluated_get(deps); m = ev.to_mesh(); b = len(rv)
    rv += [o.matrix_world @ v.co for v in m.vertices]; rp += [[b + i for i in p.vertices] for p in m.polygons]
    rm += [(o.name, m.materials[p.material_index].name if m.materials else "") for p in m.polygons]
    ev.to_mesh_clear()
rt = BVHTree.FromPolygons(rv, rp)

# collider in memory
built, rep = proxies.build_all(top, SLUG)
col = [o for o in built if o.name.startswith("COLLIDER")][0]
me = col.data
tree = BVHTree.FromPolygons([col.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
print("collider tris", rep["COLLIDER_" + TOPN]["tris"])
def ctop(x, y, zs):
    h = tree.ray_cast(Vector((x, y, zs)), Vector((0, 0, -1)), 30)
    return h[0].z if h[0] else None

ent = json.load(open(REFD + "/src/_entrances.json"))
def normal(face):
    obj, side = face.split("/")
    th = THE if obj.startswith("M_CH") else THW
    eu = (math.cos(th), math.sin(th)); ev_ = (-math.sin(th), math.cos(th))
    m = {"E": eu, "W": (-eu[0], -eu[1]), "N": ev_, "S": (-ev_[0], -ev_[1])}
    if side == "NE":
        a = (eu[0] + ev_[0], eu[1] + ev_[1]); L = math.hypot(*a); return (a[0] / L, a[1] / L)
    return m[side]
def walk(name, x0, y0, n, lat, w0=6.0, w1=-0.8, step=0.05):
    t = (-n[1], n[0]); N = int(abs(w1 - w0) / step)
    P = lambda w: (x0 + n[0] * w + t[0] * lat, y0 + n[1] * w + t[1] * lat)
    x, y = P(w0); z = dem(x, y); maxrise = 0; blocked = None; out = []
    for k in range(N + 1):
        w = w0 + (w1 - w0) * k / N; x, y = P(w)
        tt = ctop(x, y, z + 1.8); g = dem(x, y); nz = max(g, tt if tt is not None else -99)
        if nz - z > 0.35: blocked = (round(w, 2), round(z, 2), round(nz, 2)); break
        maxrise = max(maxrise, nz - z)
        if k % 10 == 0: out.append(f"{w:.1f}:{nz:.2f}{'c' if tt is not None and tt >= g else 'g'}")
        z = nz
    print("WALK", name, f"lat={lat:+.1f}", "maxrise", round(maxrise, 3), "blocked", blocked, "end z", round(z, 2))
    print("    ", " ".join(out))
    return blocked
for k, e in ent.items():
    x, y = e["world"]; n = normal(e["face"])
    print("ENT", k, e["face"], "sill", e["sill"], "DEM at 0/1/2/4 m", [round(dem(x + n[0] * w, y + n[1] * w), 2) for w in (0, 1, 2, 4)])
    for lat in (-0.4, 0.0, 0.4):
        walk(k, x, y, n, lat)
    for z in (e["sill"] + 0.3, e["sill"] + 1.0):
        hx, hy = x + n[0] * 3, y + n[1] * 3
        h = tree.ray_cast(Vector((hx, hy, z)), Vector((-n[0], -n[1], 0)), 10)
        hr = rt.ray_cast(Vector((hx, hy, z)), Vector((-n[0], -n[1], 0)), 10)
        print("  DOORRAY z", round(z, 2), "collider stops at w", round(3 - h[3], 3) if h[0] else None,
              "| render hits", (rm[hr[2]], round(3 - hr[3], 3)) if hr[0] else None)
    if "stair" in e:
        fx, fy = e["stair"]["foot_world"]
        print("  STAIR foot DEM", round(dem(fx, fy), 2), "foot_grade", e["stair"]["foot_grade"])

# base gaps along every massing ring edge (outer only: skip when 1.5 m out is inside another ring)
plan = json.load(open(REFD + "/src/_plan.json"))
def pir(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ins = not ins
    return ins
tot = 0
for nm, ring in plan.items():
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    for i in range(len(ring)):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(bx - ax, by - ay)
        if L < 0.6: continue
        tx, ty = (bx - ax) / L, (by - ay) / L; nx, ny = ty, -tx
        mx, my = (ax + bx) / 2, (ay + by) / 2
        if (mx - cx) * nx + (my - cy) * ny < 0: nx, ny = -nx, -ny
        gaps = []; s = 0.3
        while s < L - 0.3:
            px, py = ax + tx * s, ay + ty * s
            ox, oy = px + nx * 1.5, py + ny * 1.5
            if any(pir(ox, oy, r) for k2, r in plan.items() if k2 != nm): s += 1.0; continue
            g = dem(px, py)
            h = rt.ray_cast(Vector((ox, oy, g + 0.05)), Vector((-nx, -ny, 0)), 2.2)
            if h[0] is None: gaps.append((round(px, 1), round(py, 1), round(g, 2)))
            s += 1.0
        if gaps: tot += len(gaps); print("BASEGAP", nm, "edge", i, "len", round(L, 1), len(gaps), gaps[:8])
print("BASEGAP total", tot)

# glass faces whose bottom is below grade 0.6 m out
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
        g = dem(cen.x + n.x * 0.6, cen.y + n.y * 0.6)
        if g > zb + 0.10:
            bur[o.name] += 1; bex.setdefault(o.name, []).append((round(cen.x, 1), round(cen.y, 1), round(zb, 2), round(zt, 2), round(g, 2)))
for k, n in bur.most_common():
    print("BURIEDGLASS", k, n)
    for e in bex[k][:12]: print("   ", e)

# inward-facing glass: ray from glass centre along normal should not hit own building within 0.05..0.3 (skip)
# coplanar overlaps across different objects/materials
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.02: continue
        n = (R @ p.normal).normalized(); pts = [M @ me.vertices[i].co for i in p.vertices]
        faces.append((o.name, n, n.dot(pts[0]), pts, me.materials[p.material_index].name if me.materials else "?"))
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
            if fa[4] == fb[4]: continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005: continue
            A, B = bbox(proj(fa[3], fa[1])), bbox(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.05 and oy > 0.05:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                if k not in ex:
                    cen = sum(fa[3], Vector()) / len(fa[3])
                    ex[k] = (round(ox, 2), round(oy, 2), tuple(round(c, 2) for c in cen), tuple(round(c, 2) for c in fa[1]))
for k, n in hits.most_common(40): print("COPLANAR", n, k, ex[k])

# what is at the worst verify cells (top of render mesh)
for (x, y) in ((583, -567), (590, -571), (553, -551), (513, -510), (532, -520), (560, -556), (548, -563), (555, -544), (535, -511), (548, -573)):
    h = rt.ray_cast(Vector((x, y, 90)), Vector((0, 0, -1)), 80)
    print("CELL", (x, y), "top", (round(h[0].z, 2), rm[h[2]]) if h[0] else None, "dem", round(dem(x, y), 2))
proxies.remove(built)
