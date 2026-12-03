"""Wall-face point map (windows = gaps): facemap.py N|S|W|E [band 0.35] [step 0.5]  (TH 29.0)"""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
side = sys.argv[1]; band = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35
st = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
W = dict(N=("v", -616.78), S=("v", -626.75), W=("u", 221.20), E=("u", 256.72))[side]
if W[0] == "v":
    k = np.abs(V - W[1]) < band; A = U; a0, a1 = 220.5, 257.5
else:
    k = np.abs(U - W[1]) < band; A = V; a0, a1 = -627.5, -616.0
zs = np.arange(25.0, 37.0 + 1e-6, 0.4)
H, ae, ze = np.histogram2d(A[k], Z[k], [np.arange(a0, a1 + 1e-6, st), zs])
print("z\a    " + "".join("%3d" % (int(a) % 100) if abs(a - round(a)) < 1e-6 else "  ." for a in ae[:-1]))
for j in range(H.shape[1] - 1, -1, -1):
    print("%6.1f " % ze[j] + "".join("%3s" % (int(h) if h else "") for h in H[:, j]))
