# membrane profile z(s): s = |p - A| / |E(bearing) - A| with E the eave outline (OSM ring) seen from apex A.
# python src/profile.py   -> median z per s bin over tree-free bearings, plus the edge s per bearing
import json, numpy as np
P = np.load("src/_pts.npy")
A = np.array([-591.6, -279.7])
F = np.array(json.load(open("ref.json"))["footprint"][0])
def eave_r(b):
    """radius from A of the outline along bearing(s) b (deg), by ray/segment intersection"""
    out = []
    for bb in np.atleast_1d(b):
        d = np.array([np.sin(np.radians(bb)), np.cos(np.radians(bb))]); best = np.nan
        for i in range(len(F)):
            p, q = F[i] - A, F[(i + 1) % len(F)] - A
            M = np.array([d, p - q]).T
            try: t, u = np.linalg.solve(M, p)
            except np.linalg.LinAlgError: continue
            if t > 0 and 0 <= u <= 1: best = t
        out.append(best)
    return np.array(out)
d = P[:, :2] - A
r = np.hypot(*d.T); b = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
sel = r < 14
P, r, b = P[sel], r[sel], b[sel]
bb = np.arange(0, 360, 1.0); er = eave_r(bb)
E = np.interp(b, bb, er, period=360)
s = r / E
clean = (b < 125) | (b > 255)
print("s-bin  n  p10 p50 p90 (clean bearings)")
for lo in np.arange(0, 1.2, 0.05):
    q = P[clean & (s >= lo) & (s < lo + .05), 2]
    if len(q): print(f"{lo:4.2f} {len(q):5d} {np.percentile(q,10):6.2f} {np.median(q):6.2f} {np.percentile(q,90):6.2f}")
print("edge s per 15deg (p98 of s for z<4.6, clean)")
for b0 in range(0, 360, 15):
    m = (b >= b0) & (b < b0 + 15) & (P[:, 2] < 4.6) & (P[:, 2] > 3.0) & (s < 1.3)
    if m.sum(): print(b0, round(float(np.percentile(s[m], 98)), 3), round(float(np.percentile(r[m], 98)), 2), "eave r", round(float(eave_r(b0 + 7.5)[0]), 2))
