"""Roof slopes as z = z0 + k * d, d = distance from a reference line (plan frame TH 5.7). Run from pipeline/."""
import json, math
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
WN = math.hypot(1, 0.2318)
dW = (U - (-0.2318 * V - 458.80)) / WN          # inward distance from the west eave line

def fit(d, m, lab):
    d, z = d[m], Z[m]
    keep = np.ones(len(z), bool)
    for _ in range(5):
        k, z0 = np.polyfit(d[keep], z[keep], 1)
        res = z - (z0 + k * d)
        keep = np.abs(res) < max(0.12, 3 * np.median(np.abs(res[keep])))
    print(f"{lab:10s} z = {z0:7.3f} + {k:.4f} d   n={keep.sum()}/{len(z)} mad={np.median(np.abs(res[keep])):.3f}")
    return z0, k
fit(V - 65.15, (U > -466) & (U < -444) & (V > 66.7) & (V < 70.3), "S outer")
fit(111.15 - V, (U > -466) & (U < -436) & (V > 105.3) & (V < 109.5), "N outer")
fit(-417.2 - U, (V > 76) & (V < 99) & (U > -423.8) & (U < -419.0), "E outer")
fit(dW, (V > 70) & (V < 106) & (dW > 1.6) & (dW < 5.5) & (Z > 21.5), "W outer")
fit(77.9 - V, (U > -466) & (U < -446) & (V > 72.8) & (V < 77.6), "S inner")
fit(V - 97.9, (U > -466) & (U < -436) & (V > 99.2) & (V < 102.8), "N inner")
fit(U - (-434.6), (V > 78) & (V < 97) & (U > -433.6) & (U < -430.0), "E inner")
fit(dW, (V > 78) & (V < 92) & (dW > 7.8) & (dW < 11.5) & (Z > 22.9), "W inner")
