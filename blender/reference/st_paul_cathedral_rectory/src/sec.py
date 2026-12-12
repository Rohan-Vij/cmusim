"""section helper: python sec.py th axis(u|v) c0 c1 lo hi step  -> per bin along the other axis: max / p50 / n
axis=u means a band u in [c0,c1], binned along v from lo to hi."""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).resolve().parent / '_pts.npy')
th, ax, c0, c1, lo, hi, st = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:8])
th = math.radians(float(th)); C, S = math.cos(th), math.sin(th)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
a, b = (u, v) if ax == 'u' else (v, u)
m = (a >= c0) & (a <= c1)
for x in np.arange(lo, hi, st):
    k = m & (b >= x) & (b < x + st)
    z = P[k, 2]
    if len(z): print(f'{x:8.2f} max {z.max():6.2f} p90 {np.percentile(z,90):6.2f} p50 {np.median(z):6.2f} n {len(z)}')
    else: print(f'{x:8.2f} -')
