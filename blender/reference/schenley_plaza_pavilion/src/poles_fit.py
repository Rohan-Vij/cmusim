# Pole count / phase from the Mar 2017 photosphere inside the tent (Street View, reference only).
# Observed pole bearings (deg, photosphere compass) from six 60-deg-step views at fov 100 (x -> atan((x-768)/644)),
# each pole seen in two views and averaged. 15 distinct poles (every overlap matched within 2-5 deg).
# The mast is seen at 263 deg about 3.2 m away (0.28 m wide, ~5 deg).
# Fit: camera position C (near the mast), compass offset h and phase phi of N poles spaced equally by arc length
# along the pole line (eave outline inset 0.25 m), minimising the bearing residuals. Run with plain python.
import json, math
import numpy as np
from scipy.optimize import least_squares

MAST = 263.0
OBS = [9, 42, 67, 108, 137, 160, 180, 209, 230, 250, 273, 293, 307, 325, 343]
SRC = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/schenley_plaza_pavilion/src/_outline.json"
o = json.load(open(SRC))
A, R = o["A"], o["R"]
INSET = 0.25


def outline(n=720):
    bb = np.arange(n) * 360 / n
    rr = np.interp(bb, np.arange(48) * 7.5, R, period=360) - INSET
    return np.c_[A[0] + rr * np.sin(np.radians(bb)), A[1] + rr * np.cos(np.radians(bb))]


L = outline()
seg = np.linalg.norm(np.roll(L, -1, 0) - L, axis=1)
cum = np.r_[0, np.cumsum(seg)]
PER = cum[-1]


def at_arc(t):
    t = t % PER
    i = np.searchsorted(cum, t, side="right") - 1
    f = (t - cum[i]) / seg[i]
    return L[i] + f * (L[(i + 1) % len(L)] - L[i])


def poles(n, phi):
    return np.array([at_arc(phi + k * PER / n) for k in range(n)])


def resid(p, n):
    cx, cy, h, phi = p
    P = poles(n, phi)
    br = np.degrees(np.arctan2(P[:, 0] - cx, P[:, 1] - cy)) % 360
    obs = (np.array(OBS) + h) % 360
    # match each observation to the nearest predicted pole
    d = (obs[:, None] - br[None, :] + 180) % 360 - 180
    r = d[np.arange(len(obs)), np.abs(d).argmin(1)]
    # the mast: seen at 263 deg, ~5 deg wide (0.28 m -> ~3.2 m away, weak: 1 m ~ 3 deg)
    bm = math.degrees(math.atan2(A[0] - cx, A[1] - cy)) % 360
    dm = math.hypot(A[0] - cx, A[1] - cy)
    return np.r_[r, ((MAST + h - bm + 180) % 360) - 180, 3.0 * (dm - 3.2)]


for n in (15, 16):
    best = None
    for h0 in range(-90, 91, 15):
        for phi0 in np.linspace(0, PER / n, 6, endpoint=False):
            r = least_squares(resid, [A[0] + 2, A[1], h0, phi0], args=(n,))
            if best is None or r.cost < best.cost:
                best = r
    cx, cy, h, phi = best.x
    P = poles(n, phi)
    bA = np.degrees(np.arctan2(P[:, 0] - A[0], P[:, 1] - A[1])) % 360
    print(f"N={n} rms {math.sqrt(2 * best.cost / len(OBS)):.2f} deg  C=({cx:.2f},{cy:.2f}) |C-A|={math.hypot(cx - A[0], cy - A[1]):.2f}"
          f" h={h:.1f} phi={phi:.2f} spacing={PER / n:.2f}")
    print("   bearings from A:", np.round(np.sort(bA), 1).tolist())
    if n == 15:
        json.dump({"n": n, "phi": phi, "per": PER, "inset": INSET, "camera": [cx, cy], "heading_offset": h,
                   "xy": P.round(3).tolist(), "rms_deg": math.sqrt(2 * best.cost / len(OBS))},
                  open(SRC.replace("_outline.json", "_poles.json"), "w"), indent=1)
