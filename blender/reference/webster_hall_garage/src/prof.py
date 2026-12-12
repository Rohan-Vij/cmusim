# Edge profile in frame G (analysis only): along axis ('u' or 'v') from a0 to a1 in steps of st, within the band
# b0..b1 of the other axis, prints n / p10 / p50 / max of the returns in each slice.
#   python src/prof.py u|v a0 a1 b0 b1 [st] [zmin]
import sys
import numpy as np
from uvgrid import U, V, Z
ax, a0, a1, b0, b1 = sys.argv[1], *[float(a) for a in sys.argv[2:6]]
st = float(sys.argv[6]) if len(sys.argv) > 6 else 0.25
zmin = float(sys.argv[7]) if len(sys.argv) > 7 else -99
A, B = (U, V) if ax == "u" else (V, U)
for a in np.arange(a0, a1, st):
    m = (A >= a) & (A < a + st) & (B >= b0) & (B < b1) & (Z > zmin)
    if m.sum():
        z = Z[m]
        print(f"{ax} {a:7.2f} n{m.sum():4d} p10 {np.percentile(z,10):6.2f} p50 {np.median(z):6.2f} max {z.max():6.2f}")
    else:
        print(f"{ax} {a:7.2f} -")
