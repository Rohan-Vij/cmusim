# Wall/eave extents per 1 m strip from returns in a z band (absolute Z).  uv run python edges.py axis zlo zhi lo hi
#   axis u: for each u strip in [lo, hi) print min/max v of returns; axis v: for each v strip print min/max u.
import sys, os, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U = dx * c + dy * s; V = -dx * s + dy * c; Z = P[:, 2]
ax, zlo, zhi, lo, hi = sys.argv[1], *map(float, sys.argv[2:6])
w = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (-5, 25)
m = (Z >= zlo) & (Z <= zhi)
A, B = (U, V) if ax == 'u' else (V, U)
k = m & (B >= w[0]) & (B <= w[1])
for t in np.arange(lo, hi, 1.0):
    q = k & (A >= t) & (A < t + 1)
    if q.sum() == 0: print(f'{t:5.1f}  -'); continue
    b = np.sort(B[q])
    print(f'{t:5.1f} n{q.sum():4d}  min {b[0]:6.2f} {b[min(2,len(b)-1)]:6.2f}   max {b[-1]:6.2f} {b[max(-3,-len(b))]:6.2f}')
