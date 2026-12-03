"""Compare the contractor 1 m DSM with raw lidar points per cell on the main roof slopes: is the DSM a max-surface
(cell centre = x0 + i*c) and how much does it sit above the true slope?  python dsmcheck.py"""
import json, math
from pathlib import Path
import numpy as np
d = json.load(open(Path(__file__).parents[1] / "ref.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
g = d["dsm"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
TH = math.radians(29.4); c, s = math.cos(TH), math.sin(TH)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c
def roof(u, v):   # massing roof model (src/massing.py): ridge u 299.83 z 36.72, slopes 0.5042 (W) / 0.5043 (E)
    return 36.72 - (0.5042 * (299.83 - u) if u <= 299.83 else 0.5043 * (u - 299.83))
out = {"max_centered": [], "max_corner": [], "dsm_minus_model": [], "rawmax_minus_model": []}
for j in range(g["ny"]):
    for i in range(g["nx"]):
        x, y = g["x0"] + i * g["cell"], g["y0"] + j * g["cell"]
        u, v = x * c + y * s, -x * s + y * c
        if not (-603.5 < v < -570.5 and (294.3 < u < 299.3 or 300.4 < u < 305.4) and not (-590.5 < v < -583.8 and u > 303.0)
                and not (u < 295.0 and (-604.6 < v < -592.5 or -585.5 < v < -576.5))):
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
