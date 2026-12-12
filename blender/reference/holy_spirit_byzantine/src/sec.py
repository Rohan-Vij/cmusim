"""section helper: python sec.py axis lo hi  a0 a1 [bin]   axis=v: profile along v for points with u in [lo,hi]"""
import math, sys
import numpy as np
P = np.load('_pts.npy'); th = math.radians(35.2); C, S = math.cos(th), math.sin(th)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C; z = P[:, 2]
ax, lo, hi, a0, a1 = sys.argv[1], *map(float, sys.argv[2:6])
b = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
sel, coord = (u, v) if ax == 'v' else (v, u)
m = (sel >= lo) & (sel <= hi)
for t in np.arange(a0, a1, b):
    k = m & (coord >= t) & (coord < t + b)
    if k.sum():
        zz = z[k]
        print(f'{t:7.2f} n={k.sum():4d} min={zz.min():6.2f} p50={np.median(zz):6.2f} p90={np.percentile(zz,90):6.2f} max={zz.max():6.2f}')
    else:
        print(f'{t:7.2f} -')
