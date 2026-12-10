# Rooftop items of 4615 Forbes: 0.5 m grid cells inside the roof whose max return is > 12.85 (roof 12.48),
# grouped into 8-connected clusters; prints each cluster's u/v extent and height percentiles.
import numpy as np
from scipy import ndimage
u, v, z = np.load('_pts.npy').T
m = (u > -2.2) & (u < 30.8) & (v > 0.2) & (v < 30.9)
g = 0.5
U0, V0 = -2.5, 0.0
nu, nv = 68, 64
mx = np.full((nv, nu), np.nan)
iu = ((u[m] - U0) / g).astype(int); iv = ((v[m] - V0) / g).astype(int)
for a, b, c in zip(iu, iv, z[m]):
    if 0 <= a < nu and 0 <= b < nv:
        mx[b, a] = c if np.isnan(mx[b, a]) else max(mx[b, a], c)
hi = np.nan_to_num(mx, nan=0) > 12.85
lab, n = ndimage.label(hi, structure=np.ones((3, 3)))
for k in range(1, n + 1):
    jj, ii = np.where(lab == k)
    if len(ii) < 2: continue
    zz = mx[jj, ii]
    print('cluster %2d cells %3d  u %.1f..%.1f  v %.1f..%.1f  z p50 %.2f max %.2f' % (
        k, len(ii), U0 + ii.min() * g, U0 + (ii.max() + 1) * g, V0 + jj.min() * g, V0 + (jj.max() + 1) * g,
        np.median(zz), zz.max()))
