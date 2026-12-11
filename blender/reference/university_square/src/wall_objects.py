"""Points 0.3-2.5 m outside each straight wall at mid height (z 11-31): balconies, chases, canopies.
Prints runs along the wall (1 m bins with >= 6 points) and the depth reached."""
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square/src/_pts.npy")
U, V, Z = P.T
zm = (Z > 11) & (Z < 31)
# (name, axis of wall line 'v' = horizontal wall at v=c, side +1 outward = +v), c, along-range
WALLS = [
    ("bar S (courtyards)", "v", -1, 280.61, (-263, -155)),
    ("bar N", "v", +1, 294.20, (-263.6, -166)),
    ("W block S", "v", -1, 277.16, (-273.7, -263)),
    ("W block N", "v", +1, 297.65, (-273.7, -263.6)),
    ("W block W", "u", -1, -273.66, (277, 297.7)),
    ("S leg W S end", "v", -1, 261.03, (-245.7, -232.1)),
    ("S leg W west", "u", -1, -245.69, (261, 280.6)),
    ("S leg W east", "u", +1, -232.12, (261, 280.6)),
    ("S leg E S end", "v", -1, 261.16, (-196.4, -182.9)),
    ("S leg E west", "u", -1, -196.38, (261, 280.6)),
    ("S leg E east", "u", +1, -182.89, (261, 280.6)),
    ("N leg W N end", "v", +1, 308.36, (-245.7, -232.1)),
    ("N leg W west", "u", -1, -245.64, (294.2, 308.4)),
    ("N leg W east", "u", +1, -232.11, (294.2, 308.4)),
    ("N leg E west", "u", -1, -196.36, (294.2, 324)),
    ("E block S", "v", -1, 277.27, (-164.9, -154.9)),
    ("E block E", "u", +1, -154.91, (277.3, 297.5)),
]
for name, ax, side, c, (a0, a1) in WALLS:
    if ax == "v":
        d = (V - c) * side; al = U
    else:
        d = (U - c) * side; al = V
    m = zm & (d > 0.3) & (d < 2.5) & (al > a0) & (al < a1)
    runs = []
    for b in np.arange(np.floor(a0), a1, 1.0):
        s = m & (al >= b) & (al < b + 1)
        if s.sum() >= 6:
            runs.append((b, s.sum(), np.percentile(d[s], 95), np.percentile(Z[s], 5), np.percentile(Z[s], 95)))
    txt = []
    for b, n, dd, z0, z1 in runs:
        txt.append(f"{b:.0f}:{n}/{dd:.1f}m/z{z0:.0f}-{z1:.0f}")
    print(f"{name:20s} {m.sum():4d} pts  " + " ".join(txt))
