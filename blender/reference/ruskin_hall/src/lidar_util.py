"""Shared numpy helpers for the Ruskin Hall lidar analysis (plan frame u along 43.6 deg, v along 133.6 deg)."""
import json, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
TH = math.radians(43.6); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S
V = -P[:, 0] * S + P[:, 1] * C
Z = P[:, 2]
def box(u0, u1, v0, v1, z0=-1e9, z1=1e9):
    return (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= z0) & (Z <= z1)
def stats(m, label=""):
    z = Z[m]
    if len(z) == 0:
        print(label, "none"); return
    print(label, "n", len(z), "z p5/50/95/max", *np.round(np.percentile(z, [5, 50, 95, 100]), 2))
