# Per-wing line fits in grid G (TH=5.5): outer eave (p1 of d over roof points), ridge (median d of z>24.35
# points) and inner eave (p99 of d among points that sit on the tent surface), per 2 m slice; then robust lines.
import math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
TH, OX, OY = 5.5, -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
x, y, z = P.T
u = (x - OX) * c + (y - OY) * s
v = -(x - OX) * s + (y - OY) * c
MARG = {"S": 3}
wings = {  # outer eave line, approx (start, end), CCW so inward = left
    "N": ((28.4, 43.3), (-24.6, 43.3)),
    "E": ((28.4, -44.5), (28.4, 43.3)),
    "S": ((-3.0, -47.1), (28.4, -44.0)),
    "W": ((-24.6, 43.3), (-3.6, -47.5)),
}
for name, (pa, pb) in wings.items():
    (ax, ay), (bx, by) = pa, pb
    L = math.hypot(bx - ax, by - ay)
    ex, ey = (bx - ax) / L, (by - ay) / L
    d = ex * (v - ay) - ey * (u - ax)
    t = (u - ax) * ex + (v - ay) * ey
    rows = []
    for t0 in np.arange(MARG.get(name, 14), L - MARG.get(name, 14), 2.0):
        m = (t >= t0) & (t < t0 + 2) & (d > -2) & (d < 14)
        r = m & (z > 24.35) & (z < 24.8)
        if r.sum() < 5: continue
        dr = np.median(d[r])
        roof = m & (z > 21.9) & (z < 24.8)
        # tent check: z close to 24.55 - k |d - dr|
        o = roof & (d < dr)
        i = roof & (d > dr)
        if o.sum() < 10 or i.sum() < 10: continue
        so = o & (d > dr - 4) & (d < dr - 1); si = i & (d < dr + 4) & (d > dr + 1)
        if so.sum() < 10 or si.sum() < 10: continue
        ko = np.polyfit(d[o & (d > dr - 4) & (d < dr - 1)], z[o & (d > dr - 4) & (d < dr - 1)], 1)
        ki = np.polyfit(d[i & (d < dr + 4) & (d > dr + 1)], z[i & (d < dr + 4) & (d > dr + 1)], 1)
        on_o = o & (np.abs(z - np.polyval(ko, d)) < 0.25)
        on_i = i & (np.abs(z - np.polyval(ki, d)) < 0.25)
        rows.append((t0 + 1, np.percentile(d[on_o], 0.5), dr, np.percentile(d[on_i], 99.5), ko[0], ki[0],
                     np.polyval(ko, dr), np.median(z[on_o & (d < np.percentile(d[on_o], 3) + 0.3)]),
                     np.median(z[on_i & (d > np.percentile(d[on_i], 97) - 0.3)])))
    R = np.array(rows)
    print("== %s  L=%.1f  slices=%d" % (name, L, len(R)))
    for k, lab in [(1, "outer"), (2, "ridge"), (3, "inner")]:
        f = np.polyfit(R[:, 0], R[:, k], 1)
        res = R[:, k] - np.polyval(f, R[:, 0])
        keep = np.abs(res) < 2.5 * np.median(np.abs(res)) + 0.05
        f = np.polyfit(R[keep, 0], R[keep, k], 1)
        res = R[:, k] - np.polyval(f, R[:, 0])
        print("  %-5s d = %.3f + %.5f t   (d@0 %.2f d@L %.2f) |res| med %.2f max %.2f" % (lab, f[1], f[0], f[1], f[1] + f[0] * L, np.median(np.abs(res)), np.abs(res).max()))
    print("  slope out %.3f in %.3f | ridge z %.2f | eave z out %.2f in %.2f" % (np.median(R[:, 4]), np.median(R[:, 5]), np.median(R[:, 6]), np.median(R[:, 7]), np.median(R[:, 8])))
    print("  " + " ".join("%.0f:%.2f/%.2f/%.2f" % (r[0], r[1], r[2], r[3]) for r in R))
