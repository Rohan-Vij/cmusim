# Fit the main roof planes (lstsq) and report plane-member extents.  uv run python fit.py
import os, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U = dx * c + dy * s; V = -dx * s + dy * c; Z = P[:, 2]

def fit(name, m, it=4):
    k = m.copy()
    for _ in range(it):
        A = np.c_[np.ones(k.sum()), U[k], V[k]]
        co, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
        r = Z - (co[0] + co[1] * U + co[2] * V)
        k = m & (np.abs(r) < 0.15)
    print(f'{name}: z = {co[0]:.3f} + {co[1]:.4f} u + {co[2]:.4f} v   n {k.sum()}  med|res| {np.median(np.abs(r[k])):.3f}')
    return co, r

band = (Z > 40.0) & (Z < 42.1)
cf, rf = fit('front (SE) slope', band & (U > 2) & (U < 11.5) & (V > -0.6) & (V < 2.2))
cb, rb = fit('back (NW) slope', band & (U > 2) & (U < 11.5) & (V > 3.0) & (V < 5.8))
ch, rh = fit('SW hip', band & (U > -0.9) & (U < 1.6) & (V > 0.5) & (V < 4.5))
cn, rn = fit('NE hip?', band & (U > 12.6) & (U < 15) & (V > 0.5) & (V < 4.5))
# ridge
for u in (2, 6, 10):
    v = (cf[0] - cb[0] + (cf[1] - cb[1]) * u) / (cb[2] - cf[2])
    print(f'ridge at u {u}: v {v:.2f} z {cf[0] + cf[1] * u + cf[2] * v:.2f}')
# hip/front intersection line
# plane-member extents
for nm, r, sel in (('front', rf, (U > -2) & (U < 16) & (V > -2) & (V < 2.4)), ('back', rb, (U > -2) & (U < 16) & (V > 2.8) & (V < 9))):
    k = sel & (np.abs(r) < 0.12) & band
    print(nm, 'members per u strip: v range')
    for t in range(-2, 16):
        q = k & (U >= t) & (U < t + 1)
        if q.any(): print(f'   u {t:3d} n {q.sum():3d} v {V[q].min():6.2f}..{V[q].max():6.2f}  z {Z[q].min():.2f}..{Z[q].max():.2f}')
