"""roofunits TH u0 u1 v0 v1 zroof : clusters of returns > zroof+0.35 on a flat roof (0.5 m cells, 8-connected)."""
import json, math, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
TH, u0, u1, v0, v1, zr = map(float, sys.argv[1:7])
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > zr + 0.35) & (Z < zr + 4)
st = 0.5
cells = {}
for u, v, z in zip(U[m], V[m], Z[m]):
    cells.setdefault((int((u - u0) // st), int((v - v0) // st)), []).append(z)
cells = {k: x for k, x in cells.items() if len(x) >= 2}
seen = set()
for k in cells:
    if k in seen: continue
    stack, grp = [k], []
    seen.add(k)
    while stack:
        a = stack.pop(); grp.append(a)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                b = (a[0] + di, a[1] + dj)
                if b in cells and b not in seen:
                    seen.add(b); stack.append(b)
    zs = np.concatenate([cells[g] for g in grp])
    if len(grp) < 2: continue
    iu = [g[0] for g in grp]; iv = [g[1] for g in grp]
    print("u %.1f-%.1f v %.1f-%.1f cells %d z p50 %.2f max %.2f" % (u0 + min(iu) * st, u0 + (max(iu) + 1) * st, v0 + min(iv) * st, v0 + (max(iv) + 1) * st, len(grp), np.median(zs), zs.max()))
