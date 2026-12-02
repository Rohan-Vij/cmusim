"""Roof-edge finder in the G frame (TH from env TH, default -15.5). Run from anywhere:

    python edges.py "<axis> <inside> <outside> <c0> <c1> <step> <zmin>" ...

axis u: for each band c..c+step of v between c0 and c1, walk u from `inside` toward `outside` in 0.25 m steps and
report the last 0.25 m slot that still has a point above zmin (the roof edge seen from inside). axis v: the same
with u and v swapped. Prints each band and a line fit edge = a + b*c (b gives the rotation error in radians).
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

TH = float(os.environ.get("TH", "-15.5"))
D = Path(__file__).resolve().parent
P = np.load(D / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
for spec in sys.argv[1:]:
    ax, *nums = spec.split()
    ins, outs, c0, c1, st, zmin = map(float, nums)
    A, C = (U, V) if ax == "u" else (V, U)
    d = 1 if outs > ins else -1
    rows = []
    cc = c0
    while cc < c1 - 1e-9:
        m = (C >= cc) & (C < cc + st) & (Z >= zmin) & (A >= min(ins, outs)) & (A <= max(ins, outs))
        a = A[m]
        edge = None
        x = ins
        while (x - outs) * d < 0:
            sl = (a >= min(x, x + 0.25 * d)) & (a < max(x, x + 0.25 * d))
            if sl.any():
                edge = (x + 0.25 * d) if d > 0 else x - 0.25
                edge = a[sl].max() if d > 0 else a[sl].min()
            else:
                # stop at the first gap of 0.75 m
                gap = (a >= min(x, x + 0.75 * d)) & (a < max(x, x + 0.75 * d))
                if not gap.any():
                    break
            x += 0.25 * d
        rows.append((cc + st / 2, edge))
        cc += st
    ok = [(cc, e) for cc, e in rows if e is not None]
    print("== %s" % spec)
    print("   " + " ".join("%.1f:%s" % (cc, "%.2f" % e if e is not None else "-") for cc, e in rows))
    if len(ok) >= 3:
        x = np.array([o[0] for o in ok]); y = np.array([o[1] for o in ok])
        b, a0 = np.polyfit(x, y, 1)
        print("   fit edge = %.3f + %.5f*c (rot %.2f deg)  median %.2f  p25 %.2f p75 %.2f" % (
            a0, b, math.degrees(math.atan(b)), np.median(y), np.percentile(y, 25), np.percentile(y, 75)))
