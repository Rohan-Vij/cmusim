"""Lidar section in G (TH from env TH, default -15.5): `python section.py "<axis> c0 c1 a0 a1 [step]" ...`
axis u walks u from a0 to a1 over the band v in c0..c1 and prints p95 z (and the DEM ground) per step."""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

TH = float(os.environ.get("TH", "-15.5"))
D = Path(__file__).resolve().parent
P = np.load(D / "_pts.npy").astype(float)
r = json.load(open(D.parent / "ref.json"))
dem = r["dem"]
DG = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]


def ground(u, v):
    x, y = u * c - v * s, u * s + v * c
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return DG[j, i]


for spec in sys.argv[1:]:
    ax, *nums = spec.split()
    c0, c1, a0, a1 = map(float, nums[:4])
    st = float(nums[4]) if len(nums) > 4 else 0.5
    A, C = (U, V) if ax == "u" else (V, U)
    sel = (C >= c0) & (C <= c1)
    As, Zs = A[sel], Z[sel]
    out = []
    a = a0
    while a < a1 - 1e-9:
        m = (As >= a) & (As < a + st)
        cm = (c0 + c1) / 2
        g = ground(a, cm) if ax == "u" else ground(cm, a)
        out.append("%.2f:%s/%d(g%.1f)" % (a + st / 2, ("%.2f" % np.percentile(Zs[m], 95)) if m.sum() else "-", m.sum(), g))
        a += st
    print("== %s" % spec)
    for k in range(0, len(out), 8):
        print("   " + "  ".join(out[k:k + 8]))
