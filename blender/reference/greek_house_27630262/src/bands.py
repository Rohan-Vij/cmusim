# Per-band outermost roof point and wall-return median along one side.
#   python bands.py axis(u|v) lo hi step  side(min|max)  q0 q1  [zr]
# axis u: bands along u (for N/S walls, measure v); axis v: bands along v (for E/W walls, measure u)
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/greek_house_27630262/src/_pts.npy")
TH = -23.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
ax, lo, hi, st, side, q0, q1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], float(sys.argv[6]), float(sys.argv[7])
zr = float(sys.argv[8]) if len(sys.argv) > 8 else 29.0
b, q = (u, v) if ax == "u" else (v, u)
for a in np.arange(lo, hi, st):
    m = (b >= a) & (b < a + st) & (q >= q0) & (q <= q1)
    r = q[m & (z > zr)]
    w = q[m & (z > 22.8) & (z < zr - 0.8)]
    if len(r) == 0:
        print(f"{a:7.1f}  no roof"); continue
    e = np.percentile(r, 98 if side == "max" else 2)
    print(f"{a:7.1f} roof edge p98 {e:7.2f} (n {len(r)}, zmax {z[m & (z > zr)].max():.2f})  wall n {len(w):3d} med {np.median(w) if len(w) else float('nan'):7.2f}")
