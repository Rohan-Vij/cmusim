"""edge finder: python edges.py axis lo hi zmin  -> along the strip (sel in [lo,hi]) print min/max of coord for points z>zmin, per 1 m"""
import math, sys
import numpy as np
P = np.load('_pts.npy'); th = math.radians(35.2); C, S = math.cos(th), math.sin(th)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C; z = P[:, 2]
ax, lo, hi, zmin, zmax = sys.argv[1], *map(float, sys.argv[2:6])
a0, a1 = map(float, sys.argv[6:8])
# ax=u: strips of 1 m in u, report v extent ; ax=v: strips in v, report u extent
s, c = (u, v) if ax == 'u' else (v, u)
for t in np.arange(a0, a1, 1.0):
    k = (s >= t) & (s < t + 1) & (z > zmin) & (z < zmax) & (c >= lo) & (c <= hi)
    if k.sum():
        cc = c[k]; print(f'{t:6.1f} n={k.sum():4d} min={cc.min():7.2f} max={cc.max():7.2f}  zr={z[k].min():.2f}-{z[k].max():.2f}')
