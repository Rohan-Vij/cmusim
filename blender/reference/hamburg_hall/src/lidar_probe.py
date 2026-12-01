"""Lidar probe helper (plain Python, `uv run python` from pipeline/). Rotates REF lidar points into the building
grid frame G (u along TH deg CCW from east, v perpendicular) and prints quick statistics for a box.

    uv run python ../blender/reference/hamburg_hall/src/lidar_probe.py box u0 u1 v0 v1 [zmin]   -> z percentiles + u/v extents
    uv run python ../blender/reference/hamburg_hall/src/lidar_probe.py prof u|v c0 c1 a0 a1 [step] -> max-z profile along one axis
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

TH = 2.07
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
mode = sys.argv[1]
if mode == "box":
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
    print("n", m.sum())
    if m.sum():
        print("z pct 5/50/95/max", np.percentile(Z[m], [5, 50, 95, 100]).round(2))
        print("u range", U[m].min().round(2), U[m].max().round(2), " v range", V[m].min().round(2), V[m].max().round(2))
elif mode == "prof":
    ax = sys.argv[2]
    c0, c1, a0, a1 = map(float, sys.argv[3:7])
    st = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
    A, Cc = (U, V) if ax == "u" else (V, U)
    sel = (Cc >= c0) & (Cc <= c1)
    out = []
    a = a0
    while a <= a1:
        m = sel & (A >= a) & (A < a + st)
        out.append("%.1f:%s" % (a, ("%.2f" % np.percentile(Z[m], 90)) if m.sum() else "-"))
        a += st
    print(" ".join(out))
