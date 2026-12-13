"""Least-squares roof fits in G. Read-only probe."""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/craig_209/src')
from grid import u, v, z
def fit(name, m, cols, zlo=None):
    A = np.column_stack([np.ones(m.sum())] + [c[m] for c in cols]); y = z[m]
    for it in range(3):
        k, *_ = np.linalg.lstsq(A, y, rcond=None); r = y - A @ k
        keep = np.abs(r) < max(0.15, 2.5*np.median(np.abs(r)))
        A, y = A[keep], y[keep]
    r = y - A @ k
    print(name, 'n', len(y), 'coef', np.round(k, 6).tolist(), 'med|res|', round(float(np.median(np.abs(r))), 3))
    return k
fit('main', (u > -264.1) & (u < -256.5) & (v > 134.5) & (v < 139.7) & (z > 15.9) & (z < 16.7), [u, u*u, v])
fit('main_flat', (u > -264.1) & (u < -256.5) & (v > 134.5) & (v < 139.7) & (z > 15.9) & (z < 16.7), [])
fit('shed_N', (u > -255.2) & (u < -250.8) & (v > 136.3) & (v < 139.8) & (z > 13.5) & (z < 16.2), [v, u])
fit('ell_flat', (u > -255.8) & (u < -253.2) & (v > 134.0) & (v < 135.8) & (z > 16) & (z < 16.7), [])
fit('ell_slope1', (u > -252.6) & (u < -249.9) & (v > 134.0) & (v < 135.6) & (z > 13.8), [u, v])
fit('ell_slope2', (u > -249.8) & (u < -247.9) & (v > 134.0) & (v < 135.6) & (z > 13.3), [u])
fit('ell_slope_all', (u > -252.6) & (u < -247.9) & (v > 134.0) & (v < 135.6) & (z > 13.3), [u, u*u])
fit('low_rear', (u > -249.9) & (u < -246.8) & (v > 136.4) & (v < 139.8) & (z > 9.3) & (z < 9.75), [])
print('--- gable fits of the main roof')
for name, lo, hi in (('front', -264.1, -259.6), ('rear', -258.9, -256.4)):
    fit('main_' + name, (u > lo) & (u < hi) & (v > 134.6) & (v < 139.7) & (z > 15.9) & (z < 16.7)
        & ~((u > -258.2) & (u < -257.0) & (v > 136.3) & (v < 137.8)), [u, v])
