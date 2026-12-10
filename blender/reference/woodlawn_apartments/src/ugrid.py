# Lidar grid in the building frame G (rotated TH deg CCW from world): u = x cos + y sin, v = -x sin + y cos.
# usage: python ugrid.py u0 u1 v0 v1 cell [stat] [zmin] [zmax]   stat = max|p50|min|n|spread|p90
import json, math, sys
import numpy as np
TH = 29.1
import os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
a = sys.argv[1:]
u0, u1, v0, v1, c = map(float, a[:5]); st = a[5] if len(a) > 5 else "max"
zmin = float(a[6]) if len(a) > 6 else -99; zmax = float(a[7]) if len(a) > 7 else 999
k = (Z >= zmin) & (Z <= zmax); U, V, Z = U[k], V[k], Z[k]
nx, ny = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
print("       " + "".join(f"{u0 + i * c:6.1f}" if i % 2 == 0 else "      " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    vv = v0 + j * c
    row = []
    for i in range(nx):
        uu = u0 + i * c
        m = (U >= uu) & (U < uu + c) & (V >= vv) & (V < vv + c)
        z = Z[m]
        if len(z) == 0: row.append("     ."); continue
        v = {"max": z.max(), "p50": np.median(z), "min": z.min(), "n": len(z), "p90": np.percentile(z, 90),
             "spread": np.percentile(z, 90) - np.percentile(z, 10)}[st]
        row.append(f"{v:6.1f}" if st != "n" else f"{int(v):6d}")
    print(f"{vv:7.1f}" + "".join(row))
