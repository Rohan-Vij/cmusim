# compact profile: p90 z per bin across (one line). usage: prof2.py name u0 u1 v0 v1 across bin [pct]
import sys, math
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
name = sys.argv[1]; u0, u1, v0, v1 = map(float, sys.argv[2:6]); ax = sys.argv[6]; b = float(sys.argv[7])
pc = float(sys.argv[8]) if len(sys.argv) > 8 else 90
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
a = (u if ax == "u" else v)[m]; zz = z[m]
lo, hi = (u0, u1) if ax == "u" else (v0, v1)
out = []
k = 0
while lo + k * b < hi - 1e-6:
    sel = (a >= lo + k * b) & (a < lo + (k + 1) * b)
    out.append(f"{lo + (k + .5) * b:.1f}:{np.percentile(zz[sel], pc):.1f}" if sel.sum() > 3 else f"{lo + (k + .5) * b:.1f}:-")
    k += 1
print(name, ax, " ".join(out))
