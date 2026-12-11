"""Raw lidar returns against the model top surface for gladstone_99 (read-only: never saves the .blend).

    blender -b blender/gladstone_99.blend --python blender/reference/gladstone_99/renders/review/lidar_fit.py
Casts down onto the visible model at every raw return over the house and bins the residual (return z - model z) by
region in grid G. Also reports wall-face returns (below the eave, within 0.8 m of each wall line).
"""
import bpy, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.87); C, S = math.cos(TH), math.sin(TH); OX, OY = 654.745, -379.095
ref = json.load(open(ROOT + "/blender/reference/gladstone_99/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U, Vv, Z = dx * C + dy * S, -dx * S + dy * C, P[:, 2]
top = bpy.data.collections["GLADSTONE_99"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
verts, tris = [], []
deps = bpy.context.evaluated_depsgraph_get()
for c in walk(top):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render: continue
        ev = o.evaluated_get(deps); me = ev.to_mesh(); M = o.matrix_world
        b = len(verts); verts += [M @ v.co for v in me.vertices]
        me.calc_loop_triangles(); tris += [tuple(b + i for i in t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris)
REG = [("main SE slope", lambda u, v: -0.9 < u < 14.8 and -0.7 < v < 2.5 and 1.8 < u < 12.9),
       ("main NW slope", lambda u, v: 4.8 < u < 12.9 and 2.7 < v < 5.9),
       ("main SW hip", lambda u, v: -0.9 < u < 2.0 and 0.5 < v < 2.5),
       ("main NE hip", lambda u, v: 12.8 < u < 14.8 and 0.3 < v < 5.0),
       ("wing", lambda u, v: -0.9 < u < 4.6 and 5.9 < v < 8.3),
       ("rear porch roof", lambda u, v: 4.6 < u < 11.2 and 5.9 < v < 8.6),
       ("NW flat porch roof", lambda u, v: 0.5 < u < 4.0 and 8.2 < v < 9.5),
       ("annex", lambda u, v: 17 < u < 21.8 and 18.7 < v < 23.8)]
res = collections.defaultdict(list)
for k in range(len(Z)):
    u, v, z = U[k], Vv[k], Z[k]
    if not (-1.5 < u < 22.5 and -1.5 < v < 24.5): continue
    reg = next((n for n, f in REG if f(u, v)), None)
    if reg is None: continue
    hit = bvh.ray_cast(Vector((P[k, 0], P[k, 1], 200.0)), Vector((0, 0, -1)))
    if hit[0] is None: continue
    r = z - hit[0].z
    if abs(r) < 0.6: res[reg].append(r)
    else: res[reg + " (|r|>=0.6: canopy/other)"].append(r)
for n, rs in sorted(res.items()):
    a = np.array(rs)
    print("ROOF %-40s n %5d median %+.3f |med| %.3f p5 %+.3f p95 %+.3f" % (n, len(a), np.median(a), np.median(abs(a)), np.percentile(a, 5), np.percentile(a, 95)))
# wall-face returns: points below the eave within a band outside each wall line
WALLS = [("SE v=-0.50 (skin -0.56)", "v", -0.50, -1, (-0.6, 14.6), 34.0, 40.2),
         ("SW u=-0.64 (skin -0.70)", "u", -0.64, -1, (-0.5, 8.0), 34.0, 40.2),
         ("NE u=14.60 (skin 14.66)", "u", 14.60, +1, (-0.4, 5.7), 33.0, 40.2),
         ("NW v=5.76 (skin 5.82)", "v", 5.76, +1, (11.3, 14.6), 33.0, 40.2),
         ("porch NW v=8.65", "v", 8.65, +1, (4.6, 11.2), 33.0, 38.4),
         ("wing NW v=8.10", "v", 8.10, +1, (-0.5, 0.4), 33.0, 37.8)]
for name, ax, w0, sgn, (a0, a1), z0, z1 in WALLS:
    n_ = U if ax == "u" else Vv; t_ = Vv if ax == "u" else U
    d = (n_ - w0) * sgn
    m = (d > -0.4) & (d < 0.8) & (t_ > a0) & (t_ < a1) & (Z > z0) & (Z < z1)
    if m.sum():
        print("WALL %-28s n %4d offset-from-line p10 %+.2f p50 %+.2f p90 %+.2f (z %.1f..%.1f)" % (name, m.sum(), *np.percentile(d[m], [10, 50, 90]), Z[m].min(), Z[m].max()))
    else:
        print("WALL %-28s n 0" % name)
