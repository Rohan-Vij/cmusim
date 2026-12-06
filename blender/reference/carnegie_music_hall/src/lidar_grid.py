"""1 m point grid in the plan frame: max z per cell, or 'r' = p90-p10 spread (trees are rough). Run from pipeline/.
uv run python ../blender/reference/carnegie_music_hall/src/lidar_grid.py u0 u1 v0 v1 [max|med|spread|n] [TH, default 18.5]"""
import json, math, sys
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
u0, u1, v0, v1 = map(float, sys.argv[1:5]); mode = sys.argv[5] if len(sys.argv) > 5 else "max"
TH = math.radians(float(sys.argv[6]) if len(sys.argv) > 6 else 18.5); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
U, V, Z = U[m], V[m], P[m, 2]
iu = np.floor(U - u0).astype(int); iv = np.floor(V - v0).astype(int)
nu, nv = int(u1 - u0), int(v1 - v0)
print("    v|u " + "".join(f"{u0 + k:5.0f}" for k in range(nu)))
for j in range(nv - 1, -1, -1):
    row = []
    for i in range(nu):
        z = Z[(iu == i) & (iv == j)]
        if len(z) == 0: row.append("    .")
        elif mode == "max": row.append(f"{z.max():5.1f}")
        elif mode == "med": row.append(f"{np.median(z):5.1f}")
        elif mode == "spread": row.append(f"{np.percentile(z,90)-np.percentile(z,10):5.1f}")
        else: row.append(f"{len(z):5d}")
    print(f"{v0 + j:7.0f} " + "".join(row))
