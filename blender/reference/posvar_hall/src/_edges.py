"""Edge profiles: python _edges.py axis lo hi a0 a1 zlo zhi
axis=u: strip v in [lo,hi], scan u from a0 to a1; prints transitions of fill fraction of z in [zlo,zhi]."""
import json, sys
import numpy as np
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
Z = np.load(R + "src/_grid05.npy"); m = json.load(open(R + "src/_grid05.json"))
u0, v0, g = m["u0"], m["v0"], m["g"]
ax, lo, hi, a0, a1, zlo, zhi = sys.argv[1], *map(float, sys.argv[2:8])
out = []
k = a0
while k <= a1:
    if ax == "u":
        i = int((k - u0) / g); j0, j1 = int((lo - v0) / g), int((hi - v0) / g)
        col = Z[j0:j1, i]
    else:
        j = int((k - v0) / g); i0, i1 = int((lo - u0) / g), int((hi - u0) / g)
        col = Z[j, i0:i1]
    f = np.mean((col >= zlo) & (col <= zhi))
    med = np.nanmedian(np.where((col >= zlo) & (col <= zhi), col, np.nan)) if f > 0 else float("nan")
    out.append((k, f, med))
    k += g
prev = None
for k, f, med in out:
    s = 1 if f >= 0.5 else 0
    if prev is None or s != prev:
        print(f"{ax}={k:8.2f} fill={f:.2f} med={med:.2f} -> {'IN' if s else 'out'}")
    prev = s
