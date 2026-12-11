# Robust least-squares roof planes for 4618 Henry St (grid G, h above 6.40). Prints h = a + b u + c v per region.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4618/src/_pts.npy")
u, v, h = P.T
def fit(name, k, tol=0.08):
    m = k.copy()
    for _ in range(4):
        A = np.c_[np.ones(m.sum()), u[m], v[m]]
        co, *_ = np.linalg.lstsq(A, h[m], rcond=None)
        r = h - (co[0] + co[1] * u + co[2] * v)
        m = k & (abs(r) < max(tol, 2.5 * np.median(abs(r[m]))))
    print("%-22s n %4d/%4d h = %.3f + %.4f u + %.4f v  med|r| %.3f  p90|r| %.3f" % (name, m.sum(), k.sum(), *co, np.median(abs(r[m])), np.percentile(abs(r[m]), 90)))
    return co
dorm = (u > 2.6) & (u < 4.4) & (v > 12.6) & (v < 15.0)
chim = (u > -0.8) & (u < 0.9) & (v > 12.0) & (v < 14.0)
F = fit("main front slope", (u > 0.4) & (u < 6.5) & (v > 11.4) & (v < 16.3) & ~dorm & ~chim & (h > 6))
B = fit("main back slope W", (u > -0.75) & (u < 0.15) & (v > 5.4) & (v < 10.2) & (h > 6))
A = fit("rear addition flat", (u > 0.7) & (u < 6.5) & (v > 5.9) & (v < 10.5) & (h > 8.5))
E1 = fit("ell W slope", (u > 1.6) & (u < 4.3) & (v > -0.5) & (v < 5.0) & (h > 6))
E2 = fit("ell E slope v<2.2", (u > 5.0) & (u < 6.6) & (v > -0.5) & (v < 2.2) & (h > 6))
E3 = fit("ell E flat v2.4-4.8", (u > 5.2) & (u < 6.6) & (v > 2.4) & (v < 4.8) & (h > 7.6))
L = fit("lean-to", (u > -0.6) & (u < 1.2) & (v > -0.3) & (v < 4.6) & (h > 3) & (h < 4.2))
# ridge front/back
vr = (B[0] - F[0] + (B[1] - F[1]) * 0) / (F[2] - B[2])
print("ridge (front vs back W) v %.3f h %.3f" % (vr, F[0] + F[2] * vr))
for uu in (0, 3, 6.5):
    vv = (A[0] - F[0] + (A[1] - F[1]) * uu) / (F[2] - A[2])
    print("front slope meets addition at u %.1f: v %.3f h %.3f" % (uu, vv, F[0] + F[1] * uu + F[2] * vv))
for vv in (16.1, 16.6):
    print("front slope at v %.2f: h %.3f" % (vv, F[0] + F[1] * 3 + F[2] * vv))
for vv in (5.0, 5.5):
    print("back slope at v %.2f: h %.3f" % (vv, B[0] + B[1] * -0.3 + B[2] * vv))
ur = (E2[0] - E1[0] + (E2[2] - E1[2]) * 1.0) / (E1[1] - E2[1])
print("ell ridge u %.3f h %.3f" % (ur, E1[0] + E1[1] * ur + E1[2] * 1.0))
for uu in (1.3, 1.5):
    print("ell W slope at u %.2f: h %.3f" % (uu, E1[0] + E1[1] * uu + E1[2] * 2.5))
