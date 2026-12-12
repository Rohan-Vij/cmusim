# Eave outline seen from the apex A, 48 bearings (7.5 deg): tree-free bearings use the p97 radius of canopy returns
# (z 3.0-4.4), bearings under tree crowns (125-255) ray-march the 0.4 m min-z raster outward from r = 6 m until the
# returns stop or rise (tree crown). A circular median-5 filter removes single-bin spikes. Then the membrane profile
# z(s), s = r / R(bearing), is fitted from tree-free returns. python src/outline.py
import json, numpy as np
P = np.load("src/_pts.npy")
A = np.array([-591.6, -279.7])
d = P[:, :2] - A; r = np.hypot(*d.T); b = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
c = 0.4; x0, y0 = A[0] - 16, A[1] - 16; n = int(32 / c)
G = np.full((n, n), np.inf)
for (x, y, z) in P[(np.abs(d[:, 0]) < 16) & (np.abs(d[:, 1]) < 16)]:
    G[int((y - y0) / c), int((x - x0) / c)] = min(G[int((y - y0) / c), int((x - x0) / c)], z)
def g(x, y):
    i, j = int((x - x0) / c), int((y - y0) / c)
    return G[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].min()
ST = 7.5; B = np.arange(0, 360, ST); R = []
TREE = (125, 255)
for b0 in B:
    if TREE[0] <= b0 < TREE[1]:
        th = np.radians(b0); rr = 6.0; low = g(*(A + rr * np.array([np.sin(th), np.cos(th)])))
        while rr < 14:
            rr += 0.1; z = g(*(A + rr * np.array([np.sin(th), np.cos(th)])))
            if not np.isfinite(z) or z > low + 0.6: break
            low = min(low, z)
        R.append(rr - 0.25)
    else:
        m = (abs(((b - b0 + 180) % 360) - 180) <= ST / 2) & (P[:, 2] > 3.0) & (P[:, 2] < 4.4) & (r < 15)
        R.append(float(np.percentile(r[m], 97)))
R = np.array(R)
Rm = np.array([np.median(np.take(R, range(i - 2, i + 3), mode="wrap")) for i in range(len(R))])
for b0, r0, r1 in zip(B, R, Rm): print(f"{b0:5.1f} raw {r0:6.2f} med {r1:6.2f}")
ring = [(round(A[0] + q * np.sin(np.radians(b0)), 2), round(A[1] + q * np.cos(np.radians(b0)), 2)) for b0, q in zip(B, Rm)]
xs, ys = zip(*ring); area = 0.5 * abs(sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(xs))))
print("area", round(area, 1), "x", min(xs), max(xs), "y", min(ys), max(ys))
# profile
Rb = np.interp(b, np.r_[B, 360], np.r_[Rm, Rm[0]])
s = r / Rb
clean = (b < TREE[0]) | (b >= TREE[1])
prof = []
for lo in np.arange(0, 1.0, 0.05):
    q = P[clean & (s >= lo) & (s < lo + .05), 2]
    prof.append((round(lo + .025, 3), round(float(np.median(q)), 2), len(q)))
print("profile", prof)
# per-bearing eave z (canopy returns s 0.9-1.0)
for b0 in range(0, 360, 45):
    m = (abs(((b - b0 + 180) % 360) - 180) <= 22.5) & (s > 0.9) & (s < 1.0) & (P[:, 2] < 5)
    print("eave z", b0, np.round(np.percentile(P[m, 2], [10, 50, 90]), 2) if m.sum() else "-")
json.dump({"A": A.tolist(), "bearings": B.tolist(), "R": Rm.round(2).tolist(), "ring": ring, "profile": prof},
          open("src/_outline.json", "w"), indent=1)
