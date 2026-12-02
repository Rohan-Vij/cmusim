"""Raw-point wall-line finder.  uv run python edges.py [--th T] <axis u|v> <c0> <c1> <a0> <a1> <zmin> <zmax>
For points with z in [zmin, zmax] inside band c in [c0, c1], print the 1/2/5 % and 95/98/99 % quantiles of axis a
restricted to [a0, a1] (the wall lines on either side), per 2 m slice of the band."""
import json, math, sys
from pathlib import Path
import numpy as np
a = sys.argv[1:]
TH = 19.0
if a[0] == "--th":
    TH = float(a[1]); a = a[2:]
ax = a[0]; c0, c1, a0, a1, zmin, zmax = map(float, a[1:7])
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
A, C = (U, V) if ax == "u" else (V, U)
x = c0
while x < c1 - 1e-9:
    m = (C >= x) & (C < x + 2) & (A >= a0) & (A <= a1) & (Z >= zmin) & (Z <= zmax)
    if m.sum() > 5:
        q = np.percentile(A[m], [0, 1, 2, 5, 95, 98, 99, 100])
        print("%s %6.1f..%6.1f n %4d  low %s   high %s" % ("v" if ax == "u" else "u", x, x + 2, m.sum(),
              " ".join("%.2f" % t for t in q[:4]), " ".join("%.2f" % t for t in q[4:])))
    x += 2
