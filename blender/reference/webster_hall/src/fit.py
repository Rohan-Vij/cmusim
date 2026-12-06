# Edge fitting in a rotated frame (u along TH, v = left normal).
#   fit.py edge TH ax side a0 a1 zlo zhi lo hi [v]  -> per-1m-slice extreme (min|max) of axis ax (u|v) for slices of
#                                                       the other axis a0..a1, points zlo<=z<zhi and lo<=ax<hi
#   fit.py angle ax side a0 a1 zlo zhi lo hi TH0 TH1   -> sweep TH, print edge spread (p90-p10) to find the face angle
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall/src/_pts.npy")


def uv(TH):
    c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
    return P[:, 0] * c + P[:, 1] * s, -P[:, 0] * s + P[:, 1] * c, P[:, 2]


def edge(TH, ax, side, a0, a1, zlo, zhi, lo, hi, step=1.0):
    u, v, z = uv(TH)
    A, B = (u, v) if ax == "u" else (v, u)
    m = (B >= a0) & (B < a1) & (z >= zlo) & (z < zhi) & (A >= lo) & (A < hi)
    vals = []
    for b in np.arange(a0, a1, step):
        mm = m & (B >= b) & (B < b + step)
        if mm.sum():
            vals.append((b, A[mm].min() if side == "min" else A[mm].max()))
    return np.array(vals)


if sys.argv[1] == "edge":
    TH = float(sys.argv[2]); ax, side = sys.argv[3], sys.argv[4]
    a0, a1, zlo, zhi, lo, hi = [float(x) for x in sys.argv[5:11]]
    vals = edge(TH, ax, side, a0, a1, zlo, zhi, lo, hi)
    if len(vals):
        print("n", len(vals), "p10/50/90", np.round(np.percentile(vals[:, 1], [10, 50, 90]), 2))
        if len(sys.argv) > 11:
            for b, a in vals:
                print(f"  {b:8.1f} {a:8.2f}")
elif sys.argv[1] == "angle":
    ax, side = sys.argv[2], sys.argv[3]
    a0, a1, zlo, zhi, lo, hi, t0, t1 = [float(x) for x in sys.argv[4:12]]
    for TH in np.arange(t0, t1 + 1e-6, 0.25):
        vals = edge(TH, ax, side, a0, a1, zlo, zhi, lo, hi)
        if len(vals) > 3:
            # fit slope too
            k = np.polyfit(vals[:, 0], vals[:, 1], 1)[0]
            print(f"TH {TH:6.2f} n {len(vals)} spread {np.percentile(vals[:,1],90)-np.percentile(vals[:,1],10):.2f} slope {k:+.4f} med {np.median(vals[:,1]):.2f}")
