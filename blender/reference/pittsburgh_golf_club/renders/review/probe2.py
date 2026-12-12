# Review probe 2 (read-only): collider top vs DEM grids round the awning door, north lower-level door, west porch stair walk.
import bpy, math, json, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SLUG, TOPN = "pittsburgh_golf_club", "PITTSBURGH_GOLF_CLUB"
d = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))["dem"]
def dem(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i = int(math.floor(fx)); j = int(math.floor(fy)); tx = fx - i; ty = fy - j
    def g(a, b):
        a = min(max(a, 0), d["nx"] - 1); b = min(max(b, 0), d["ny"] - 1); return d["z"][b * d["nx"] + a]
    return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty
top = bpy.data.collections[TOPN]
built, rep = proxies.build_all(top, SLUG)
col = [o for o in built if o.name.startswith("COLLIDER")][0]; me = col.data
tree = BVHTree.FromPolygons([col.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
deps = bpy.context.evaluated_depsgraph_get()
rv, rp, rm = [], [], []
def walkc(c):
    yield c
    for ch in c.children: yield from walkc(ch)
for c in walkc(top):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render: continue
        ev = o.evaluated_get(deps); m = ev.to_mesh(); b = len(rv)
        rv += [o.matrix_world @ v.co for v in m.vertices]; rp += [[b + i for i in p.vertices] for p in m.polygons]
        rm += [o.name for p in m.polygons]; ev.to_mesh_clear()
rt = BVHTree.FromPolygons(rv, rp)
def ctop(x, y, zs):
    h = tree.ray_cast(Vector((x, y, zs)), Vector((0, 0, -1)), 30)
    return h[0].z if h[0] else None
def rtop(x, y, zs):
    h = rt.ray_cast(Vector((x, y, zs)), Vector((0, 0, -1)), 30)
    return (round(h[0].z, 2), rm[h[2]]) if h[0] else None
def U(th):
    th = math.radians(th); return (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
def grid(name, th, x0, y0, us, vs, zs):
    eu, ev = U(th)
    print("GRID", name, "rows v (north up), cols u; each cell: collider-top-minus-DEM (.: none) / DEM")
    for v in reversed(vs):
        row = []
        for u in us:
            x = x0 + eu[0] * u + ev[0] * v; y = y0 + eu[1] * u + ev[1] * v
            t = ctop(x, y, zs); g = dem(x, y)
            row.append(f"{(t - g if t is not None and t > g - 0.05 else float('nan')):+5.2f}/{g:5.2f}" if t is not None and t > g - 0.05 else f"   . /{g:5.2f}")
        print(f"  v{v:+5.1f} " + " ".join(row))
    print("   u:   " + " ".join(f"{u:+11.1f}" for u in us))
# awning door: origin at the door, TH_W
grid("awning", -13.3, 520.51, -537.41, [-1, 0, 1, 2, 3, 4, 4.5, 5, 6], [3, 2, 1, 0, -1, -1.5, -2, -2.5, -3, -4], 49.5)
for (u, v) in ((2, 0), (4.4, 0), (2, -1.6), (2, 1.5)):
    eu, ev = U(-13.3); x = 520.51 + eu[0] * u + ev[0] * v; y = -537.41 + eu[1] * u + ev[1] * v
    print("RT awning", (u, v), rtop(x, y, 49.0))
# north lower-level door, TH_E, N side
grid("north_lower", -14.9, 555.17, -547.17, [-3, -2, -1, 0, 1, 2, 3], [5, 4, 3, 2, 1, 0.5, 0], 47.5)
for (u, v) in ((0, 1), (0, 2), (0, 3), (1, 2.5), (-1, 2.5)):
    eu, ev = U(-14.9); x = 555.17 + eu[0] * u + ev[0] * v; y = -547.17 + eu[1] * u + ev[1] * v
    print("RT north", (u, v), rtop(x, y, 46.5))
# horizontal rays at the north door from 6 m out
eu, ev = U(-14.9)
for z in (44.9, 45.5, 46.2):
    for lat in (-0.4, 0, 0.4):
        x = 555.17 + ev[0] * 6 + eu[0] * lat; y = -547.17 + ev[1] * 6 + eu[1] * lat
        h = rt.ray_cast(Vector((x, y, z)), Vector((-ev[0], -ev[1], 0)), 10)
        print("NRAY z", z, "lat", lat, (rm[h[2]], round(6 - h[3], 2)) if h[0] else None)
# west porch stair: walk from foot (545.35,-571.96) toward the landing near the door (550.07,-572.37)
def walkxy(name, a, b, step=0.05, lat=0.0):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); nrm = (-t[1], t[0])
    n = int(L / step); z = dem(*a); mr = 0; blk = None; out = []
    for k in range(n + 1):
        s = L * k / n; x = a[0] + t[0] * s + nrm[0] * lat; y = a[1] + t[1] * s + nrm[1] * lat
        tt = ctop(x, y, z + 1.8); g = dem(x, y); nz = max(g, tt if tt is not None else -99)
        if nz - z > 0.35: blk = (round(s, 2), round(z, 2), round(nz, 2)); break
        mr = max(mr, nz - z)
        if k % 10 == 0: out.append(f"{s:.1f}:{nz:.2f}")
        z = nz
    print("WALKXY", name, "lat", lat, "maxrise", round(mr, 3), "blocked", blk, "end", round(z, 2)); print("    ", " ".join(out))
eu, ev = U(-14.9)
foot = (545.35, -571.96)
for lat in (-0.3, 0, 0.3):
    walkxy("westporch_stair", (foot[0] - eu[0] * 2, foot[1] - eu[1] * 2), (550.07 - ev[0] * 0.3, -572.37 - ev[1] * 0.3), lat=lat)
grid("westporch", -14.9, 550.07, -572.37, [-6, -5, -4, -3, -2, -1, 0, 1], [-3, -2, -1.5, -1, -0.5, 0], 55.0)
# approach to awning door from the drive court (south): walk north along u=+1.5 from v=-8
eu, ev = U(-13.3)
for uu in (0.8, 1.5, 3.0):
    a = (520.51 + eu[0] * uu - ev[0] * 8, -537.41 + eu[1] * uu - ev[1] * 8); b = (520.51 + eu[0] * uu + ev[0] * 0.5, -537.41 + eu[1] * uu + ev[1] * 0.5)
    walkxy(f"awning_from_S_u{uu}", a, b)
proxies.remove(built)
