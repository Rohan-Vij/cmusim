# Wall returns vs eave line per side (grid G TH=5.5). Wall points: z 8..20 (below eaves at ~22).
import math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
TH, OX, OY = 5.5, -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
x, y, z = P.T
u = (x - OX) * c + (y - OY) * s
v = -(x - OX) * s + (y - OY) * c
W = (z > 8) & (z < 20.5)
E = (z > 20.5) & (z < 23.5)
def side(name, along, across, lo, hi, a0, a1, step=4):
    for q in np.arange(lo, hi, step):
        mb = (along >= q) & (along < q + step) & (across > a0) & (across < a1)
        w, e = across[mb & W], across[mb & E]
        ws = "n=%3d p10 %.2f p50 %.2f p90 %.2f" % (len(w), *np.percentile(w, [10, 50, 90])) if len(w) > 4 else "n=%3d" % len(w)
        es = "eave n=%3d min %.2f max %.2f" % (len(e), e.min(), e.max()) if len(e) else ""
        print("  %s %6.1f  wall %s | %s" % (name, q + step / 2, ws, es))
print("NORTH (across=v, outer near 43)"); side("N", u, v, -24, 28, 40, 46)
print("EAST (across=u, outer near 28)"); side("E", v, u, -46, 43, 25, 31)
print("SOUTH (across=v, outer near -47)"); side("S", u, v, -4, 28, -52, -43)
# west: across = distance from line u = -14.2 - 0.24 v  (signed, + = inside)
k = -0.2427; b = -14.17
d = ((u - (b + k * v)) / math.hypot(1, k))
print("WEST (across=dist from eave line, + inward)"); side("W", v, d, -46, 43, -4, 3)
