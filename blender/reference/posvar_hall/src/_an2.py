import json, math, sys
import numpy as np
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
Z = np.load(R + "src/_grid05.npy"); m = json.load(open(R + "src/_grid05.json"))
u0, v0, g = m["u0"], m["v0"], m["g"]
def box(ua, ub, va, vb):
    i0, i1 = int((ua - u0) / g), int((ub - u0) / g); j0, j1 = int((va - v0) / g), int((vb - v0) / g)
    return Z[j0:j1, i0:i1]
def hist(name, ua, ub, va, vb, step=0.5):
    b = box(ua, ub, va, vb); z = b[~np.isnan(b)]
    if len(z) == 0: print(name, "empty"); return
    h, e = np.histogram(z, bins=np.arange(math.floor(z.min()), math.ceil(z.max()) + step, step))
    top = sorted(zip(h, e[:-1]), reverse=True)[:6]
    print(f"{name:12s} n={len(z):6d} fill={len(z)/b.size:.2f} med={np.median(z):.2f} p5={np.percentile(z,5):.2f} p95={np.percentile(z,95):.2f} modes:", [(round(float(a), 1), int(c)) for c, a in top])
for a in sys.argv[1:]:
    p = a.split(","); hist(p[0], *map(float, p[1:]))
