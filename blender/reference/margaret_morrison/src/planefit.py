"""Robust roof-plane fit on REF lidar points in the Margaret Morrison grid frame G (TH from env TH, default -15.5).
`uv run python ../blender/reference/margaret_morrison/src/planefit.py "label u0 u1 v0 v1 zmin zmax" ...`
prints  z = a + b*(u-u0) + c*(v-v0)  for each box (3 passes, drops |res| > 0.25 m), with n and median |res|.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

import os
TH = float(os.environ.get("TH", "-15.5"))
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
for b in sys.argv[1:]:
    lab, *nums = b.split()
    u0, u1, v0, v1, z0, z1 = map(float, nums)
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= z0) & (Z <= z1)
    uu, vv, zz = U[m] - u0, V[m] - v0, Z[m]
    keep = np.ones(len(zz), bool)
    for it in range(3):
        A = np.c_[np.ones(keep.sum()), uu[keep], vv[keep]]
        coef, *_ = np.linalg.lstsq(A, zz[keep], rcond=None)
        res = zz - (coef[0] + coef[1] * uu + coef[2] * vv)
        keep = np.abs(res) < (0.6 if it == 0 else 0.25)
    print("%-10s abs (%.3f, %.4f, %.4f)" % (lab, coef[0] - coef[1] * u0 - coef[2] * v0, coef[1], coef[2]))
    print("%-10s n %5d/%5d  z0 %.2f  dz/du %+.3f  dz/dv %+.3f  med|r| %.3f  corners(u0v0,u1v0,u0v1,u1v1) %.2f %.2f %.2f %.2f" % (
        lab, keep.sum(), m.sum(), coef[0], coef[1], coef[2], np.median(np.abs(res[keep])),
        coef[0], coef[0] + coef[1] * (u1 - u0), coef[0] + coef[2] * (v1 - v0), coef[0] + coef[1] * (u1 - u0) + coef[2] * (v1 - v0)))
