# iterative circle fit to the eave edge on tree-free bearings; python src/eave2.py cx cy
import sys, numpy as np
P = np.load("src/_pts.npy")
cx, cy = float(sys.argv[1]), float(sys.argv[2])
CLEAN = [(0, 125), (250, 360)]
for it in range(6):
    d = P[:, :2] - [cx, cy]
    r = np.hypot(d[:, 0], d[:, 1]); a = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
    m = (r < 13.8) & (P[:, 2] > 3.2) & (P[:, 2] < 4.6)
    E = []
    for s in range(0, 360, 5):
        if not any(lo <= s < hi for lo, hi in CLEAN): continue
        sel = m & (a >= s) & (a < s + 5)
        if sel.sum() < 5: continue
        e = np.percentile(r[sel], 98); th = np.radians(s + 2.5)
        E.append((cx + e * np.sin(th), cy + e * np.cos(th), s))
    E = np.array(E)
    A = np.c_[2 * E[:, 0], 2 * E[:, 1], np.ones(len(E))]; b = (E[:, :2] ** 2).sum(1)
    c = np.linalg.lstsq(A, b, rcond=None)[0]; R = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    cx, cy = c[0], c[1]
    res = np.hypot(E[:, 0] - cx, E[:, 1] - cy) - R
    print(it, "centre", round(cx, 2), round(cy, 2), "R", round(R, 2), "rms", round(float(np.sqrt((res ** 2).mean())), 2))
for (x, y, s), q in zip(E, res):
    print(int(s), round(q, 2), end=" | ")
print()
