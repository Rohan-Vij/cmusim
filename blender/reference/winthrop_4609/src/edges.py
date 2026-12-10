# Roof-edge probe in grid G (TH 4.96): for strips along one axis, the extreme coordinate of roof-level returns.
# usage: python edges.py u|v a0 a1 step zlo zhi c0 c1 [side=min|max]
#   'u a0 a1': strips of constant u? no -> axis = the coordinate we scan along (the edge coordinate we report).
#   e.g. "edges.py u 122 128 1 10.3 10.8 -245 -235 min" -> for v strips 122..128, min u of points with zlo<z<zhi
#   and c0<u<c1.
import json, math, sys, os
import numpy as np
TH = 4.96
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
ax, a0, a1, st, zlo, zhi, c0, c1 = sys.argv[1], *map(float, sys.argv[2:9])
side = sys.argv[9] if len(sys.argv) > 9 else "min"
E, S = (U, V) if ax == "u" else (V, U)   # E = reported edge coordinate, S = strip coordinate
a = a0
while a < a1 - 1e-9:
    k = (S >= a) & (S < a + st) & (Z > zlo) & (Z < zhi) & (E > c0) & (E < c1)
    e = E[k]
    if len(e):
        e = np.sort(e)
        if side == "min":
            print(f"{a:7.2f} n={len(e):4d} min {e[0]:8.2f} 2nd {e[min(1,len(e)-1)]:8.2f} p5 {np.percentile(e,5):8.2f}  z@min {Z[k][np.argmin(E[k])]:.2f}")
        else:
            print(f"{a:7.2f} n={len(e):4d} max {e[-1]:8.2f} 2nd {e[max(-2,-len(e))]:8.2f} p95 {np.percentile(e,95):8.2f}  z@max {Z[k][np.argmax(E[k])]:.2f}")
    else:
        print(f"{a:7.2f} none")
    a += st
