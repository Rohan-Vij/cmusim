"""Clapp Hall: character map of the lidar top surface in grid G (TH 43.2), one char per cell.
uv run python charmap.py u0 u1 v0 v1 res   (from pipeline/)"""
import json, math, sys
from pathlib import Path
import numpy as np
import os
TH = float(os.environ.get("TH", 43.2))
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, res = map(float, sys.argv[1:6])
BANDS = [(11.5, 14.5, '1'), (14.5, 16.0, 'a'), (16.0, 17.2, '2'), (17.2, 19.0, 'b'), (19.0, 21.8, '3'), (21.8, 23.0, 'c'),
         (23.0, 24.2, '4'), (24.2, 25.1, 'd'), (25.1, 26.2, '5'), (26.2, 27.8, 'e'), (27.8, 29.5, '6'), (29.5, 31.5, 'f'),
         (31.5, 33.5, '7'), (33.5, 99, '8')]
nu, nv = int((u1 - u0) / res), int((v1 - v0) / res)
iu = ((U - u0) / res).astype(int); iv = ((V - v0) / res).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
top = np.full((nv, nu), np.nan)
for a, b, z in zip(iv[m], iu[m], Z[m]):
    if not (top[a, b] >= z): top[a, b] = z
hdr = "".join(("|" if (u0 + i * res) % 5 == 0 else " ") for i in range(nu))
print("       " + hdr)
for j in range(nv - 1, -1, -1):
    row = []
    for i in range(nu):
        z = top[j, i]
        ch = '.'
        if not np.isnan(z):
            for a, b, k in BANDS:
                if a <= z < b: ch = k
        row.append(ch)
    print("%6.1f " % (v0 + j * res) + "".join(row))
print("u0 %.1f res %.2f ; bands %s" % (u0, res, " ".join("%s=%g-%g" % (k, a, b) for a, b, k in BANDS)))
