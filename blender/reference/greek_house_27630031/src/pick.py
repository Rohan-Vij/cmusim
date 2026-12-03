# List / summarize raw lidar points in a grid-G box: pick.py u0 u1 v0 v1 [z0 z1] [--list]
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(-24.3)), math.sin(math.radians(-24.3))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
a = [float(x) for x in sys.argv[1:] if not x.startswith("--")]
u0, u1, v0, v1 = a[:4]; z0, z1 = (a[4], a[5]) if len(a) > 5 else (-1e9, 1e9)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= z0) & (z < z1)
print("n", m.sum())
if m.sum():
    q = np.percentile(z[m], [0, 5, 25, 50, 75, 95, 100]); print("z pct 0/5/25/50/75/95/100", np.round(q, 2))
    print("u", round(u[m].min(), 2), round(u[m].max(), 2), " v", round(v[m].min(), 2), round(v[m].max(), 2))
if "--list" in sys.argv:
    for i in np.argsort(z[m])[::-1][:60]:
        print(f"  u {u[m][i]:7.2f} v {v[m][i]:7.2f} z {z[m][i]:6.2f}")
