# fit.py edge ax side a0 a1 zlo zhi lo hi [v] -> per-1 m slice extreme of axis ax (u|v) over other-axis a0..a1
# fit.py angle ax side a0 a1 zlo zhi lo hi    -> sweep TH -21..-17, spread of the edge per angle
import sys
import numpy as np
from common_frame import uvz, TH


def edge(th, ax, side, a0, a1, zlo, zhi, lo, hi, step=1.0):
    u, v, z = uvz(th)
    A, B = (u, v) if ax == "u" else (v, u)
    m = (B >= a0) & (B < a1) & (z >= zlo) & (z < zhi) & (A >= lo) & (A < hi)
    vals = []
    for b in np.arange(a0, a1, step):
        mm = m & (B >= b) & (B < b + step)
        if mm.sum():
            vals.append((b, A[mm].min() if side == "min" else A[mm].max()))
    return np.array(vals)


ax, side = sys.argv[2], sys.argv[3]
a0, a1, zlo, zhi, lo, hi = [float(x) for x in sys.argv[4:10]]
if sys.argv[1] == "edge":
    vals = edge(TH, ax, side, a0, a1, zlo, zhi, lo, hi)
    if len(vals):
        print("n", len(vals), "p10/50/90", np.round(np.percentile(vals[:, 1], [10, 50, 90]), 2))
        if len(sys.argv) > 10:
            for b, a in vals:
                print(f"  {b:8.1f} {a:8.2f}")
else:
    for th in np.arange(-21, -17, 0.25):
        vals = edge(th, ax, side, a0, a1, zlo, zhi, lo, hi)
        if len(vals) > 3:
            q = np.percentile(vals[:, 1], [10, 50, 90])
            print(f"{th:7.2f} n {len(vals)} p10-90 {q[2]-q[0]:.2f} med {q[1]:.2f}")
