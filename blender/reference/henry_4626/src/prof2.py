# Profiles along v (median h per 0.25 m bin) over u bands, and lstsq roof planes, from src/_pts.npy.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/src/_pts.npy")
u, v, h = P.T
def band(ua, ub, va=-3, vb=14, hmin=6.0, hmax=10.45, step=0.25):
    out = []
    for v0 in np.arange(va, vb, step):
        k = (u >= ua) & (u < ub) & (v >= v0) & (v < v0 + step) & (h > hmin) & (h < hmax)
        out.append("%5.2f:%s" % (v0 + step / 2, ("%5.2f/%d" % (np.median(h[k]), k.sum())) if k.any() else "  .  "))
    return out
for ua, ub in [(0.3, 2.2), (2.5, 3.9), (4.3, 5.6), (5.7, 6.8)]:
    print("== u %.1f..%.1f" % (ua, ub))
    b = band(ua, ub)
    for i in range(0, len(b), 6):
        print("  " + "  ".join(b[i:i + 6]))
def fit(name, k):
    A = np.c_[np.ones(k.sum()), u[k], v[k]]
    c, *_ = np.linalg.lstsq(A, h[k], rcond=None)
    r = h[k] - A @ c
    k2 = k.copy(); k2[np.where(k)[0][np.abs(r) > 0.25]] = False
    A = np.c_[np.ones(k2.sum()), u[k2], v[k2]]
    c, *_ = np.linalg.lstsq(A, h[k2], rcond=None)
    r = h[k2] - A @ c
    print("%-12s h = %.3f %+.4f u %+.4f v   n %d  med|res| %.3f  p90 %.3f" % (name, *c, k2.sum(), np.median(np.abs(r)), np.percentile(np.abs(r), 90)))
    return c
chim = ((u > 5.8) & (h > 10.2))
fit("rear flat", (u > 0.3) & (u < 5.6) & (v > 2.3) & (v < 5.8) & (h > 8.8) & (h < 10.2) & ~chim)
fit("rear rise", (u > 0.3) & (u < 5.6) & (v > 6.0) & (v < 7.4) & (h > 9) & (h < 10.4) & ~chim)
fit("front W", (u > 0.25) & (u < 2.2) & (v > 7.9) & (v < 12.6) & (h > 7) & (h < 10.4))
fit("front E", (u > 4.3) & (u < 6.7) & (v > 7.9) & (v < 12.6) & (h > 7) & (h < 10.4) & ~chim)
fit("front both", (((u > 0.25) & (u < 2.2)) | ((u > 4.3) & (u < 6.7))) & (v > 7.9) & (v < 12.6) & (h > 7) & (h < 10.4) & ~chim)
fit("rear shed", (u > -0.2) & (u < 2.4) & (v > -2.0) & (v < 1.6) & (h > 7.5) & (h < 9.6))
fit("rear shed E", (u > 2.4) & (u < 5.2) & (v > -2.0) & (v < -0.4) & (h > 6.5) & (h < 9.0))
fit("rear flat7", (u > 2.6) & (u < 5.2) & (v > 0.0) & (v < 1.6) & (h > 6.5) & (h < 7.5))
fit("SE low", (u > 5.8) & (u < 6.8) & (v > 2.0) & (v < 4.6) & (h > 7.5) & (h < 9.2))
print("-- dormer pts")
k = (u > 2.0) & (u < 4.5) & (v > 7.8) & (v < 12.2) & (h > 9.3) & (h < 10.4)
for v0 in np.arange(7.75, 12.25, 0.5):
    kk = k & (v >= v0) & (v < v0 + 0.5)
    print(" v %.2f " % v0, sorted(zip(u[kk].round(2), h[kk].round(2))))
print("-- chimneys (u>5.6, h>10.2)")
k = (u > 5.6) & (u < 7.5) & (h > 10.2) & (v > 0) & (v < 13)
print(sorted(zip(v[k].round(2), u[k].round(2), h[k].round(2))))
