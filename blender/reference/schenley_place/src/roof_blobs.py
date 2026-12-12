# Connected components of roof height bands (grid frame): python roof_blobs.py u0 u1 v0 v1 zlo zhi [cell]
import math, sys
import numpy as np
from scipy import ndimage
P = np.load("blender/reference/schenley_place/src/_pts.npy")
u0, u1, v0, v1, zlo, zhi = map(float, sys.argv[1:7])
cell = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
TH = 43.8
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
nu, nv = int(math.ceil((u1 - u0) / cell)) + 1, int(math.ceil((v1 - v0) / cell)) + 1
M = np.full((nv, nu), -1e9)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
iu = ((u[m] - u0) / cell).astype(int); iv = ((v[m] - v0) / cell).astype(int)
np.maximum.at(M, (iv, iu), z[m])
B = (M >= zlo) & (M < zhi)
lab, n = ndimage.label(B)
for k in range(1, n + 1):
    ys, xs = np.where(lab == k)
    if len(ys) < 4: continue
    zz = M[ys, xs]
    print("blob %2d cells %4d u %.1f..%.1f v %.1f..%.1f  z med %.2f p90 %.2f max %.2f" % (
        k, len(ys), u0 + xs.min() * cell, u0 + (xs.max() + 1) * cell, v0 + ys.min() * cell, v0 + (ys.max() + 1) * cell,
        np.median(zz), np.percentile(zz, 90), zz.max()))
