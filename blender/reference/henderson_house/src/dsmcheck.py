"""Compare the contractor 1 m DSM with raw lidar points per cell on the main roof slopes: is the DSM a max-surface
(cell centre = x0 + i*c) and how much does it sit above the true slope?  python dsmcheck.py"""
import json, math
from pathlib import Path
import numpy as np
d = json.load(open(Path(__file__).parents[1] / "ref.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
g = d["dsm"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
TH = math.radians(29.2); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c
def roof(u, v):   # massing roof model on the long slopes
    return 42.22 - 0.417 * abs(v + 647.0)
out = {"max_centered": [], "max_corner": [], "dsm_minus_model": [], "rawmax_minus_model": []}
for j in range(g["ny"]):
    for i in range(g["nx"]):
        x, y = g["x0"] + i * g["cell"], g["y0"] + j * g["cell"]
        u, v = x * c + y * s, -x * s + y * c
        if not (235 < u < 255 and (-652 < v < -647.6 or -646.4 < v < -642)):
            continue
        k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        k2 = (P[:, 0] >= x) & (P[:, 0] < x + 1) & (P[:, 1] >= y) & (P[:, 1] < y + 1)
        if k.sum() < 2:
            continue
        out["max_centered"].append(Z[j, i] - P[k, 2].max())
        out["max_corner"].append(Z[j, i] - P[k2, 2].max() if k2.sum() else np.nan)
        out["dsm_minus_model"].append(Z[j, i] - roof(u, v))
        out["rawmax_minus_model"].append(P[k, 2].max() - roof(u, v))
for kk, a in out.items():
    a = np.array(a); a = a[~np.isnan(a)]
    print(f"{kk:20s} n {len(a)} median {np.median(a):+.3f} p10 {np.percentile(a,10):+.3f} p90 {np.percentile(a,90):+.3f}")
