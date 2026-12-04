"""Central Catholic: tower corner turrets (round, conical caps). Circle fits + cone profiles from raw lidar (uv run python)."""
import numpy as np, math
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = math.radians(5.1); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
for name, (u0, v0) in {"NW": (-14.5, 220.5), "NE": (-2.5, 220.5), "SW": (-14.5, 197), "SE": (-2.5, 197)}.items():
    m = (np.hypot(U - u0, V - v0) < 4.0) & (Z > 26.5)
    # highest points -> cone apex position
    idx = np.argsort(-Z[m])[:15]
    au, av = U[m][idx].mean(), V[m][idx].mean()
    print(name, "apex ~ (%.2f, %.2f) top z %s" % (au, av, np.round(Z[m][idx][:6], 2)))
    r = np.hypot(U - au, V - av)
    for rr in np.arange(0, 3.6, 0.4):
        mm = (r >= rr) & (r < rr + 0.4) & (Z > 20)
        # only outward side (away from tower body) to avoid main roofs
        out = mm & (((V - av) * np.sign(v0 - 208.5)) > -0.2)
        if out.sum() > 2:
            print("   r %.1f-%.1f  n %3d  zmax %.2f  z90 %.2f  zmed %.2f" % (rr, rr + .4, out.sum(), Z[out].max(), np.percentile(Z[out], 90), np.median(Z[out])))
    # wall extent outward (any z between 8 and 26)
    w = (np.hypot(U - au, V - av) < 4.5) & (Z > 8) & (Z < 26) & (((V - av) * np.sign(v0 - 208.5)) > 0.3)
    if w.sum():
        print("   wall pts n %d, max radial dist %.2f, p95 %.2f" % (w.sum(), np.hypot(U[w] - au, V[w] - av).max(), np.percentile(np.hypot(U[w] - au, V[w] - av), 95)))
