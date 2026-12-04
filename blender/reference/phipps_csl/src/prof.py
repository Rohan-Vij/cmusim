# profile of a percentile of z in frame B. usage: prof.py u0 u1 v0 v1 axis(u|v) bin [pct]
import sys, math, numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH = math.radians(-31.0); C, S = math.cos(TH), math.sin(TH)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C; z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); ax = sys.argv[5]; b = float(sys.argv[6])
pc = float(sys.argv[7]) if len(sys.argv) > 7 else 50
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
a = (u if ax == "u" else v)[m]; zz = z[m]
lo, hi = (u0, u1) if ax == "u" else (v0, v1)
out = []; k = 0
while lo + k * b < hi - 1e-6:
    s = (a >= lo + k * b) & (a < lo + (k + 1) * b)
    out.append(f"{lo + (k + .5) * b:.2f}:{np.percentile(zz[s], pc):.2f}({s.sum()})" if s.sum() > 2 else f"{lo + (k + .5) * b:.2f}:-")
    k += 1
print("\n".join(out))
