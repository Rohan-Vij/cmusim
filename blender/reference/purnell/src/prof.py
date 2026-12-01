"""max-z (p90) profile: prof.py u|v c0 c1 a0 a1 [step]  (ax=u: profile along u at v in [c0,c1])"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.6
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; c0, c1, a0, a1 = map(float, sys.argv[2:6]); st = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
A, Cc = (U, V) if ax == "u" else (V, U)
sel = (Cc >= c0) & (Cc <= c1)
out = []; a = a0
while a <= a1:
    m = sel & (A >= a) & (A < a + st)
    out.append("%.1f:%s" % (a, ("%.2f" % np.percentile(Z[m], 90)) if m.sum() else "-")); a += st
print(" ".join(out))
