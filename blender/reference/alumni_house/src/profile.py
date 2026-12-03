# Roof profiles from raw points (grid G, TH = -11.76): median / p90 z per 0.25 m bin across a slope.
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = -11.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/alumni_house/src/_pts.npy")
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]

def prof(name, a, b, alo, ahi, blo_list, step=0.25):
    print("===", name)
    for k in np.arange(alo, ahi, step):
        m = (a >= k) & (a < k + step) & np.any([(b >= lo) & (b < hi) for lo, hi in blo_list], axis=0)
        if m.sum() >= 3:
            print(f"  {k + step / 2:7.2f} n={m.sum():3d} p10={np.percentile(z[m], 10):6.2f} p50={np.median(z[m]):6.2f} p90={np.percentile(z[m], 90):6.2f}")

# main S slope across v, u strips clear of dormers (gaps between dormers) and chimneys
prof("main S slope (u gaps)", v, u, 23.8, 30.6, [(285.6, 286.8), (290.2, 291.4), (283.3, 283.6), (294.0, 294.6)])
prof("main S slope (all u 283-295)", v, u, 23.8, 30.6, [(283.0, 295.0)])
prof("main N slope (W part u 282.5-284.5)", v, u, 29.6, 36.4, [(282.5, 284.5)])
prof("main N slope (E part u 293.5-295)", v, u, 29.6, 36.4, [(293.0, 295.2)])
prof("wing across u (v 34.5-36.5)", u, v, 280.6, 297.0, [(34.5, 36.5)])
prof("wing across u (v 39.4-40.6)", u, v, 280.6, 297.0, [(39.4, 40.6)])
prof("wing ridge along v (u 288.6-289.1)", v, u, 29.0, 42.0, [(288.6, 289.1)])
