# per-bearing outer edge of the canopy (points z 3.3-5.0) and peak location: python src/eave.py cx cy
import sys, numpy as np
P = np.load("src/_pts.npy")
cx, cy = float(sys.argv[1]), float(sys.argv[2])
d = P[:, :2] - [cx, cy]
r = np.hypot(d[:, 0], d[:, 1]); a = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
m = (r < 13.5) & (P[:, 2] > 3.2) & (P[:, 2] < 5.2)
edge = []
for s in range(0, 360, 10):
    sel = m & (a >= s) & (a < s + 10)
    if sel.sum() < 5: print(s, "-"); continue
    rr = r[sel]; k = np.argsort(rr)[-3:]
    e = np.percentile(rr, 97); zmin = P[sel][rr > e - 0.6, 2]
    print(f"{s:3d} n{sel.sum():4d} edge r {e:5.2f} z_at_edge p50 {np.median(zmin):.2f} min {zmin.min():.2f}")
    th = np.radians(s + 5); edge.append((cx + e * np.sin(th), cy + e * np.cos(th)))
E = np.array(edge)
# algebraic circle fit
A = np.c_[2 * E[:, 0], 2 * E[:, 1], np.ones(len(E))]; b = (E ** 2).sum(1)
c = np.linalg.lstsq(A, b, rcond=None)[0]; R = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
print("circle fit centre", c[:2].round(2), "R", round(R, 2), "resid", np.round(np.hypot(*(E - c[:2]).T) - R, 2))
pk = P[(np.hypot(*(P[:, :2] - c[:2]).T) < 3)]
print("near centre z max", pk[:, 2].max(), "top pts", pk[pk[:, 2] > pk[:, 2].max() - 1.0][:, :3].round(2)[:20])
