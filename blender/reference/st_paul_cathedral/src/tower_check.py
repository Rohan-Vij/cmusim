"""St Paul Cathedral: tower/spire profile, model top vs raw lidar 0.5 m cell maxima, binned by plan distance from the
spire axis (Chebyshev for the square stages).  Headless Blender, no save."""
import math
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
for nm, (cu, cv) in {"W": (-353.35, 266.92), "E": (-324.37, 266.92)}.items():
    m = (np.abs(u - cu) < 4.6) & (np.abs(v - cv) < 4.6)
    iu = np.floor((u[m] - cu) / 0.5).astype(int); iv = np.floor((v[m] - cv) / 0.5).astype(int)
    key = iu * 1000 + iv; z = P[m, 2]; x = P[m, 0]; y = P[m, 1]; uu = u[m]; vv = v[m]
    rows = []
    for k in np.unique(key):
        s = np.nonzero(key == k)[0]; j = s[np.argmax(z[s])]
        h = bvh.ray_cast(mathutils.Vector((x[j], y[j], 500.0)), mathutils.Vector((0, 0, -1)))
        rows.append((max(abs(uu[j] - cu), abs(vv[j] - cv)), math.hypot(uu[j] - cu, vv[j] - cv), z[j], h[0].z if h[0] else -1))
    R = np.array(rows)
    print("tower", nm)
    for lo in np.arange(0, 4.6, 0.5):
        k = (R[:, 0] >= lo) & (R[:, 0] < lo + 0.5)
        if k.any():
            d = R[k, 3] - R[k, 2]
            print(f"  cheb {lo:.1f}-{lo+.5:.1f}: n {k.sum():3d} lidar max {R[k,2].max():5.1f} med {np.median(R[k,2]):5.1f} | model med {np.median(R[k,3]):5.1f} | d med {np.median(d):+.2f} p10 {np.percentile(d,10):+.2f} p90 {np.percentile(d,90):+.2f}")
