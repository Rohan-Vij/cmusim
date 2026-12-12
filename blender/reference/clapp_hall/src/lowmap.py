"""Clapp Hall: map of a z window in grid G (TH 43.2) at res; char = digit of (z - zbase)/step. uv run python lowmap.py u0 u1 v0 v1 res zlo zhi step"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = 43.2
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, res, zlo, zhi, st = map(float, sys.argv[1:9])
nu, nv = int((u1 - u0) / res), int((v1 - v0) / res)
iu = ((U - u0) / res).astype(int); iv = ((V - v0) / res).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
top = np.full((nv, nu), np.nan)
np.fmax.at(top, (iv[m], iu[m]), Z[m])
print("       " + "".join(("|" if abs(((u0 + i * res) / 5) - round((u0 + i * res) / 5)) < 1e-6 else " ") for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = ""
    for i in range(nu):
        z = top[j, i]
        if np.isnan(z): row += "."
        elif z < zlo: row += "_"
        elif z >= zhi: row += "#"
        else: row += "0123456789abcdefghijklmnopqrstuvwxyz"[int((z - zlo) / st)]
    print("%6.2f " % (v0 + j * res) + row)
print("u0", u0, "res", res, "z", zlo, "+ k*", st)
