"""Points standing > 0.2 m above the massing roof planes (vents, hatches), clustered on a 0.5 m grid.
python src/roofbumps.py"""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = 28.96; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
roof = np.where(V >= -597.10, 38.13 - 0.5018 * (V + 597.10), 38.13 - 0.4969 * (-597.10 - V))
k = (U > 221) & (U < 257.8) & (V > -602.9) & (V < -591.3) & (Z - roof > 0.2) & ~((U > 235) & (U < 255) & (V > -593))
from collections import defaultdict
cl = defaultdict(list)
for u, v, z, d in zip(U[k], V[k], Z[k], (Z - roof)[k]):
    cl[(round(u * 2) / 2, round(v * 2) / 2)].append((u, v, z, d))
for key in sorted(cl):
    a = np.array(cl[key])
    print("u %6.1f v %7.1f n %2d  z max %.2f  above roof max %.2f" % (key[0], key[1], len(a), a[:, 2].max(), a[:, 3].max()))
