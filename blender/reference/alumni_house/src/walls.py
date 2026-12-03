# Wall-face returns: histogram lidar points in thin bands near each candidate wall line (grid G, TH = -11.76).
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = -11.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/alumni_house/src/_pts.npy")
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]

def hist(axis, lo, hi, other_lo, other_hi, zlo, zhi, step=0.1):
    a, b = (u, v) if axis == "u" else (v, u)
    m = (a >= lo) & (a < hi) & (b >= other_lo) & (b < other_hi) & (z >= zlo) & (z < zhi)
    h, e = np.histogram(a[m], bins=np.arange(lo, hi + step, step))
    print(f"--- {axis} {lo}..{hi} | other {other_lo}..{other_hi} | z {zlo}..{zhi}: {m.sum()} pts")
    for k, n in enumerate(h):
        if n:
            print(f"  {e[k]:7.2f} {n:4d} " + "#" * min(n, 80))

# S wall of main block (above porch roof 21.4, below eave 25): v around 23.5..25.5
hist("v", 23.0, 26.0, 283, 295, 21.8, 24.6)
# W wall: u 280..283, along v 25..41, z 18..24.5
hist("u", 279.5, 283.0, 25, 35, 18.5, 24.6)
hist("u", 279.5, 283.0, 35, 41, 21.8, 24.6)
# E wall: u 294.5..297.5
hist("u", 294.5, 298.0, 25, 35, 18.5, 24.6)
hist("u", 294.5, 298.0, 35, 41, 18.5, 24.6)
# N wall of wing (above the addition roof 21.7)
hist("v", 39.5, 42.5, 282, 296, 22.0, 24.6)
