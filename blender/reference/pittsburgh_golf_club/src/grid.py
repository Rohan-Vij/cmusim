"""ASCII max-surface map in a rotated frame: per cell the p90 lidar z minus <base> (2 digits, '..' = no points).
cd pipeline && uv run python ../blender/reference/pittsburgh_golf_club/src/grid.py <th> <u0> <u1> <v0> <v1> [cell] [base]"""
import json, sys, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
th = math.radians(float(sys.argv[1])); u0, u1, v0, v1 = map(float, sys.argv[2:6])
c = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0; base = float(sys.argv[7]) if len(sys.argv) > 7 else 40
C, S = math.cos(th), math.sin(th)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
nx, ny = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
iu = np.floor((U - u0) / c).astype(int); iv = np.floor((V - v0) / c).astype(int)
ok = (iu >= 0) & (iu < nx) & (iv >= 0) & (iv < ny)
cells = {}
for a, b, z in zip(iu[ok], iv[ok], P[ok, 2]): cells.setdefault((a, b), []).append(z)
print("      " + "".join(f"{int(u0 + i * c) % 100:3d}" for i in range(nx)))
for j in range(ny - 1, -1, -1):
    row = []
    for i in range(nx):
        z = cells.get((i, j))
        row.append(" .." if not z else f"{min(99, max(0, int(round(np.percentile(z, 90) - base)))):3d}")
    print(f"{v0 + j * c:6.0f}" + "".join(row))
