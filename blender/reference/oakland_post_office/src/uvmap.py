# ASCII map in grid G (0.5 m cells, max z, tenths shown as one char band) + footprint corners in u,v.
import json, sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import to_uv
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
r = json.load(open(B + "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
u, v = to_uv(P[:, 0], P[:, 1])
fp = np.array(r["footprint"][0])
for p in fp:
    print("corner", p, np.round(to_uv(*p), 2))
U0, U1, V0, V1, C = [float(a) for a in sys.argv[1:6]] if len(sys.argv) > 5 else (-845, -795, -10, 45, 1.0)
m = (u > U0) & (u < U1) & (v > V0) & (v < V1)
uu, vv, zz = u[m], v[m], P[m, 2]
print("u cols from", U0, "step", C)
for vb in np.arange(V1, V0, -C):
    row = ""
    for ub in np.arange(U0, U1, C):
        k = (uu >= ub) & (uu < ub + C) & (vv >= vb - C) & (vv < vb)
        row += " %4.1f" % zz[k].max() if k.any() else "    ."
    print("%6.1f%s" % (vb, row))
