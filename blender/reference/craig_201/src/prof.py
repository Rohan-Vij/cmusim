"""Profile of returns along one axis inside a strip. args: axis(u|v) lo hi bin  strip_lo strip_hi [zlo zhi]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grid import u, v, z
ax = sys.argv[1]; lo, hi, b, s0, s1 = [float(a) for a in sys.argv[2:7]]
zlo, zhi = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (-99, 99)
a, s = (u, v) if ax == 'u' else (v, u)
for x in np.arange(lo, hi, b):
    m = (a >= x) & (a < x+b) & (s >= s0) & (s < s1) & (z >= zlo) & (z < zhi)
    zz = np.sort(z[m])
    print(f'{x:8.2f} n={len(zz):3d}', '' if len(zz) == 0 else f'min {zz[0]:.2f} p50 {np.median(zz):.2f} max {zz[-1]:.2f}')
