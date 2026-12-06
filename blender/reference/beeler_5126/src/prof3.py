# Measurements for massing.py in grid G (run prof.py first). h = z - 19.60.
import numpy as np
a = np.load('_pts.npy'); u, v, h = a.T
def fit(k, name):
    idx = np.where(k)[0]
    for it in range(4):
        A = np.c_[u[idx], v[idx], np.ones(len(idx))]
        c, *_ = np.linalg.lstsq(A, h[idx], rcond=None)
        r = h[idx] - A @ c
        idx = idx[np.abs(r) < 0.2]
    print(name, np.round(c, 4), 'n', len(idx), 'med|r|', round(float(np.median(np.abs(r))), 3))
    return c
print('--- wall faces: returns 1.3-5.6 m under the main roof')
k = (v < 2.8) & (v > -6.0) & (h > 1.3) & (h < 5.6) & (u > -5) & (u < 5.5)
for lab, lo, hi in (('SW', -5, -2), ('NE', 2.5, 5.5)):
    kk = k & (u > lo) & (u < hi)
    hist, ed = np.histogram(u[kk], bins=np.arange(lo, hi, 0.1))
    print(lab, [(round(e, 1), int(c)) for c, e in zip(hist, ed) if c >= 3])
    tall = kk & (h < 3.0)
    print('  returns below 3.0 m: u pct 10/50/90', np.round(np.percentile(u[tall], [10, 50, 90]), 2), 'n', tall.sum())
k = (u > -3.0) & (u < 3.0) & (h > 1.2) & (h < 5.8)
for lab, lo, hi in (('front', 2.0, 4.5), ('rear', -8.0, -5.5)):
    kk = k & (v > lo) & (v < hi)
    hist, ed = np.histogram(v[kk], bins=np.arange(lo, hi, 0.1))
    print(lab, [(round(e, 1), int(c)) for c, e in zip(hist, ed) if c >= 3])
print('--- main roof extents (h > 5.5)')
for v0 in np.arange(3.5, -7.0, -1.0):
    kk = (v < v0) & (v >= v0 - 1.0) & (h > 5.5) & (u > -5) & (u < 5.5)
    print(' v', v0, 'u', round(u[kk].min(), 2), round(u[kk].max(), 2))
for u0 in np.arange(-4.0, 4.5, 1.0):
    kk = (u >= u0) & (u < u0 + 1.0) & (h > 5.5) & (v > -8) & (v < 4.5) & (h < 9.3)
    print(' u', u0, 'v', round(v[kk].max(), 2), round(v[kk].min(), 2))
print('--- planes')
body = (u > -3.8) & (u < 4.0)
front = fit(body & (v < 3.4) & (v > -1.6) & ~((u > -2.3) & (u < 1.7) & (v > 0.1)) & ~((u > 2.5) & (v > -1.0) & (v < 1.2)), 'front')
rear = fit(body & (v < -2.6) & (v > -6.7) & ~((u < -2.0) & (v < -4.5)), 'rear')
vr = (rear[2] - front[2]) / (front[1] - rear[1])
print('ridge v', round(vr, 2), 'h', round(front[1] * vr + front[2], 2), '(u terms', front[0], rear[0], ')')
kk = (v < vr + 0.3) & (v > vr - 0.3) & body & (h > 8.5)
print('ridge returns h pct 10/50/90/99', np.round(np.percentile(h[kk], [10, 50, 90, 99]), 2), 'n', kk.sum())
print('--- porch roof')
por = fit((u > -3.6) & (u < 4.2) & (v > 3.9) & (v < 6.1) & (h > 2.8) & (h < 4.3), 'porch')
kk = (h > 2.9) & (h < 4.3) & (v > 3.0) & (v < 7.5) & (u > -5) & (u < 5.5)
for v0 in np.arange(7.0, 3.5, -0.5):
    k2 = kk & (v < v0) & (v >= v0 - 0.5)
    if k2.any(): print(' v', v0, 'u', round(u[k2].min(), 2), round(u[k2].max(), 2), 'n', k2.sum())
for u0 in np.arange(-4.5, 5.0, 1.0):
    k2 = kk & (u >= u0) & (u < u0 + 1.0)
    if k2.any(): print(' u', u0, 'v max', round(v[k2].max(), 2), 'n', k2.sum())
print('--- dormer (u -2.5..2, v 0..3.5, h > 7.0 above the front plane + 0.3)')
pf = front[0] * u + front[1] * v + front[2]
kk = (u > -2.6) & (u < 2.0) & (v > -0.5) & (v < 3.6) & (h > pf + 0.3) & (h < 9.3)
print(' u', round(u[kk].min(), 2), round(u[kk].max(), 2), 'v', round(v[kk].min(), 2), round(v[kk].max(), 2), 'n', kk.sum())
dor = fit(kk & (u < -0.4), 'dormer SW slope'); dor2 = fit(kk & (u > 0.0), 'dormer NE slope')
ur = (dor2[2] - dor[2] + (dor2[1] - dor[1]) * 1.5) / (dor[0] - dor2[0])
print(' dormer ridge u', round(ur, 2), 'h at v 1.5', round(dor[0] * ur + dor[1] * 1.5 + dor[2], 2))
for v0 in np.arange(3.5, -0.5, -0.5):
    k2 = kk & (v < v0) & (v >= v0 - 0.5)
    if k2.any(): print('  v', v0, 'u', round(u[k2].min(), 2), round(u[k2].max(), 2), 'hmax', round(h[k2].max(), 2), 'n', k2.sum())
print('--- chimney (h > roof plane + 0.4 near u 2.5..4.5)')
pl = np.where(v > vr, pf, rear[0] * u + rear[1] * v + rear[2])
kk = (u > 2.0) & (u < 4.6) & (v > -2.0) & (v < 2.0) & (h > pl + 0.4) & (h < 11)
print(' u', np.round(np.percentile(u[kk], [0, 10, 90, 100]), 2), 'v', np.round(np.percentile(v[kk], [0, 10, 90, 100]), 2),
      'h', np.round(np.percentile(h[kk], [10, 50, 90, 100]), 2), 'n', kk.sum())
print('--- NE side bay (returns 3.0-4.0 m just outside the NE wall)')
kk = (u > 3.9) & (u < 5.0) & (h > 3.0) & (h < 4.0) & (v > -7) & (v < 3)
print(' u', np.round(np.percentile(u[kk], [0, 50, 100]), 2), 'v', np.round(np.percentile(v[kk], [0, 5, 95, 100]), 2),
      'h', np.round(np.percentile(h[kk], [10, 50, 90]), 2), 'n', kk.sum())
print('--- SW side outside wall, 2-5.5 m')
kk = (u > -5.0) & (u < -4.1) & (h > 2) & (h < 5.5) & (v > -7) & (v < 3)
print(' n', kk.sum(), np.round(np.c_[u[kk], v[kk], h[kk]][:20], 2).tolist())
print('--- rear, beyond the rear eave (v < -6.8), u -3.5..4.5, h 1.0-6')
kk = (u > -3.5) & (u < 4.5) & (h > 1.0) & (h < 6.0) & (v < -6.8) & (v > -14)
print(np.round(np.c_[u[kk], v[kk], h[kk]], 2).tolist())
print('--- front, steps / walk (v > 6, u -4..5, h 0.5-3.2)')
kk = (u > -4.5) & (u < 5.0) & (h > 0.5) & (h < 3.2) & (v > 5.9) & (v < 9)
print(np.round(np.c_[u[kk], v[kk], h[kk]], 2).tolist())
