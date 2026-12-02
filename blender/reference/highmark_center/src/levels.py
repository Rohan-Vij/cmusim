"""Highmark Center: 1 m G-frame level map from the REF points (max z per cell), TH=-15.5.
uv run python levels.py u0 u1 v0 v1 [mode]   mode: pts (default, max of points) | dsm | dem
Characters: . none/ground, z bands listed in the legend."""
import json, math, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]
r = json.load(open(H / "ref.json"))
P = np.load(H / "src/_pts.npy")
TH = math.radians(-15.5); C, S = math.cos(TH), math.sin(TH)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); mode = sys.argv[5] if len(sys.argv) > 5 else "pts"
B = [(24, '1'), (27, '2'), (29, '3'), (31, '4'), (32.5, '5'), (33.3, '6'), (34.2, 'C'), (35, '7'), (36.2, '8'), (37.2, 'N'),
     (37.75, 'f'), (38.15, 'g'), (38.6, 'G'), (40, 'h'), (99, 'T')]
def ch(z):
    if z is None or np.isnan(z): return '.'
    for t, c in B:
        if z < t: return c
    return 'T'
D = r[mode] if mode in ("dsm", "dem") else None
def samp(u, v):
    x, y = u * C - v * S, u * S + v * C
    i, j = int(math.floor((x - D["x0"]) / D["cell"])), int(math.floor((y - D["y0"]) / D["cell"]))
    return D["z"][j * D["nx"] + i] if 0 <= i < D["nx"] and 0 <= j < D["ny"] else None
if mode == "pts":
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    iu = ((U[m] - u0)).astype(int); iv = ((V[m] - v0)).astype(int)
    img = np.full((int(v1 - v0), int(u1 - u0)), np.nan)
    o = np.argsort(Z[m]); img[iv[o], iu[o]] = Z[m][o]
print("legend", " ".join(f"{c}<{t}" for t, c in B))
print("       " + "".join(str(int(u0 + k) // 10 % 10) if (int(u0 + k)) % 10 == 0 else ' ' for k in range(int(u1 - u0))))
for jv in range(int(v1 - v0) - 1, -1, -1):
    vv = v0 + jv
    if mode == "pts":
        row = "".join(ch(img[jv, k]) for k in range(int(u1 - u0)))
    elif mode == "dem":
        row = " ".join("%4.1f" % (samp(u0 + k + .5, vv + .5) or 0) for k in range(0, int(u1 - u0), 4))
    else:
        row = "".join(ch(samp(u0 + k + .5, vv + .5)) for k in range(int(u1 - u0)))
    print("%6.0f " % vv + row)
