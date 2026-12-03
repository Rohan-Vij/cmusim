"""Returns > 0.25 m above the fitted roof planes (src/_planes.npy from measure.py), clustered per 0.5 m cell inside the
roof outline: vents, stacks, chimney.  python src/bumps.py"""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
N0, N1, S0, S1, vR, zR = np.load(Path(__file__).with_name("_planes.npy"))
c, s = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
roof = np.where(V >= vR, N0 * V + N1, S0 * V + S1)
k = (U > 220.6) & (U < 257.4) & (V > -627.5) & (V < -616.0) & (Z - roof > 0.25) & (Z - roof < 4)
cells = {}
for u, v, z, d in zip(U[k], V[k], Z[k], (Z - roof)[k]):
    key = (math.floor(u * 2) / 2, math.floor(v * 2) / 2)
    cells.setdefault(key, []).append((z, d))
for (u, v), l in sorted(cells.items(), key=lambda t: (t[0][0], t[0][1])):
    z = max(a for a, _ in l); d = max(b for _, b in l)
    print("u %6.1f v %7.1f  n %2d  zmax %.2f  above roof %.2f" % (u, v, len(l), z, d))

print("== vent clusters (returns > 0.5 m above the roof): extent and top")
for nm, u0, u1 in (("V_W", 229.5, 231.5), ("V_C", 235.5, 237.3), ("V_E", 242.0, 244.5)):
    kk = k & (U > u0) & (U < u1) & (V > -625.0) & (V < -622.5) & (Z - roof > 0.5)
    print("  %s n %2d  u %.2f..%.2f (mean %.2f)  v %.2f..%.2f (mean %.2f)  top p90 %.2f max %.2f" % (
        nm, kk.sum(), U[kk].min(), U[kk].max(), U[kk].mean(), V[kk].min(), V[kk].max(), V[kk].mean(),
        np.percentile(Z[kk], 90), Z[kk].max()))
