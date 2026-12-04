"""Central Catholic: model roof planes vs RAW lidar points (not the 1 m max-surface DSM), to separate the DSM's
upward bias on the 26.6 deg slate slopes from real fit error.  uv run python."""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = math.radians(5.1); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def rep(name, m, model):
    r = model[m] - Z[m]
    print("%-22s n %5d  median %+.3f  med|r| %.3f  p95|r| %.3f" % (name, m.sum(), np.median(r), np.median(abs(r)), np.percentile(abs(r), 95)))
main = 27.88 - 0.495 * np.abs(V - 208.55)
m = (U > -42) & (U < 26) & ~((U > -17) & (U < 1)) & (V > 199) & (V < 218) & (np.abs(Z - main) < 1.0)
rep("main roof", m, main)
wing = 18.7 - (18.7 - 14.2) / (27.85 - 18.975) * np.abs(U - 18.975)
m = (U > 10.6) & (U < 27.3) & (V > 157.5) & (V < 192.5) & (np.abs(Z - wing) < 1.0)
rep("wing roof", m, wing)
tr = 41.765 - 2.45 * np.maximum(np.abs(U + 7.85), np.abs(V - 208.30) - 4.35)
m = (U > -14) & (U < -2) & (V > 198) & (V < 219) & (np.abs(Z - tr) < 1.5) & (Z > 28) & (Z < 41.7)
rep("tower hip roof", m, tr)
