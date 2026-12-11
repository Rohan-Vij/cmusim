"""Fit outer roof edges and roof planes for Bellefield Hall in the plan frame (TH 5.7). Run from pipeline/."""
import json, math
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
roof = (Z > 21.0) & (U > -490) & (U < -414) & (V > 62) & (V < 113)
# south edge: min V per u bin
def edge(sel_axis, bins, other, take):
    out = []
    for a, b in bins:
        m = roof & (other >= a) & (other < b)
        if m.sum() < 5: continue
        out.append(((a + b) / 2, take(sel_axis[m])))
    return np.array(out)
s = edge(V, [(u, u + 2) for u in range(-472, -420, 2)], U, lambda x: np.percentile(x, 1))
n = edge(V, [(u, u + 2) for u in range(-482, -420, 2)], U, lambda x: np.percentile(x, 99))
e = edge(U, [(v, v + 2) for v in range(68, 110, 2)], V, lambda x: np.percentile(x, 99))
w = edge(U, [(v, v + 2) for v in range(66, 110, 2)], V, lambda x: np.percentile(x, 1))
print("south v", np.round(np.median(s[:, 1]), 2), "spread", np.round(s[:, 1].min(), 2), np.round(s[:, 1].max(), 2), "fit", np.polyfit(s[:, 0], s[:, 1], 1).round(4))
print("north v", np.round(np.median(n[:, 1]), 2), "spread", np.round(n[:, 1].min(), 2), np.round(n[:, 1].max(), 2), "fit", np.polyfit(n[:, 0], n[:, 1], 1).round(4))
print("east u", np.round(np.median(e[:, 1]), 2), "spread", np.round(e[:, 1].min(), 2), np.round(e[:, 1].max(), 2), "fit", np.polyfit(e[:, 0], e[:, 1], 1).round(4))
pw = np.polyfit(w[:, 0], w[:, 1], 1)
print("west u = a*v + b", pw.round(4), "resid", np.round(w[:, 1] - np.polyval(pw, w[:, 0]), 2))

def plane(mask, label):
    A = np.c_[np.ones(mask.sum()), U[mask], V[mask]]
    z = Z[mask]
    for _ in range(4):
        c, *_ = np.linalg.lstsq(A, z, rcond=None)
        res = z - A @ c
        k = np.abs(res) < max(0.15, 2.5 * np.median(np.abs(res)))
        A, z = A[k], z[k]
    print(f"{label:12s} z = {c[0]:.3f} + {c[1]:.4f} u + {c[2]:.4f} v   n={len(z)} mad={np.median(np.abs(z - A @ c)):.3f}")
    return c
plane((U > -465) & (U < -440) & (V > 65.5) & (V < 70.5) & (Z > 21.5), "S outer")
plane((U > -465) & (U < -440) & (V > 72.5) & (V < 76.5), "S inner")
plane((U > -465) & (U < -436) & (V > 105) & (V < 110.5) & (Z > 21.5), "N outer")
plane((U > -465) & (U < -446) & (V > 98.5) & (V < 103.2), "N inner")
plane((U > -423.5) & (U < -418.5) & (V > 76) & (V < 98), "E outer")
plane((U > -433.5) & (U < -430.5) & (V > 76) & (V < 98), "E inner")
plane((V > 76) & (V < 98) & (U < -476 + (V - 76) * -0.235 + 0) & (U > -481 + (V - 76) * -0.235) & (Z > 21.5), "W outer")
plane((V > 80) & (V < 94) & (U > -473.5 + (V - 80) * -0.235) & (U < -469.5 + (V - 80) * -0.235) & (Z > 23.2), "W inner")
for lab, m in [("cap S", (U > -465) & (U < -440) & (V > 71) & (V < 72.2)), ("cap E", (U > -429) & (U < -425) & (V > 78) & (V < 96)),
               ("cap N", (U > -465) & (U < -436) & (V > 103.8) & (V < 104.6)),
               ("court", (U > -464) & (U < -447) & (V > 80) & (V < 95) & (Z < 20.5)),
               ("E flat", (U > -443) & (U < -436) & (V > 80) & (V < 97)),
               ("W strip", (U > -469) & (U < -466) & (V > 94) & (V < 97.5))]:
    print(f"{lab:8s} median {np.median(Z[m]):.3f} p10 {np.percentile(Z[m],10):.2f} p90 {np.percentile(Z[m],90):.2f} n={m.sum()}")
