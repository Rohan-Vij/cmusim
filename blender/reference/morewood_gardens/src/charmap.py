"""Prints a 1 m character map of lidar p90 z in the grid frame G (char = int((z - ZB)/ZS) in base 36, '.' = no points).
    uv run python ../blender/reference/morewood_gardens/src/charmap.py u0 u1 v0 v1 [step] [zbase] [zstep]"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -24.3
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); st = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
ZB = float(sys.argv[6]) if len(sys.argv) > 6 else 10.0; ZS = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
D = "0123456789abcdefghijklmnopqrstuvwxyz"
print("      " + "".join(str(int(u0 + i * st) // 10 % 10) if int(u0 + i * st) % 10 == 0 else " " for i in range(int((u1 - u0) / st))))
v = v1
while v > v0:
    row = []
    sel = (V >= v - st) & (V < v)
    u = u0
    while u < u1:
        m = sel & (U >= u) & (U < u + st)
        row.append(D[max(0, min(35, int((np.percentile(Z[m], 90) - ZB) / ZS)))] if m.sum() else ".")
        u += st
    print("%5.0f " % (v - st) + "".join(row))
    v -= st
