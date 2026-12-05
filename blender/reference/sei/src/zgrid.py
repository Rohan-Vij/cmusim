# Print a grid of the REF lidar points (stat per cell) in a frame rotated TH deg CCW from world.
# usage: python zgrid.py u0 u1 v0 v1 [cell] [zmin] [stat: max|p50|min|n] [TH]
import sys, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/sei/src/_pts.npy")
a = sys.argv[1:]
u0, u1, v0, v1 = [float(x) for x in a[:4]]
c = float(a[4]) if len(a) > 4 else 1.0
zmin = float(a[5]) if len(a) > 5 else -99
stat = a[6] if len(a) > 6 else "max"
TH = float(a[7]) if len(a) > 7 else 0.0
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_
V = -P[:, 0] * s_ + P[:, 1] * c_
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (P[:, 2] > zmin)
nx, ny = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
ii = ((U[m] - u0) / c).astype(int); jj = ((V[m] - v0) / c).astype(int); zz = P[m, 2]
cells = {}
for i, j, z in zip(ii, jj, zz):
    if 0 <= i < nx and 0 <= j < ny:
        cells.setdefault((j, i), []).append(z)
print("       " + "".join(f"{int(math.floor(u0 + i * c)) % 1000:>4d}" if i % 5 == 0 else "    " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    row = ""
    for i in range(nx):
        L = cells.get((j, i))
        if not L: row += "   ."; continue
        v = {"max": max(L), "min": min(L), "p50": float(np.median(L)), "n": len(L)}[stat]
        row += f"{v:4.0f}" if stat == "n" else f"{v:4.0f}"
    print(f"{v0 + j * c:6.1f} " + row)
