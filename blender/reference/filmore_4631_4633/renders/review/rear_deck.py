"""Is the z 4-6 layer behind 4631 a deck? z histogram, ground-return share, plane fit. python -I rear_deck.py"""
import json, math
import numpy as np
r = json.load(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4631_4633/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
TH = math.radians(6.08); c, s = math.cos(TH), math.sin(TH)
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
for name, (u0, u1, v0, v1) in {"behind 4631 canopy (v 80.7-83.5)": (-156.5, -150.5, 80.7, 83.5),
                               "under 4631 canopy (v 79.6-80.6)": (-155.4, -150.5, 79.6, 80.6),
                               "W of 4631 rear (u -158..-156.5, v 79.6-83)": (-158.0, -156.5, 79.6, 83.0),
                               "behind 4633 (v 82-85)": (-149.5, -144.2, 82.0, 85.0)}.items():
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    zz = z[m]
    print(f"== {name}: {m.sum()} returns, ground(<0.0) {np.sum(zz < 0.0)}")
    h, e = np.histogram(zz, bins=np.arange(-2, 9, 0.5))
    print("   ", " ".join(f"{e[i]:.1f}:{h[i]}" for i in range(len(h)) if h[i]))
    k = m & (z > 3.8) & (z < 6.5)
    if k.sum() > 10:
        A = np.c_[np.ones(k.sum()), u[k], v[k]]; co, *_ = np.linalg.lstsq(A, z[k], rcond=None)
        res = z[k] - A @ co
        print(f"    plane fit z 3.8-6.5: z = {co[0]:.2f} + {co[1]:.3f} u + {co[2]:.3f} v, med|res| {np.median(abs(res)):.2f}, n {k.sum()}")
        lo = m & (z > 3.8) & (z < 4.9)
        print(f"    z 3.8-4.9 band: n {lo.sum()} median {np.median(z[lo]):.2f} u {u[lo].min():.1f}..{u[lo].max():.1f} v {v[lo].min():.1f}..{v[lo].max():.1f}")
