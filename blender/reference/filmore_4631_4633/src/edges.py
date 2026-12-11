"""Roof edge extents. For strips along u (fixed v band) report min/max u of points with z>zmin; and vice versa.
args: axis(u|v) a0 a1 step b0 b1 zmin   -- axis = coordinate of the strip; reports extent along the other axis within [b0,b1]"""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/filmore_4631_4633/src')
from grid import u, v, z
ax = sys.argv[1]; a0, a1, st, b0, b1, zmin = [float(x) for x in sys.argv[2:8]]
A, B = (u, v) if ax == 'u' else (v, u)
for a in np.arange(a0, a1, st):
    m = (A >= a) & (A < a + st) & (B >= b0) & (B <= b1) & (z > zmin)
    if m.sum() == 0: print('%7.2f  -' % a); continue
    bb = np.sort(B[m])
    lo = bb[:3]; hi = bb[-3:]
    print('%7.2f n%4d  lo %s  hi %s' % (a, m.sum(), ' '.join('%.2f' % x for x in lo), ' '.join('%.2f' % x for x in hi)))
