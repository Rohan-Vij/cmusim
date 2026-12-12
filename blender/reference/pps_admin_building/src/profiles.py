# Cross-section profiles per wing (grid G TH=5.5): d = distance inward from the outer eave line.
# For each 0.5 m d-bin: count of roof points and p50/p90 z, per along-slice group.
import math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
TH, OX, OY = 5.5, -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
x, y, z = P.T
u = (x - OX) * c + (y - OY) * s
v = -(x - OX) * s + (y - OY) * c
def line_d(pa, pb):
    """signed distance from line pa->pb, + to the left (inward for CCW ring)"""
    (ax, ay), (bx, by) = pa, pb
    L = math.hypot(bx - ax, by - ay)
    return ((bx - ax) * (v - ay) - (by - ay) * (u - ax)) / L, ((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / L
# outer eave lines (u,v): S (tilted), E, N, W
import sys
wings = {
    "N": ((28.4, 43.3), (-24.6, 43.3)),
    "E": ((28.4, -44.5), (28.4, 43.3)),
    "S": ((-3.0, -47.5), (28.4, -44.4)),
    "W": ((-24.6, 43.3), (-3.6, -47.5)),
}
for name, (pa, pb) in wings.items():
    d, t = line_d(pa, pb)
    L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
    print("== wing", name, "len %.1f" % L)
    for t0, t1 in [(14, 28), (28, 42), (L - 42, L - 28), (L - 28, L - 14)] if name in "EW" else [(14, 26), (L - 26, L - 14)]:
        m = (t > t0) & (t < t1) & (z > 18) & (d > -1.5) & (d < 14.5)
        print("  along %.0f..%.0f" % (t0, t1))
        row = []
        for q in np.arange(-1.5, 14.5, 0.5):
            mm = m & (d >= q) & (d < q + 0.5)
            row.append("%5.1f:%3d %5.2f %5.2f" % (q, mm.sum(), np.median(z[mm]) if mm.sum() else 0, np.percentile(z[mm], 90) if mm.sum() else 0))
        for i in range(0, len(row), 4): print("    " + " | ".join(row[i:i + 4]))
