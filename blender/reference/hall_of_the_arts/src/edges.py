"""Roof-edge finder (plain Python, `uv run python` from pipeline/): for strips across an edge, prints the outermost
point coordinate (p1/p99 of points above zmin) so wall/eave lines can be read off.
    uv run python ../blender/reference/hall_of_the_arts/src/edges.py u|v lo hi c0 c1 step zmin   (ax = axis of the edge coordinate)
"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.04
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; lo, hi, c0, c1, st, zmin = map(float, sys.argv[2:8])
A, C = (U, V) if ax == "u" else (V, U)
x = c0
while x < c1:
    m = (C >= x) & (C < x + st) & (A >= lo) & (A <= hi) & (Z >= zmin)
    if m.sum() > 3:
        print("%s %.1f..%.1f  n %4d  min %.2f p2 %.2f  p98 %.2f max %.2f  zmed %.2f" % ("v" if ax == "u" else "u", x, x + st, m.sum(), A[m].min(), np.percentile(A[m], 2), np.percentile(A[m], 98), A[m].max(), np.median(Z[m])))
    x += st
