# frame B (the bar): TH = -31.0 deg from east. u = x cos + y sin (WNW -> ESE along the bar), v = -x sin + y cos
# (SSW -> NNE, +v = the north/hill side). x = u cos - v sin, y = u sin + v cos.
# usage: frame.py fp | frame.py ras u0 u1 v0 v1 cell [pct] [zmin]
import sys, json, math
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
TH = math.radians(-31.0); C, S = math.cos(TH), math.sin(TH)
def uv(x, y): return x * C + y * S, -x * S + y * C
if sys.argv[1] == "fp":
    r = json.load(open(D / "ref.json"))
    for x, y in r["footprint"][0]:
        u, v = uv(x, y); print(f"({x:8.2f},{y:8.2f}) -> u {u:8.2f} v {v:8.2f}")
    sys.exit()
P = np.load(D / "src" / "_pts.npy")
u, v = uv(P[:, 0], P[:, 1]); z = P[:, 2]
u0, u1, v0, v1, c = map(float, sys.argv[2:7]); pc = float(sys.argv[7]) if len(sys.argv) > 7 else 90
zmin = float(sys.argv[8]) if len(sys.argv) > 8 else -99
k = z > zmin
nu, nv = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
print("v|u   " + "".join(f"{u0 + i * c:>5.0f}" for i in range(nu)))
for j in range(nv - 1, -1, -1):
    va = v0 + j * c
    row = []
    for i in range(nu):
        ua = u0 + i * c
        m = k & (u >= ua) & (u < ua + c) & (v >= va) & (v < va + c)
        row.append(f"{np.percentile(z[m], pc):5.1f}" if m.sum() > 2 else "    .")
    print(f"{va:6.1f}" + "".join(row))
