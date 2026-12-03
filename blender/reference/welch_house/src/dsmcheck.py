"""Compare the contractor 1 m DSM with raw lidar points per cell on the main roof slopes: is the DSM a max-surface
(cell centre = x0 + i*c) and how much does it sit above the true slope?  python src/dsmcheck.py"""
import json, math
from pathlib import Path
import numpy as np
d = json.load(open(Path(__file__).parents[1] / "ref.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
g = d["dsm"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
TH = math.radians(29.0); c, s = math.cos(TH), math.sin(TH)
VR, ZR, SN, SS = -621.73, 39.74, 0.5012, 0.4974


def roof(v):   # massing roof model (src/massing.py)
    return ZR - (SS * (VR - v) if v <= VR else SN * (v - VR))


out = {"max_centered": [], "max_corner": [], "dsm_minus_model": [], "rawmax_minus_model": [], "rawp50_minus_model": []}
for j in range(g["ny"]):
    for i in range(g["nx"]):
        x, y = g["x0"] + i * g["cell"], g["y0"] + j * g["cell"]
        u, v = x * c + y * s, -x * s + y * c
        if not (221.8 < u < 256.2 and (-626.2 < v < -622.3 or -621.2 < v < -617.3)):
            continue
        if (235.8 < u < 242.0 and v < -624.6) or (-624.5 < v < -622.5 and any(abs(u - a) < 1.3 for a in (230.6, 236.5, 243.1))):
            continue          # chimney, vents
        k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        k2 = (P[:, 0] >= x) & (P[:, 0] < x + 1) & (P[:, 1] >= y) & (P[:, 1] < y + 1)
        if k.sum() < 2:
            continue
        out["max_centered"].append(Z[j, i] - P[k, 2].max())
        out["max_corner"].append(Z[j, i] - P[k2, 2].max() if k2.sum() else np.nan)
        out["dsm_minus_model"].append(Z[j, i] - roof(v))
        out["rawmax_minus_model"].append(P[k, 2].max() - roof(v))
        Pu = P[k, 0] * c + P[k, 1] * s; Pv = -P[k, 0] * s + P[k, 1] * c
        out["rawp50_minus_model"].append(np.median(P[k, 2] - np.array([roof(q) for q in Pv])))
for kk, a in out.items():
    a = np.array(a); a = a[~np.isnan(a)]
    print(f"{kk:20s} n {len(a)} median {np.median(a):+.3f} p10 {np.percentile(a,10):+.3f} p90 {np.percentile(a,90):+.3f}")
