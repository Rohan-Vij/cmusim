"""Tower radial profile (TH=-15.5 grid). Prints centre from z>40 returns, then z-band stats of radius."""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = -15.5; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
box = (U > -56) & (U < -26) & (V > -325) & (V < -295)
m = box & (Z > 42)
# fit circle to z 38..46 returns (drum wall)
w = box & (Z > 37) & (Z < 46)
A = np.c_[2 * U[w], 2 * V[w], np.ones(w.sum())]; b = U[w] ** 2 + V[w] ** 2
cu, cv, k = np.linalg.lstsq(A, b, rcond=None)[0]; R = math.sqrt(k + cu * cu + cv * cv)
print("drum circle fit z37-46: centre u %.2f v %.2f  R %.2f (n %d)" % (cu, cv, R, w.sum()))
r = np.hypot(U - cu, V - cv)
for z0 in np.arange(28, 50, 1.0):
    mm = box & (Z >= z0) & (Z < z0 + 1)
    if mm.sum() > 5:
        print("z %4.0f-%4.0f n %4d  r p10 %.2f p50 %.2f p90 %.2f max %.2f" % (z0, z0 + 1, mm.sum(), *np.percentile(r[mm], [10, 50, 90, 100])))
x, y = cu * c - cv * s, cu * s + cv * c
print("centre world x %.2f y %.2f" % (x, y))
