# Lidar z-grid printer for Neville Apartments (analysis helper, not part of the model).
# usage: python zgrid.py x0 x1 y0 y1 cell [stat]   stat = max|p50|min|n|spread
import json, sys
import numpy as np
import os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
x0, x1, y0, y1, c = map(float, sys.argv[1:6]); st = sys.argv[6] if len(sys.argv) > 6 else "max"
nx, ny = int((x1 - x0) / c), int((y1 - y0) / c)
print("      " + "".join(f"{x0 + i * c:6.0f}" if i % 2 == 0 else "      " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    yy = y0 + j * c
    row = []
    for i in range(nx):
        xx = x0 + i * c
        m = (P[:, 0] >= xx) & (P[:, 0] < xx + c) & (P[:, 1] >= yy) & (P[:, 1] < yy + c)
        z = P[m, 2]
        if len(z) == 0: row.append("     ."); continue
        v = {"max": z.max(), "p50": np.median(z), "min": z.min(), "n": len(z), "spread": np.percentile(z, 90) - np.percentile(z, 10)}[st]
        row.append(f"{v:6.1f}")
    print(f"{yy:6.1f}" + "".join(row))
