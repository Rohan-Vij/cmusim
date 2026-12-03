# max-z grid of a grid-G box: zgrid.py u0 u1 v0 v1 step [zmin]
import sys
import numpy as np
exec(open(__file__.replace("zgrid.py", "pick.py")).read().split("a = [")[0])
u0, u1, v0, v1, st = [float(x) for x in sys.argv[1:6]]
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -1e9
us = np.arange(u0, u1, st); vs = np.arange(v1, v0, -st)
print("       " + "".join(f"{x:6.1f}" for x in us))
for vv in vs:
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + st) & (v <= vv) & (v > vv - st) & (z > zmin)
        row.append(f"{z[m].max():6.2f}" if m.any() else "     .")
    print(f"{vv:7.1f}" + "".join(row))
