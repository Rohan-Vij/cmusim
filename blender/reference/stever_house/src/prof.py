"""prof.py axis(u|v) a0 a1 step  c0 c1 [zlo] : z percentiles of points binned along axis, other coord in [c0,c1]"""
import numpy as np, math, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy")); import os; TH = float(os.environ.get("TH", 2.2))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; a0, a1, st, c0, c1 = map(float, sys.argv[2:7]); zlo = float(sys.argv[7]) if len(sys.argv) > 7 else 25
A, B = (U, V) if ax == "u" else (V, U)
for a in np.arange(a0, a1, st):
    k = (A >= a) & (A < a + st) & (B >= c0) & (B <= c1) & (Z > zlo)
    if k.sum(): print("%s %.2f n=%4d  p10 %.2f p50 %.2f p90 %.2f max %.2f" % (ax, a, k.sum(), *np.percentile(Z[k], [10, 50, 90]), Z[k].max()))
