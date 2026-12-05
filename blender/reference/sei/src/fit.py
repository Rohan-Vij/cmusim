# Fit a straight roof edge from the lidar: per 0.5 m slice along the edge take the extreme point (2nd most
# extreme, to drop strays) of returns in a z band, then a robust line fit. side: W E S N (which side of the
# points the edge is on). Prints the line as two world points at the slice range ends, angle and residuals.
# usage (from pipeline/): uv run python ../blender/reference/sei/src/fit.py side zlo zhi x0 x1 y0 y1 [TH]
# With TH the box, sides and output are in grid G (u = x cos + y sin, v = -x sin + y cos, TH deg CCW).
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/sei/src/_pts.npy")
side = sys.argv[1]
TH = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
import math
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.column_stack([P[:, 0] * _c + P[:, 1] * _s, -P[:, 0] * _s + P[:, 1] * _c, P[:, 2]])
zlo, zhi, x0, x1, y0, y1 = [float(a) for a in sys.argv[2:8]]
m = (P[:, 2] >= zlo) & (P[:, 2] < zhi) & (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
along, across = (Q[:, 1], Q[:, 0]) if side in "WE" else (Q[:, 0], Q[:, 1])
sgn = 1 if side in "EN" else -1
a0, a1 = (y0, y1) if side in "WE" else (x0, x1)
S, E = [], []
for s in np.arange(a0, a1, 0.5):
    k = (along >= s) & (along < s + 0.5)
    if k.sum() < 3:
        continue
    v = np.sort(across[k] * sgn)
    S.append(s + 0.25); E.append(v[-2] * sgn)
S, E = np.array(S), np.array(E)
keep = np.ones(len(S), bool)
for _ in range(3):
    A = np.polyfit(S[keep], E[keep], 1)
    r = E - np.polyval(A, S)
    keep = np.abs(r) < max(0.15, 2.5 * np.std(r[keep]))
A = np.polyfit(S[keep], E[keep], 1)
r = E - np.polyval(A, S)
ang = np.degrees(np.arctan(A[0]))
p = lambda s: (np.polyval(A, s), s) if side in "WE" else (s, np.polyval(A, s))
print(f"{side} n {len(S)} kept {keep.sum()} slope-angle {ang:.2f} deg, rms {np.std(r[keep]):.2f}")
print(f"  line through ({p(S[0])[0]:.2f},{p(S[0])[1]:.2f}) - ({p(S[-1])[0]:.2f},{p(S[-1])[1]:.2f})  coef {A[0]:.5f} {A[1]:.3f}")
