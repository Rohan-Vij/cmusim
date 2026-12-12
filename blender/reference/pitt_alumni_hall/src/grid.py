"""Print a max-z grid of the lidar points in frame G (uv run python from pipeline/).
   G: u along Fifth Ave (toward NE), v perpendicular toward NW (back of the block). x = u c - v s, y = u s + v c.
   args: theta  cell  u0 u1 v0 v1 [percentile] [decimals]"""
import math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
P = np.load(R / "src/_pts.npy")
a = [float(x) for x in sys.argv[1:]]
TH, CELL = a[0], a[1]
u0, u1, v0, v1 = a[2:6]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
nu, nv = int((u1 - u0) / CELL), int((v1 - v0) / CELL)
Q = a[6] if len(a) > 6 else 100      # percentile per cell (100 = max)
DEC = int(a[7]) if len(a) > 7 else 0  # decimals
G = np.full((nv, nu), np.nan)
iu = np.floor((U - u0) / CELL).astype(int); iv = np.floor((V - v0) / CELL).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
key = iv[m] * nu + iu[m]; zz = Z[m]
o = np.argsort(key); key, zz = key[o], zz[o]
br = np.flatnonzero(np.diff(key)) + 1
for k, grp in zip(key[np.r_[0, br]], np.split(zz, br)):
    G[k // nu, k % nu] = np.percentile(grp, Q)
print("u ->", " ".join(f"{u0 + i * CELL:5.0f}" for i in range(0, nu, 5)))
for j in range(nv - 1, -1, -1):
    W = 4 + DEC + (1 if DEC else 0)
    row = "".join(" " * (W - 2) + ". " if np.isnan(g) else f"{g:{W}.{DEC}f}" for g in G[j])
    print(f"v{v0 + j * CELL:6.1f} {row}")
