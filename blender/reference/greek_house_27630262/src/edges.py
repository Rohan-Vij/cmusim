# Edge finder: for a strip, histogram the outermost roof points (z > zr) and wall-face returns (z in zw0..zw1)
# along the perpendicular axis.  python edges.py axis(u|v) a0 a1 lo hi [zr]
#   axis u: histogram along u, restricted to v in a0..a1 ; axis v: along v, restricted to u in a0..a1
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/greek_house_27630262/src/_pts.npy")
TH = -23.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
ax, a0, a1, lo, hi = sys.argv[1], *map(float, sys.argv[2:6])
zr = float(sys.argv[6]) if len(sys.argv) > 6 else 29.0
ZW0 = float(sys.argv[7]) if len(sys.argv) > 7 else 22.8
q, o = (u, v) if ax == "u" else (v, u)
m = (o >= a0) & (o <= a1) & (q >= lo) & (q <= hi)
bins = np.arange(lo, hi + 0.1, 0.1)
for b in bins:
    k = m & (q >= b) & (q < b + 0.1)
    roof = (k & (z > zr)).sum()
    wall = (k & (z > ZW0) & (z < zr - 0.8)).sum()
    zz = z[k & (z > zr)]
    print(f"{b:7.1f} roof {roof:4d} {'' if roof == 0 else f'(z {zz.min():.2f}-{zz.max():.2f})':18s} wall {wall:4d} " + "#" * min(wall, 60))
