"""Cross gable at u ~ -253: returns standing above the main roof planes, fitted as two planes along u."""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/craig_205/src')
from grid import u, v, z
from fit import fit, inter
S = lambda vv: 18.6 - 1.134*(149.5-vv)
N = lambda vv: 18.6 - 1.15*(vv-149.5)
main = np.minimum(S(v), N(v))
m = (u > -256) & (u < -250) & (v > 145.8) & (v < 152.6) & (z > main+0.25) & (z < 18.2)
print('above-main returns', m.sum(), 'u range', u[m].min(), u[m].max())
for vv in np.arange(145.75, 152.75, 0.5):
    mm = m & (v >= vv) & (v < vv+0.5)
    if mm.sum(): print(f'v {vv:.2f} n {mm.sum():3d} u {u[mm].min():.2f}..{u[mm].max():.2f} zmax {z[mm].max():.2f}')
for c in np.arange(-256, -250, 0.25):
    mm = m & (u >= c) & (u < c+0.25)
    if mm.sum(): print(f'u {c:.2f} n {mm.sum():3d} z p50 {np.median(z[mm]):.2f} max {z[mm].max():.2f}')
W = fit(m & (u < -253.6), 'u', 'cross W slope')
E = fit(m & (u > -253.0), 'u', 'cross E slope')
print('cross ridge u=%.2f z=%.2f' % inter(W, E))
