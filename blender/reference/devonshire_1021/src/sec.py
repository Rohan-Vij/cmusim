# section: python sec.py axis(u|v) a0 a1 s0 s1 step [TH]  -> for points with axis-coordinate in [a0,a1], list z stats along the other axis
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1021/src/_pts.npy")
OX, OY = 160.0, 165.0
ax = sys.argv[1]; a0, a1, s0, s1, st = map(float, sys.argv[2:7]); TH = float(sys.argv[7]) if len(sys.argv) > 7 else 0.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX; V = -X * s + Y * c + OY
A, S = (U, V) if ax == "u" else (V, U)
m = (A >= a0) & (A <= a1) & (S >= s0) & (S <= s1)
S, Z = S[m], P[m, 2]
for x in np.arange(s0, s1, st):
    k = (S >= x) & (S < x + st)
    if k.sum() == 0: print("%7.2f   -" % x); continue
    z = np.sort(Z[k])
    print("%7.2f n=%3d min %6.2f p10 %6.2f med %6.2f p90 %6.2f max %6.2f" % (x, k.sum(), z[0], np.percentile(z,10), np.median(z), np.percentile(z,90), z[-1]))
