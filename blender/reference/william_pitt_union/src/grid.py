"""Print a percentile-z grid of the lidar points in frame L (frame.py). args: cell u0 u1 v0 v1 [pct] [decimals]"""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from frame import load
U, V, Z = load()
a = [float(x) for x in sys.argv[1:]]
CELL, u0, u1, v0, v1 = a[:5]
Q = a[5] if len(a) > 5 else 100
DEC = int(a[6]) if len(a) > 6 else 0
nu, nv = int(round((u1 - u0) / CELL)), int(round((v1 - v0) / CELL))
G = np.full((nv, nu), np.nan)
iu = np.floor((U - u0) / CELL).astype(int); iv = np.floor((V - v0) / CELL).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
key = iv[m] * nu + iu[m]; zz = Z[m]
o = np.argsort(key); key, zz = key[o], zz[o]
br = np.flatnonzero(np.diff(key)) + 1
for k, grp in zip(key[np.r_[0, br]], np.split(zz, br)):
    G[k // nu, k % nu] = np.percentile(grp, Q)
W = 4 + DEC + (1 if DEC else 0)
print("u ->  " + "".join(f"{u0 + i * CELL:<{W * 5}.1f}" for i in range(0, nu, 5)))
for j in range(nv - 1, -1, -1):
    row = "".join(" " * (W - 2) + ". " if np.isnan(g) else f"{g:{W}.{DEC}f}" for g in G[j])
    print(f"v{v0 + j * CELL:6.1f} {row}")
