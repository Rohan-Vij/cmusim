"""Fit straight edges of a roof block from raw lidar points (uv run python from pipeline/).
  fit_edges.py zlo zhi x0 x1 y0 y1 [th0]
Selects points with zlo<z<zhi inside the world box, finds the dominant orientation (min-area box over a sweep
of angles near th0), then for each of the 4 sides fits a line to the per-slice extreme points (slices 1 m wide,
ignoring 1.5 m at each corner) and prints it as world endpoints + the side's angle.
"""
import json, math, sys
from pathlib import Path
import numpy as np

P = np.load(Path(__file__).with_name("_pts.npy"))
zlo, zhi, x0, x1, y0, y1 = map(float, sys.argv[1:7])
th0 = float(sys.argv[7]) if len(sys.argv) > 7 else -15.0
m = (P[:, 2] > zlo) & (P[:, 2] < zhi) & (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 1] >= y0) & (P[:, 1] <= y1)
Q = P[m]
print("n", len(Q))


def rot(th, x, y):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return x * c + y * s, -x * s + y * c


def unrot(th, u, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return u * c - v * s, u * s + v * c


best = None
for th in np.arange(th0 - 5, th0 + 5, 0.1):
    u, v = rot(th, Q[:, 0], Q[:, 1])
    a = (np.percentile(u, 99.5) - np.percentile(u, 0.5)) * (np.percentile(v, 99.5) - np.percentile(v, 0.5))
    if best is None or a < best[0]:
        best = (a, th)
th = round(best[1], 2)
u, v = rot(th, Q[:, 0], Q[:, 1])
u0, u1, v0, v1 = np.percentile(u, 0.3), np.percentile(u, 99.7), np.percentile(v, 0.3), np.percentile(v, 99.7)
print("theta %.2f  box u %.2f..%.2f  v %.2f..%.2f  (%.1f x %.1f m)" % (th, u0, u1, v0, v1, u1 - u0, v1 - v0))


def side(name, along, across, lo, hi, take_max):
    xs, ys = [], []
    for t in np.arange(lo + 1.5, hi - 1.5, 1.0):
        k = (along >= t) & (along < t + 1.0)
        if k.sum() < 3:
            continue
        xs.append(t + 0.5)
        ys.append(np.percentile(across[k], 98 if take_max else 2))
    xs, ys = np.array(xs), np.array(ys)
    if len(xs) < 2:
        print(name, "too few"); return
    k, b = np.polyfit(xs, ys, 1)
    res = ys - (k * xs + b)
    print("%-6s across = %.3f*along + %.2f  (slope %.2f deg)  med %.2f  resid sd %.2f  ends %.2f / %.2f"
          % (name, k, b, math.degrees(math.atan(k)), np.median(ys), res.std(), k * lo + b, k * hi + b))


side("south", u, v, u0, u1, False)
side("north", u, v, u0, u1, True)
side("west", v, u, v0, v1, False)
side("east", v, u, v0, v1, True)
for nm, (uu, vv) in {"SW": (u0, v0), "SE": (u1, v0), "NE": (u1, v1), "NW": (u0, v1)}.items():
    x, y = unrot(th, uu, vv)
    print("corner %s world (%.2f, %.2f)" % (nm, x, y))
