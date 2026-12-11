# z-max / count maps of the lidar points in grid G (rotated TH about O); plain python on src/_pts.npy.
import math, sys, json
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devon_1094/src/_pts.npy")
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -23.55
OX, OY = 380.0, 22.7
def toG(x, y, th=TH):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = x - OX, y - OY
    return X * c + Y * s + OX, -X * s + Y * c + OY
U, V = toG(P[:, 0], P[:, 1])
Z = P[:, 2]
ref = json.load(open(ROOT + "/blender/reference/devon_1094/ref.json"))
fp = np.array(ref["footprint"][0])
fu, fv = toG(fp[:, 0], fp[:, 1])
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
u0, u1, v0, v1 = 362, 398, 5, 41
if len(sys.argv) > 2:
    u0, u1, v0, v1 = map(float, sys.argv[2].split(","))
step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
us = np.arange(u0, u1, step); vs = np.arange(v0, v1, step)
print("      " + "".join(f"{u:6.1f}" for u in us))
for v in vs[::-1]:
    row = f"{v:6.1f}"
    for u in us:
        m = (U >= u) & (U < u + step) & (V >= v) & (V < v + step)
        row += f"{Z[m].max():6.1f}" if m.any() else "     ."
    print(row)
