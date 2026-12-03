"""Compare the contractor 1 m DSM with raw lidar points per cell on the main roof slopes: is the DSM a max-surface
(cell centre = x0 + i*c) and how much does it sit above the true slope?  python dsmcheck.py"""
import json, math
from pathlib import Path
import numpy as np
d = json.load(open(Path(__file__).parents[1] / "ref.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
g = d["dsm"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
TH = math.radians(28.96); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c
def roof(u, v):   # massing roof model (src/massing.py): ridge v -597.10 z 38.13, slopes 0.5018 (N) / 0.4969 (S)
    return 38.13 - (0.5018 * (v - -597.10) if v >= -597.10 else 0.4969 * (-597.10 - v))
out = {"max_centered": [], "max_corner": [], "dsm_minus_model": [], "rawmax_minus_model": []}
for j in range(g["ny"]):
    for i in range(g["nx"]):
        x, y = g["x0"] + i * g["cell"], g["y0"] + j * g["cell"]
        u, v = x * c + y * s, -x * s + y * c
        if not (221.5 < u < 257.5 and (-602.5 < v < -597.7 or -596.5 < v < -591.7) and not (236 < u < 248 and v > -593.5)):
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
