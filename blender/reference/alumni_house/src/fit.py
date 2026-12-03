# Fit the main gambrel (ridge along u) and the wing gable (ridge along v) to raw roof points, then list the
# points standing > 0.35 m above the fitted roof (chimneys, dormers) as 0.5 m clusters. Grid G, TH = -11.76.
import math
import numpy as np
from scipy.optimize import least_squares
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = -11.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/alumni_house/src/_pts.npy")
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]

def gambrel(p, vv):
    vr, zr, a, d, b = p          # ridge v, ridge z, upper slope, break distance from ridge, lower slope
    t = np.abs(vv - vr)
    return np.where(t <= d, zr - a * t, zr - a * d - b * (t - d))

# main: S slope strips clear of dormers / chimneys, v 25.1..30.0; N slope u 282.5-284.5 & 293.2-295.2, v 30..34.3
mS = (v > 25.15) & (v < 30.0) & (z > 24.5) & np.any([(u > lo) & (u < hi) for lo, hi in ((285.6, 286.8), (290.2, 291.4), (283.0, 283.6), (294.0, 294.6))], axis=0)
mN = (v >= 30.0) & (v < 34.3) & (z > 24.5) & np.any([(u > lo) & (u < hi) for lo, hi in ((282.5, 284.5), (293.4, 295.0))], axis=0)
mm = mS | mN
def res_m(p):
    return gambrel(p, v[mm]) - z[mm]
r = least_squares(res_m, [30.0, 31.05, 0.72, 2.3, 1.43], loss="soft_l1", f_scale=0.1)
pm = r.x
e = res_m(pm)
print("MAIN gambrel vr %.3f zr %.3f upper %.3f (%.1f deg) d %.3f lower %.3f (%.1f deg) | n %d rms %.3f p50abs %.3f" % (
    pm[0], pm[1], pm[2], math.degrees(math.atan(pm[2])), pm[3], pm[4], math.degrees(math.atan(pm[4])), mm.sum(),
    np.sqrt(np.mean(e[np.abs(e) < 0.4] ** 2)), np.median(np.abs(e))))
for side, mk in (("S", mS), ("N", mN)):
    def rr(p):
        return gambrel(p, v[mk]) - z[mk]
    q = least_squares(rr, pm, loss="soft_l1", f_scale=0.1).x
    print("  %s only: vr %.3f zr %.3f upper %.3f d %.3f lower %.3f" % (side, *q))

# wing: gable ridge along v, planes in u; v 33.5..40.0 clear of chimneys/dormer
mW = (v > 34.0) & (v < 40.0) & (z > 24.5) & (((u > 282.9) & (u < 288.6) & ~((u < 283.6) & (v > 36.3) & (v < 39.0)) & ~((u > 287.4) & (v > 38.3))) |
                                         ((u > 289.2) & (u < 294.9) & ~((u > 291.0) & (v > 38.8)) & ~((u > 292.5) & (v > 36.3) & (v < 38.9))))
def gable(p, uu):
    ur, zr, a, b = p
    return np.where(uu < ur, zr - a * (ur - uu), zr - b * (uu - ur))
def res_w(p):
    return gable(p, u[mW]) - z[mW]
q = least_squares(res_w, [288.9, 30.6, 0.8, 0.8], loss="soft_l1", f_scale=0.1).x
e = res_w(q)
print("WING gable ur %.3f zr %.3f W slope %.3f (%.1f deg) E slope %.3f (%.1f deg) | n %d rms %.3f" % (
    q[0], q[1], q[2], math.degrees(math.atan(q[2])), q[3], math.degrees(math.atan(q[3])), mW.sum(), np.sqrt(np.mean(e[np.abs(e) < 0.4] ** 2))))
# along-ridge drift check (is TH right?): wing W-slope residual vs v, main S-slope residual vs u
for name, mk, f, axis in (("main S resid vs u", mS, lambda: gambrel(pm, v[mS]) - z[mS], u), ("wing resid vs v", mW, lambda: gable(q, u[mW]) - z[mW], v)):
    rr = f(); a = axis[mk]
    print(name, " ".join(f"{k:.0f}:{np.median(rr[(a >= k) & (a < k + 2)]):+.2f}" for k in np.arange(np.floor(a.min()), a.max(), 2) if ((a >= k) & (a < k + 2)).sum() > 5))

# points above the roof union
inside = (u > 281.2) & (u < 296.5) & (v > 24.1) & (v < 41.0)
roof = np.maximum(gambrel(pm, v), np.where((v > 30.0), gable(q, u), -1e9))
roof = np.where(v < 30.0, gambrel(pm, v), np.maximum(gambrel(pm, v), gable(q, u)))
hi = inside & (z - roof > 0.35) & (z > 25.3)
print("points > 0.35 above roof:", hi.sum())
cells = {}
for i in np.where(hi)[0]:
    k = (round(u[i] * 2) / 2, round(v[i] * 2) / 2)
    cells.setdefault(k, []).append(z[i] - roof[i])
for k in sorted(cells, key=lambda k: (k[1], k[0])):
    print(f"  u {k[0]:6.1f} v {k[1]:5.1f} n {len(cells[k]):2d} max_above {max(cells[k]):5.2f}")
np.save(ROOT + "/blender/reference/alumni_house/src/_fit.npy", np.array(list(pm) + list(q)))
