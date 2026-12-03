"""Returns > TH_UP above each unit's roof (interior, 0.6 m in from the walls) in 0.5 m cells (TH 28.5)."""
import numpy as np, math
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(28.5)), math.sin(math.radians(28.5))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
UNITS = {"A": (342.35, 358.05, -589.8, -582.45, 29.67), "B": (341.45, 357.1, -597.15, -589.8, 30.08),
         "C": (342.5, 358.15, -604.45, -597.15, 30.49), "D": (341.6, 357.2, -611.75, -604.45, 30.88),
         "E": (342.5, 358.25, -619.2, -611.75, 31.30)}
for n, (u0, u1, v0, v1, zr) in UNITS.items():
    k = (U > u0 + 0.6) & (U < u1 - 0.6) & (V > v0 + 0.6) & (V < v1 - 0.6) & (Z > zr + 0.25) & (Z < zr + 4)
    print("==", n, k.sum())
    cells = {}
    for u, v, z in zip(U[k], V[k], Z[k]):
        key = (math.floor(u * 2) / 2, math.floor(v * 2) / 2)
        cells.setdefault(key, []).append(z)
    for (u, v), zs in sorted(cells.items(), key=lambda t: (-t[0][1], t[0][0])):
        print("   u %.1f v %.1f n %d max %.2f (+%.2f)" % (u, v, len(zs), max(zs), max(zs) - zr))
