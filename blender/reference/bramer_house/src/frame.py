"""Bramer House lidar helper in frame G (rotation TH deg, default -23).
   u = x cos + y sin, v = -x sin + y cos   (TH negative -> u runs ESE, v runs NNE)
   python frame.py fp            -> OSM footprint in G
   python frame.py sec v|u a b lo hi   -> cross-section: strip a<=coord<b, other axis lo..hi, z 24..40 char map
   python frame.py min u0 u1 v0 v1     -> cell (0.5 m) min-z map
   python frame.py level u0 u1 v0 v1   -> z percentiles
"""
import json, math, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
P = np.load(HERE / "_pts.npy")
TH = float(os.environ.get("TH", "-23"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
a = sys.argv[1:]
if a[0] == "fp":
    r = json.load(open(HERE.parent / "ref.json"))
    for x, y in r["footprint"][0]:
        print("%.2f %.2f" % (x * c + y * s, -x * s + y * c))
elif a[0] == "sec":
    ax = a[1]; a0, a1, lo, hi = map(float, a[2:6])
    zlo, zhi = float(os.environ.get("ZLO", 24)), float(os.environ.get("ZHI", 42))
    S, T = (V, U) if ax == "v" else (U, V)   # strip on S, plot along T
    k = (S >= a0) & (S < a1) & (T >= lo) & (T < hi)
    st = 0.5
    nz = int((zhi - zlo) / st); nt = int((hi - lo) / st)
    H = np.zeros((nz, nt), int)
    for t, z in zip(T[k], Z[k]):
        i = int((z - zlo) / st); j = int((t - lo) / st)
        if 0 <= i < nz and 0 <= j < nt: H[i, j] += 1
    print("     " + "".join(("%-10d" % (lo + j * st)) if (j % 10 == 0) else "" for j in range(nt)))
    for i in range(nz - 1, -1, -1):
        print("%5.1f " % (zlo + i * st) + "".join("#" if q > 2 else ("+" if q > 0 else ".") for q in H[i]))
elif a[0] == "min":
    u0, u1, v0, v1 = map(float, a[1:5]); st = float(os.environ.get("ST", 1.0))
    print("      " + "".join("%4d" % (int(u0 + j * st) % 1000) for j in range(int((u1 - u0) / st))))
    for v in np.arange(v1 - st, v0 - 1e-6, -st):
        row = ""
        for u in np.arange(u0, u1 - 1e-6, st):
            k = (U >= u) & (U < u + st) & (V >= v) & (V < v + st)
            row += "   ." if k.sum() == 0 else "%4.1f" % (Z[k].min() - 20) if False else ("%4d" % round((Z[k].min() - 20) * 1)) 
        print("%6.1f" % v + row)
elif a[0] == "level":
    u0, u1, v0, v1 = map(float, a[1:5])
    zlo, zhi = float(os.environ.get("ZLO", -1e9)), float(os.environ.get("ZHI", 1e9))
    k = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Z > zlo) & (Z < zhi)
    print("n", k.sum(), "pct 5/25/50/75/95", np.percentile(Z[k], [5, 25, 50, 75, 95]).round(2) if k.sum() else "-")
