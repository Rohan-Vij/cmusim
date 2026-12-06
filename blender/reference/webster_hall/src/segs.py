# segs.py y0 y1 ystep : per world row (y..y+0.5), x segments of each height class (0.5 m cells, max z)
import sys
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall/src/_pts.npy")
y0, y1, ys = [float(a) for a in sys.argv[1:4]]
classes = [(12, 18, "L"), (18, 22, "C"), (22, 28, "R"), (36, 42.5, "k"), (42.5, 48.2, "o"), (48.2, 53, "q"), (53, 62, "T")]
cell = 0.5
for y in np.arange(y0, y1, ys):
    m = (P[:, 1] >= y) & (P[:, 1] < y + cell) & (P[:, 0] > -535) & (P[:, 0] < -425)
    xs = np.floor((P[m, 0] + 535) / cell).astype(int); zz = P[m, 2]
    G = np.full(int(110 / cell), np.nan)
    for i, h in zip(xs, zz):
        if np.isnan(G[i]) or h > G[i]: G[i] = h
    lab = []
    for h in G:
        c = " "
        if not np.isnan(h):
            for lo, hi, ch in classes:
                if lo <= h < hi: c = ch
            if c == " ": c = "."
        lab.append(c)
    out = []; i = 0
    while i < len(lab):
        j = i
        while j < len(lab) and lab[j] == lab[i]: j += 1
        if lab[i] not in " ." and j - i >= 2:
            out.append(f"{lab[i]}[{-535 + i*cell:.1f},{-535 + j*cell:.1f}]")
        i = j
    print(f"y {y:6.1f}: " + " ".join(out))
