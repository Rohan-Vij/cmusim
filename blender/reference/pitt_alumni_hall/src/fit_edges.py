"""Pitt Alumni Hall edge fits (python from this dir). Frame G at theta (deg): u along Fifth Ave (NE), v toward NW."""
import math, sys
import numpy as np
P = np.load("_pts.npy")
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 42.8
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]

def edge(axis, side, a0, a1, b0, b1, z0, z1, step=4, q=1):
    """per slice along the other axis: percentile of the coordinate (side lo -> pq, hi -> p(100-q))"""
    A, B = (V, U) if axis == "v" else (U, V)
    out = []
    for t in np.arange(a0, a1, step):
        m = (B >= t) & (B < t + step) & (A >= b0) & (A <= b1) & (Z > z0) & (Z < z1)
        if m.sum() < 3: continue
        val = np.percentile(A[m], q if side == "lo" else 100 - q)
        out.append((t + step / 2, val, m.sum()))
    arr = np.array(out)
    k, b = np.polyfit(arr[:, 0], arr[:, 1], 1)
    print(f"{axis}-{side} [{z0},{z1}] slope {k:+.4f} ({math.degrees(math.atan(k)):+.2f} deg) mean {arr[:,1].mean():.2f} "
          + " ".join(f"{v:.2f}" for _, v, _ in out))
    return arr

if __name__ == "__main__":
    edge("v", "lo", -500, -444, 510, 525, 38, 60)     # SE eave (Fifth)
    edge("v", "hi", -500, -444, 545, 560, 38, 60)     # NW eave
    edge("u", "lo", 521, 549, -510, -495, 38, 60)     # SW eave (Lytton)
    edge("u", "hi", 521, 549, -450, -435, 38, 60)     # NE eave (Tennyson)
