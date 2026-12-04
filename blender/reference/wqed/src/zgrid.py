# Print a max-z grid of the REF lidar points in the building grid G (rotated TH deg CCW from world).
# usage: python zgrid.py u0 u1 v0 v1 [cell] [zmin]
import json, sys, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = 1.30
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/wqed/src/_pts.npy")
U = P[:, 0] * c_ + P[:, 1] * s_
V = -P[:, 0] * s_ + P[:, 1] * c_
u0, u1, v0, v1 = [float(a) for a in sys.argv[1:5]]
c = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (P[:, 2] > zmin)
nx, ny = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
G = np.full((ny, nx), np.nan)
ii = ((U[m] - u0) / c).astype(int); jj = ((V[m] - v0) / c).astype(int); zz = P[m, 2]
for i, j, z in zip(ii, jj, zz):
    if 0 <= i < nx and 0 <= j < ny:
        G[j, i] = z if np.isnan(G[j, i]) else max(G[j, i], z)
print("       " + "".join(f"{int(math.floor(u0 + i * c)) % 100:>3d}" if i % 5 == 0 else "   " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    print(f"{v0 + j * c:6.1f} " + "".join("  ." if np.isnan(v) else f"{int(round(v)):3d}" for v in G[j]))
