"""St Paul Cathedral: massing top vs raw lidar points, as 0.5 m max cells (headless Blender, no save).
Prints, per region (plan frame), the median and p10/p90 of (model top - lidar max) and the worst cells."""
import json, math
from pathlib import Path
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
D = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/st_paul_cathedral")
P = np.load(D / "src/_pts.npy")
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
coll = bpy.data.collections["ST_PAUL_CATHEDRAL_MASSING"]
verts, polys = [], []
for o in coll.objects:
    mw = o.matrix_world; b = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]; polys += [[b + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
REG = {
    "nave roof": (-345, -333, 264, 300), "transept roof": (-360, -317, 301.5, 315), "chancel+apse": (-345.5, -332, 316, 329.5),
    "tower W": (-357.8, -348.9, 262.5, 271.4), "tower E": (-328.8, -319.9, 262.5, 271.4),
    "lean-to W": (-350.8, -346.6, 272, 295), "lean-to E": (-331.2, -327.1, 272, 295),
    "aisle W": (-361.5, -351.2, 276, 292), "aisle E": (-326.7, -322.8, 272, 295),
    "turrets SW": (-361, -356.6, 295.4, 300), "turret NE": (-321.2, -317, 316.9, 321.3),
    "annex W": (-360, -346.6, 322.5, 328.8), "annex E": (-331.2, -317.2, 322.5, 328.8),
    "stair E": (-319.8, -317.2, 264, 270),
}
cs = 0.5
for name, (u0, u1, v0, v1) in REG.items():
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    if not m.any(): print(name, "no points"); continue
    iu = ((u[m] - u0) / cs).astype(int); iv = ((v[m] - v0) / cs).astype(int)
    key = iu * 10000 + iv
    z = P[m, 2]; x = P[m, 0]; y = P[m, 1]
    d = []
    for k in np.unique(key):
        s = key == k; j = np.argmax(np.where(s, z, -1e9))
        h = bvh.ray_cast(mathutils.Vector((x[j], y[j], 500.0)), mathutils.Vector((0, 0, -1)))
        if h[0] is None: d.append((-99.0, u[m][j], v[m][j], z[j])); continue
        d.append((h[0].z - z[j], u[m][j], v[m][j], z[j]))
    a = np.array([q[0] for q in d])
    w = sorted(d, key=lambda q: -abs(q[0]))[:4]
    print(f"{name:14s} cells {len(a):4d} med {np.median(a):+.2f} p10 {np.percentile(a,10):+.2f} p90 {np.percentile(a,90):+.2f} miss {np.sum(a<-50)}  worst " +
          " ".join(f"({q[1]:.1f},{q[2]:.1f} lidar {q[3]:.1f} d {q[0]:+.1f})" for q in w))
