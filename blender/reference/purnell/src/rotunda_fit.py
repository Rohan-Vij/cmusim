"""Fit rotunda drum circles: per 10-deg bin (southern half) the outermost point in a z band around a centre."""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.6
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def fit(zlo, zhi, cu, cv, rmax, angs=range(190, 351, 10)):
    m = (Z >= zlo) & (Z <= zhi) & (np.hypot(U - cu, V - cv) < rmax)
    du, dv = U[m] - cu, V[m] - cv
    ang = np.degrees(np.arctan2(dv, du)) % 360; rr = np.hypot(du, dv)
    pts = []
    for a in angs:
        k = (ang >= a - 5) & (ang < a + 5)
        if k.sum() > 5:
            R = np.percentile(rr[k], 99); pts.append((cu + R * math.cos(math.radians(a)), cv + R * math.sin(math.radians(a))))
    pts = np.array(pts)
    A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]
    b = (pts ** 2).sum(1)
    x, y, k = np.linalg.lstsq(A, b, rcond=None)[0]
    R = math.sqrt(k + x * x + y * y)
    res = np.hypot(pts[:, 0] - x, pts[:, 1] - y) - R
    print("z %.1f-%.1f: centre u %.2f v %.2f R %.2f  resid %s" % (zlo, zhi, x, y, R, np.round(res, 2)))
    return x, y, R
cu, cv, R = fit(35.6, 36.6, 207.6, -151, 10)
cu, cv, R = fit(35.6, 36.6, cu, cv, R + 1.5)
fit(30.8, 32.2, cu, cv, 19, angs=range(200, 341, 10))
fit(28, 32.2, cu, cv, 19, angs=range(200, 341, 10))
print("-- restricted")
fit(35.7, 36.4, 207.0, -148.0, 10.5, angs=range(215, 330, 8))
fit(35.7, 36.4, 206.62, -146.65, 10.5, angs=range(215, 330, 8))
fit(30.8, 32.2, 206.62, -146.65, 19, angs=range(205, 340, 8))
