"""Review: wall-face lidar returns per face in grid G (plain python, reads ref.json only).
    python blender/reference/filmore_4615/renders/review/walls.py"""
import json, math, numpy as np, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/filmore_4615/ref.json"))
TH = math.radians(5.79); C, S = math.cos(TH), math.sin(TH); OX, OY = -223.29, 44.043
P = np.array(r["points"]).reshape(-1, 3)
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * C + dy * S; v = -dx * S + dy * C; h = P[:, 2] - 4.45
def rep(name, m, axis):
    a = axis[m]
    if len(a): print(f"{name:28s} n {len(a):4d} p25 {np.percentile(a,25):+.2f} p50 {np.median(a):+.2f} p75 {np.percentile(a,75):+.2f}")
    else: print(name, "none")
rep("S wall v (u .5..6.8,h1.5..7.8)", (u > .5) & (u < 6.8) & (h > 1.5) & (h < 7.8) & (v > -2.6) & (v < -0.9), v)
rep("N wall v (u .2..2,h2..7.8)", (u > .2) & (u < 2.0) & (h > 2) & (h < 7.8) & (v > 7.6) & (v < 8.8), v)
rep("E wall u (v 2..5,h1.5..8.3)", (v > 2) & (v < 5) & (h > 1.5) & (h < 8.3) & (u > 6.6) & (u < 8.0), u)
rep("E wall u (all v,h1.5..8.3)", (v > -1.3) & (v < 7.9) & (h > 1.5) & (h < 8.3) & (u > 6.6) & (u < 8.0), u)
rep("W wall u (h1.5..8.3)", (v > -1.3) & (v < 7.9) & (h > 1.5) & (h < 8.3) & (u > -1.2) & (u < 0.3), u)
rep("S mansard v (h 9..10.8)", (u > .5) & (u < 6.8) & (h > 9) & (h < 10.8) & (v > -2.2) & (v < -0.5), v)
rep("N mansard v (h 9..10.8)", (u > .5) & (u < 6.8) & (h > 9) & (h < 10.8) & (v > 7.0) & (v < 8.8), v)
# dormers: returns on the S mansard band by u bin
for lab, vlo, vhi in (("S", -2.0, -0.8), ("N", 7.2, 8.6)):
    print(lab, "mansard band returns h 9..10.9 by u (v, h)")
    m = (h > 9.0) & (h < 10.9) & (v > vlo) & (v < vhi) & (u > -0.3) & (u < 7.2)
    for b in np.arange(-0.5, 7.5, 0.5):
        mm = m & (u >= b) & (u < b + 0.5)
        if mm.sum(): print(f"  u {b:+.1f} n {mm.sum():3d} v p50 {np.median(v[mm]):+.2f} vmin {v[mm].min():+.2f} h max {h[mm].max():.2f}")
# front cornice
m = (u > 0) & (u < 7) & (h > 7.6) & (h < 8.8) & (v > -2.4) & (v < -1.4)
print("S cornice n", m.sum(), "vmin %.2f hmax %.2f h p50 %.2f" % (v[m].min(), h[m].max(), np.median(h[m])) if m.sum() else "")
# chimney tops
for nm, (u0, u1, v0, v1) in {"WF": (-0.7, 0.3, -0.4, 1.0), "WR": (-0.8, 0.6, 4.7, 6.4), "EF": (6.3, 7.6, 0.3, 2.1), "ER": (6.6, 7.6, 5.3, 6.7)}.items():
    m = (u > u0) & (u < u1) & (v > v0) & (v < v1) & (h > 11.45)
    print("chimney", nm, "n", m.sum(), "hmax %.2f" % h[m].max() if m.sum() else "", "u %.2f..%.2f v %.2f..%.2f" % (u[m].min(), u[m].max(), v[m].min(), v[m].max()) if m.sum() else "")
