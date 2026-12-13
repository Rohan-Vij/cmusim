# Profiles: python prof.py u|v <fixed> <from> <to> [step] -> p90 (and max) z of returns within +-0.25 of the line, per step.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1020/src/_pts.npy")
OX, OY, TH = 125.0, 180.0, 0.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX; V = -X * s + Y * c + OY; Z = P[:, 2]
ax, fx, a0, a1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
st = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
F, A = (V, U) if ax == "v" else (U, V)   # 'v <val>': fixed v, walk along u
out = []
a = a0
while a < a1:
    k = (np.abs(F - fx) < 0.25) & (A >= a) & (A < a + st)
    out.append(f"{a:.2f}:{Z[k].max():.2f}/{np.median(Z[k]):.2f}({k.sum()})" if k.any() else f"{a:.2f}:-")
    a += st
print(f"{ax}={fx}: " + "  ".join(out))
