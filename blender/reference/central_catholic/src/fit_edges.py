"""Central Catholic: fit wall lines from raw lidar points (uv run python). Robust per-strip extremes + line fit."""
import numpy as np, math, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
X, Y, Z = P.T

def strips(mask, along, across, lo, hi, step, side):
    out = []
    for a in np.arange(lo, hi, step):
        m = mask & (along >= a) & (along < a + step)
        if m.sum() < 4: continue
        v = across[m]
        out.append((a + step / 2, np.percentile(v, 99) if side > 0 else np.percentile(v, 1)))
    return np.array(out)

def fit(name, pts):
    A = np.vstack([pts[:, 0], np.ones(len(pts))]).T
    k, b = np.linalg.lstsq(A, pts[:, 1], rcond=None)[0]
    res = pts[:, 1] - (k * pts[:, 0] + b)
    print("%-10s slope %.4f (%.2f deg)  intercept %.2f  res sd %.2f  n %d" % (name, k, math.degrees(math.atan(k)), b, res.std(), len(pts)))
    return k, b

hi = Z > 12
fit("main N", strips(hi & (X > -60) & (X < 5) & (Y > 205), X, Y, -60, 5, 1, +1))
fit("main S", strips(hi & (X > -60) & (X < -40) & (Y < 205), X, Y, -60, -40, 1, -1))
fit("main S2", strips(hi & (X > -15) & (X < 5) & (Y < 205) & (Y > 195), X, Y, -15, 5, 1, -1))
fit("main W", strips(hi & (Y > 197) & (Y < 214) & (X < -40), Y, X, 197, 214, 1, -1))
fit("main E", strips(hi & (Y > 203) & (Y < 219) & (X > 0), Y, X, 203, 219, 1, +1))
mid = (Z > 4) & (Z < 13)
fit("wing W", strips(mid & (Y > 160) & (Y < 192) & (X < 5) & (X > -12), Y, X, 160, 192, 1, -1))
fit("wing E", strips(mid & (Y > 168) & (Y < 185) & (X > 0) & (X < 15), Y, X, 168, 185, 1, +1))
fit("wing S", strips(mid & (X > -2) & (X < 10) & (Y < 170) & (Y > 150), X, Y, -2, 10, 1, -1))
