"""Hamerschlag House: straight-line fit of a roof edge in grid G (TH env, default 29.4).
edgefit.py v|u lo hi a0 a1 zlo zhi lo|hi  -> strips of 1 m along the first axis from lo..hi; in each, the 3rd-extreme
of the other coordinate for points with zlo<z<zhi inside a0..a1; then a robust line fit: angle (deg, + = CCW of the
grid axis), value at the strip midpoint, residual p50/p90."""
import math, os, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "29.4"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; lo, hi, a0, a1, zlo, zhi = map(float, sys.argv[2:8]); side = sys.argv[8]
A, B = (V, U) if ax == "v" else (U, V)
T, E = [], []
for t in np.arange(lo, hi, 1.0):
    k = (A >= t) & (A < t + 1) & (B >= a0) & (B <= a1) & (Z > zlo) & (Z < zhi)
    if k.sum() < 3: continue
    b = np.sort(B[k]); T.append(t + 0.5); E.append(b[2] if side == "lo" else b[-3])
T, E = np.array(T), np.array(E)
m = np.ones(len(T), bool)
for _ in range(3):
    p = np.polyfit(T[m], E[m], 1); r = E - np.polyval(p, T)
    m = np.abs(r) < max(0.15, 2.5 * np.median(np.abs(r[m])))
mid = (lo + hi) / 2
print("n %d/%d  slope %.4f (%.2f deg)  value@%.1f %.2f  |res| p50 %.2f p90 %.2f  ends %.2f..%.2f" % (
    m.sum(), len(T), p[0], math.degrees(math.atan(p[0])), mid, np.polyval(p, mid), np.median(np.abs(r[m])),
    np.percentile(np.abs(r[m]), 90), np.polyval(p, lo), np.polyval(p, hi)))
