"""Raw lidar points vs the massing top surface, per part (plan frame boxes). Headless, does not save."""
import math
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/first_baptist_church/src/_pts.npy")
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
coll = bpy.data.collections["FIRST_BAPTIST_CHURCH_MASSING"]
verts, polys = [], []
for o in coll.objects:
    mw = o.matrix_world; b = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]; polys += [[b + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
U = np.c_[P[:, 0] * C + P[:, 1] * S, -P[:, 0] * S + P[:, 1] * C, P[:, 2]]
PARTS = {"nave": (-274, -234, 644.5, 656), "chancel": (-280, -276.5, 645.5, 655), "transS": (-267, -257, 639.5, 643),
         "transN": (-267, -257, 657.5, 661.5), "spire": (-263.5, -260, 648.7, 652.2), "stack": (-268.7, -266.6, 640, 643.2),
         "wingW": (-273.5, -268, 659, 675), "wingN": (-267, -251, 671, 675), "wingE": (-256, -251, 659, 670),
         "porchNE": (-232.6, -231.1, 645.6, 655.2), "annexSW": (-287.5, -281, 645.6, 655), "porchN": (-239.2, -235, 659, 665.5),
         "aisleS": (-250, -234.2, 641.6, 643), "aisleN": (-256, -234.2, 657.5, 658.4), "vestSE": (-256, -250.6, 639, 643)}
for nm, (u0, u1, v0, v1) in PARTS.items():
    m = (U[:, 0] > u0) & (U[:, 0] < u1) & (U[:, 1] > v0) & (U[:, 1] < v1) & (U[:, 2] > 17)
    d = []
    for (x, y, z), (u, v, _) in zip(P[m], U[m]):
        h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
        if h[0] is not None: d.append(z - h[0].z)
    d = np.array(d)
    print("PC %-8s n %4d  median(lidar-model) %+.2f  p10 %+.2f  p90 %+.2f" % (nm, len(d), np.median(d), np.percentile(d, 10), np.percentile(d, 90)))
