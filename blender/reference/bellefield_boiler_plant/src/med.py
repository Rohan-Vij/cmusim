# Median-z table in frame TH (deg). usage: med.py TH u0 u1 du v0 v1 dv [stat=med|max|min|n]
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/bellefield_boiler_plant/src/_pts.npy")
TH, u0, u1, du, v0, v1, dv = [float(a) for a in sys.argv[1:8]]
st = sys.argv[8] if len(sys.argv) > 8 else "med"
t = math.radians(TH); c, s = math.cos(t), math.sin(t)
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
print("     v:" + "".join(f"{x:6.1f}" for x in np.arange(v0, v1, dv)))
for a in np.arange(u0, u1, du):
    m = (u >= a) & (u < a + du)
    row = []
    for b in np.arange(v0, v1, dv):
        mm = m & (v >= b) & (v < b + dv)
        if mm.sum() < 2: row.append("     ."); continue
        q = z[mm]
        val = {"med": np.median(q), "max": q.max(), "min": q.min(), "n": len(q)}[st]
        row.append(f"{val:6.1f}")
    print(f"{a:7.1f}" + "".join(row))
