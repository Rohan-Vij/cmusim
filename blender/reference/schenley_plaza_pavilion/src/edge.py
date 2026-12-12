# eave edge radius per bearing about a centre, z band 3.2-4.4; python src/edge.py cx cy step
import sys, numpy as np
P = np.load("src/_pts.npy")
cx, cy, st = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
d = P[:, :2] - [cx, cy]
r = np.hypot(d[:, 0], d[:, 1]); a = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
m = (r < 13.5) & (r > 8) & (P[:, 2] > 3.2) & (P[:, 2] < 4.4)
out = []
for s in np.arange(0, 360, st):
    sel = m & (a >= s) & (a < s + st)
    if sel.sum() < 3: out.append((s, np.nan, 0)); continue
    out.append((s, np.max(r[sel]), sel.sum()))
for s, e, n in out:
    print(f"{s:5.0f} {e:6.2f} {n:3d} " + "#" * int(max(0, (e - 9) * 10)) if e == e else f"{s:5.0f}   -")
