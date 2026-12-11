"""coarse grid in plan frame: uv run python grid2.py u0 u1 v0 v1 step [mode=med|max|min|n|p90]"""
import json, math, sys
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); mode = sys.argv[6] if len(sys.argv) > 6 else "med"
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
U, V, Z = U[m], V[m], P[m, 2]
iu = np.floor((U - u0) / st).astype(int); iv = np.floor((V - v0) / st).astype(int)
nu, nv = int(round((u1 - u0) / st)), int(round((v1 - v0) / st))
print("    v|u " + "".join(f"{u0 + k*st:5.0f}" for k in range(nu)))
for j in range(nv - 1, -1, -1):
    row = []
    for i in range(nu):
        z = Z[(iu == i) & (iv == j)]
        if len(z) == 0: row.append("    .")
        elif mode == "max": row.append(f"{z.max():5.1f}")
        elif mode == "min": row.append(f"{z.min():5.1f}")
        elif mode == "p90": row.append(f"{np.percentile(z,90):5.1f}")
        elif mode == "med": row.append(f"{np.median(z):5.1f}")
        else: row.append(f"{len(z):5d}")
    print(f"{v0 + j*st:7.1f} " + "".join(row))
