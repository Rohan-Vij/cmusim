# char mask in frame B: '#' z in [lo,hi], 'M' > hi, '.' 8.5..9.6, 'o' other, ' ' no points.
# usage: mask.py u0 u1 v0 v1 cell lo hi
import sys, math, numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH = math.radians(-31.0); C, S = math.cos(TH), math.sin(TH)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C; z = P[:, 2]
u0, u1, v0, v1, c, lo, hi = map(float, sys.argv[1:8])
nu, nv = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
iu = np.floor((u - u0) / c).astype(int); iv = np.floor((v - v0) / c).astype(int)
k = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
grid = [[[] for _ in range(nu)] for _ in range(nv)]
for a, b, zz in zip(iu[k], iv[k], z[k]):
    grid[b][a].append(zz)
print("        " + "".join(str(int(u0 + i * c) % 10) if abs((u0 + i * c) - round(u0 + i * c)) < 1e-6 else " " for i in range(nu)))
for j in range(nv - 1, -1, -1):
    s = ""
    for i in range(nu):
        g = grid[j][i]
        if not g: s += " "; continue
        m = float(np.median(g))
        s += "#" if lo <= m <= hi else "M" if m > hi else "." if 8.5 <= m <= 9.6 else "o"
    print(f"{v0 + j * c:7.1f} " + s)
