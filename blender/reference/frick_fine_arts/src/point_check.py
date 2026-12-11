"""Frick Fine Arts (Blender, no save): the massing top against the raw lidar points.  For every raw point over the
model (vertical ray), residual = model top - point z; reported per hit object (points within 1.5 m of the surface),
plus the share of points more than 1.5 m ABOVE the model (missing mass or trees)."""
import math
from pathlib import Path
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
D = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/frick_fine_arts")
P = np.load(D / "src/_pts.npy")
coll = bpy.data.collections["FRICK_FINE_ARTS_MASSING"]
verts, polys, owner = [], [], []
for o in coll.objects:
    mw = o.matrix_world; b = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]
    for p in o.data.polygons:
        polys.append([b + i for i in p.vertices]); owner.append(o.name)
bvh = BVHTree.FromPolygons(verts, polys)
xs = [v.x for v in verts]; ys = [v.y for v in verts]
m = (P[:, 0] > min(xs)) & (P[:, 0] < max(xs)) & (P[:, 1] > min(ys)) & (P[:, 1] < max(ys))
res = {}
above = 0; tot = 0; below = []; abv = []
down = mathutils.Vector((0, 0, -1))
for x, y, z in P[m]:
    h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
    if h[0] is None: continue
    tot += 1
    r = h[0].z - z
    if r < -1.5: above += 1; abv.append((x, y, z, h[0].z)); continue
    if r > 1.5: below.append((x, y, z, h[0].z, owner[h[2]])); continue
    res.setdefault(owner[h[2]].split('_')[1] if owner[h[2]].count('_') else owner[h[2]], []).append(r)
allr = np.concatenate([np.array(v) for v in res.values()])
print(f"points over model {tot}, >1.5 m above model {above} ({100 * above / max(tot, 1):.1f}%)")
import collections, math as _m
TH = _m.radians(59.4)
print("points >1.5 m BELOW the model surface (model too high / too wide):", len(below), collections.Counter(b[4] for b in below).most_common(8))
np.save(str(D / "src/_above.npy"), np.array(abv))
np.save(str(D / "src/_below.npy"), np.array([b[:4] for b in below]))
print(f"ALL  n {len(allr):6d} median {np.median(allr):+.3f} median|r| {np.median(np.abs(allr)):.3f} p95|r| {np.percentile(np.abs(allr), 95):.3f}")
for k, v in sorted(res.items()):
    a = np.array(v)
    print(f"{k:12s} n {len(a):6d} median {np.median(a):+.3f} median|r| {np.median(np.abs(a)):.3f} p95|r| {np.percentile(np.abs(a), 95):.3f}")
