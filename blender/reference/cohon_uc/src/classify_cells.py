"""Classify verify's lidar-only cells by raw-point height spread (plain Python).
`python classify_cells.py cells.json` (from verify_cells.py). A tree cell has scattered returns (p90 - p10 > 1 m or
few points); a roof / canopy cell has a tight flat cluster. Prints counts and the flat cells in G (u, v, z)."""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -16.2
P = np.load(Path(__file__).resolve().parent / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
d = json.load(open(sys.argv[1]))
flat, tree = [], 0
for x, y, h, ins in d["only_lidar"]:
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    if len(z) >= 6 and np.percentile(z, 90) - np.percentile(z, 10) < 0.6:
        flat.append((round(x * c + y * s, 1), round(-x * s + y * c, 1), round(float(np.median(z)), 2), len(z)))
    else:
        tree += 1
print("lidar-only cells", len(d["only_lidar"]), "scattered (tree-like)", tree, "flat", len(flat))
for f in sorted(flat, key=lambda t: (t[1], t[0])):
    print(f)
