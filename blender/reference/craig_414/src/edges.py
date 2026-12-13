# Edge / plane analysis for craig_414 (grid G). Prints roof-plane fit, per-strip wall edges and the DEM ring.
import numpy as np, json, math
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/craig_414/src/_pts.npy")
u, v, h = P.T
roof = (h > 2.5) & (h < 4.0)
# plane fit over the interior
m = roof & (u > 1.5) & (u < 19.5) & (v > 1.2) & (v < 9.3) & ~((u > 6) & (u < 8.5) & (v < 5))
A = np.c_[np.ones(m.sum()), u[m], v[m]]
c, *_ = np.linalg.lstsq(A, h[m], rcond=None)
res = h[m] - A @ c
print("plane h = %.3f + %.5f u + %.5f v  n %d  med|res| %.3f p90 %.3f" % (*c, m.sum(), np.median(abs(res)), np.percentile(abs(res), 90)))
# residual by u band to check linearity
for a in range(0, 21, 2):
    mm = m & (u >= a) & (u < a + 2)
    if mm.any(): print("  u %2d-%2d med res %.3f  med h %.3f" % (a, a + 2, np.median(res[(u[m] >= a) & (u[m] < a + 2)]), np.median(h[mm])))
# also Subway side (v < 0.8)
ms = roof & (u > 1.5) & (u < 19.5) & (v > -9) & (v < 0.5)
rs = h[ms] - (c[0] + c[1] * u[ms] + c[2] * v[ms])
print("subway side res to our plane: med %.3f" % np.median(rs))
print("--- west edge: min u of roof returns per 1 m v strip (h>2.3)")
for b in np.arange(-1, 11, 1.0):
    mm = (h > 2.3) & (h < 5) & (v >= b) & (v < b + 1) & (u > -2) & (u < 6)
    if mm.any(): print("  v %4.1f  u p1 %.2f min %.2f  h at west 1m: %.2f" % (b, np.percentile(u[mm], 2), u[mm].min(), np.median(h[mm & (u < u[mm].min() + 1)])))
print("--- east edge: max u of roof returns per 1 m v strip (h 2.5-5)")
for b in np.arange(-1, 11, 1.0):
    mm = (h > 2.5) & (h < 5) & (v >= b) & (v < b + 1) & (u > 15) & (u < 24)
    if mm.any():
        top = mm & (u > u[mm].max() - 1.0)
        print("  v %4.1f  u max %.2f p98 %.2f  h near front p50 %.2f p90 %.2f" % (b, u[mm].max(), np.percentile(u[mm], 98), np.median(h[top]), np.percentile(h[top], 90)))
print("--- north edge: per 2 m u strip, v profile 0.1 m bins 9.0..10.8 (median h)")
for a in np.arange(0, 21, 2.0):
    s = ""
    for b in np.arange(9.0, 10.8, 0.1):
        mm = (u >= a) & (u < a + 2) & (v >= b) & (v < b + 0.1) & (h > 1.5) & (h < 6)
        s += " %4s" % ("%.1f" % np.median(h[mm]) if mm.any() else "-")
    print("  u %2d %s" % (a, s))
print("  v bins:", " ".join("%.1f" % b for b in np.arange(9.0, 10.8, 0.1)))
print("--- south line: per 2 m u strip, v profile 0.2 m bins -1..2 (median h)")
for a in np.arange(0, 21, 2.0):
    s = ""
    for b in np.arange(-1.0, 2.0, 0.2):
        mm = (u >= a) & (u < a + 2) & (v >= b) & (v < b + 0.2) & (h > 1.5) & (h < 6)
        s += " %4s" % ("%.2f" % np.median(h[mm]) if mm.any() else "-")
    print("  u %2d %s" % (a, s))
