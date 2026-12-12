# polar analysis of the tent: python src/polar.py cx cy
import json, sys, numpy as np
ref = json.load(open("ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
np.save("src/_pts.npy", P)
cx, cy = float(sys.argv[1]), float(sys.argv[2])
d = P[:, :2] - [cx, cy]
r = np.hypot(d[:, 0], d[:, 1]); a = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360  # bearing
m = r < 16
Q, R, A = P[m], r[m], a[m]
# top points
top = Q[Q[:, 2] > 12.5]
print("n>12.5", len(top), "centroid", top[:, :2].mean(0).round(2), "max z", Q[:, 2].max())
for zz in (13.5, 13, 12, 11):
    t = Q[Q[:, 2] > zz]; print(zz, len(t), t[:, :2].mean(0).round(2), t[:, :2].min(0).round(2), t[:, :2].max(0).round(2))
print("radial profile per bearing sector (median z in r bins) ")
bins = np.arange(0, 14, 1.0)
for s in range(0, 360, 30):
    sel = (A >= s) & (A < s + 30)
    row = []
    for b in bins:
        q = Q[sel & (R >= b) & (R < b + 1), 2]
        row.append(f"{np.median(q):5.1f}" if len(q) else "    .")
    # outer edge: max r with z between 3 and 6
    e = R[sel & (Q[:, 2] > 3.0) & (Q[:, 2] < 6)]
    print(f"{s:3d}", "".join(row), " edge p98 r", round(float(np.percentile(e, 98)), 2) if len(e) else None)
