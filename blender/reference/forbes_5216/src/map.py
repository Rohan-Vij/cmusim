# Height map (p50 per cell, in decimetres above 19.76 m) of src/_pts.npy over a window of grid G.
#   map.py u0 u1 v0 v1 [cell] [stat: p50|max|min]
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5216/src/_pts.npy")
u, v, h = P[:, 0], P[:, 1], P[:, 2]
u0, u1, v0, v1 = [float(a) for a in sys.argv[1:5]]
c = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
st = sys.argv[6] if len(sys.argv) > 6 else "p50"
print("      " + "".join("%4.1f" % (u0 + i * c) if i % 2 == 0 else "    " for i in range(int((u1 - u0) / c))))
for j in range(int((v1 - v0) / c) - 1, -1, -1):
    vb = v0 + j * c
    row = "%5.1f " % vb
    for i in range(int((u1 - u0) / c)):
        ub = u0 + i * c
        k = (u >= ub) & (u < ub + c) & (v >= vb) & (v < vb + c)
        if not k.any():
            row += "   ."
        else:
            z = {"p50": np.median, "max": np.max, "min": np.min}[st](h[k])
            row += "%4d" % round(z * 10)
    print(row)
