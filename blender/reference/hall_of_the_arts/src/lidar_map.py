"""Print the footprint and an ASCII max-height map of the REF lidar in the campus grid frame G (TH = -15.04 deg).
    uv run python ../blender/reference/hall_of_the_arts/src/lidar_map.py [cell] [u0 u1 v0 v1]
"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.04
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
fp = r["footprint"][0]
print("footprint (u, v):")
for x, y in fp:
    print("  %.2f %.2f" % (x * c + y * s, -x * s + y * c))
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
if len(sys.argv) > 5:
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
else:
    u0, u1, v0, v1 = U.min(), U.max(), V.min(), V.max()
nu, nv = int((u1 - u0) / cell) + 1, int((v1 - v0) / cell) + 1
g = np.full((nv, nu), np.nan)
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
iu = ((U[m] - u0) / cell).astype(int); iv = ((V[m] - v0) / cell).astype(int)
for a, b, z in zip(iu, iv, Z[m]):
    if np.isnan(g[b, a]) or z > g[b, a]:
        g[b, a] = z
print("u0 %.1f cell %.1f; rows from v=%.1f down; values = round(z) - 20 (base36)" % (u0, cell, v1))
digs = "0123456789abcdefghijklmnopqrstuvwxyz"
for b in range(nv - 1, -1, -1):
    row = "".join("." if np.isnan(z) else digs[max(0, min(35, int(round(z)) - 20))] for z in g[b])
    print("%7.1f %s" % (v0 + b * cell, row))
