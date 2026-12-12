# Raw-point residuals against the massing (run in Blender): z_point - z_model for every lidar return over the model,
# then clusters of returns standing > 0.7 m above the model (chimneys, dormers, vents). Prints grid-G coordinates.
import json, math
import bpy, mathutils
from mathutils.bvhtree import BVHTree
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
dg = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
for o in bpy.data.collections["PPS_ADMIN_BUILDING_MASSING"].objects:
    me = o.evaluated_get(dg).to_mesh()
    base = len(verts)
    verts += [o.matrix_world @ v.co for v in me.vertices]
    polys += [[base + i for i in p.vertices] for p in me.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
TH, OX, OY = 5.5, -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
res, hi = [], []
for x, y, z in P:
    if z < 17: continue
    h = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), mathutils.Vector((0, 0, -1)))
    if h[0] is None: continue
    r = z - h[0].z
    u = (x - OX) * c + (y - OY) * s; v = -(x - OX) * s + (y - OY) * c
    res.append((u, v, r, h[0].z))
R = np.array(res)
main = R[(R[:, 3] > 22.3) & (R[:, 3] < 24.65)]           # main hipped roof only
ok = main[np.abs(main[:, 2]) < 0.7]
print("main roof raw: n %d  within 0.7: %d  median r %.3f  median |r| %.3f  p95 |r| %.3f" % (
    len(main), len(ok), np.median(ok[:, 2]), np.median(np.abs(ok[:, 2])), np.percentile(np.abs(ok[:, 2]), 95)))
pav = R[(R[:, 3] > 25.7)]
okp = pav[np.abs(pav[:, 2]) < 0.7]
print("pavilions raw: n %d median r %.3f median |r| %.3f" % (len(pav), np.median(okp[:, 2]), np.median(np.abs(okp[:, 2]))))
up = R[R[:, 2] > 0.7]
# cluster on a 1 m grid
cells = {}
for u, v, r, zm in up:
    cells.setdefault((int(math.floor(u)), int(math.floor(v))), []).append(r + zm)
seen, clusters = set(), []
for k in cells:
    if k in seen: continue
    stack, cl = [k], []
    seen.add(k)
    while stack:
        q = stack.pop(); cl.append(q)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                n = (q[0] + a, q[1] + b)
                if n in cells and n not in seen: seen.add(n); stack.append(n)
    zs = [z for q in cl for z in cells[q]]
    if len(zs) < 6: continue
    us = [q[0] for q in cl]; vs = [q[1] for q in cl]
    clusters.append((len(zs), min(us), max(us) + 1, min(vs), max(vs) + 1, round(float(np.median(zs)), 2), round(float(max(zs)), 2)))
clusters.sort(reverse=True)
print("clusters > 0.7 m above model (n, u0, u1, v0, v1, z p50, z max):")
for cl in clusters[:30]: print("  ", cl)
print("cluster point stats (u p5..p95, v p5..p95, z p50/p90/max, n):")
for n0, u0, u1, v0, v1, _a, _b in clusters[:14]:
    m = (up[:, 0] >= u0 - 0.5) & (up[:, 0] <= u1 + 0.5) & (up[:, 1] >= v0 - 0.5) & (up[:, 1] <= v1 + 0.5)
    q = up[m]
    zz = q[:, 2] + q[:, 3]
    print("   u %.2f..%.2f v %.2f..%.2f  z %.2f/%.2f/%.2f  model %.2f n %d" % (
        *np.percentile(q[:, 0], [5, 95]), *np.percentile(q[:, 1], [5, 95]), np.median(zz), np.percentile(zz, 90), zz.max(), np.median(q[:, 3]), len(q)))
# annex region height histogram
m = (R[:, 0] > 2) & (R[:, 0] < 13) & (R[:, 1] > -34) & (R[:, 1] < -26)
zz = R[m, 2] + R[m, 3]
print("annex region z histogram:", np.histogram(zz, bins=np.arange(18, 25.5, 0.5)))
