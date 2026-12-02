"""Smith Hall roof analysis (uv run python from pipeline/). Fits the four hip-roof planes to the raw REF lidar
points in grid G (TH = 2.5 deg), prints plane equations, eave/ridge lines, and clusters rooftop objects
(points > 0.35 m above the fitted roof). Numbers feed src/massing.py.
"""
import json
import math
from pathlib import Path

import numpy as np

TH = 2.5
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]

UW, UE, VS, VN = -36.6, 19.42, -124.18, -104.46
box = (U > UW - 0.5) & (U < UE + 0.5) & (V > VS - 0.5) & (V < VN + 0.5) & (Z > 11.5)
VC = 0.5 * (VS + VN)


def fit(mask):
    A = np.c_[U[mask], V[mask], np.ones(mask.sum())]
    sol = None
    m = np.ones(mask.sum(), bool)
    for _ in range(4):
        sol, *_ = np.linalg.lstsq(A[m], Z[mask][m], rcond=None)
        res = Z[mask] - A @ sol
        m = np.abs(res) < 0.25
    res = Z[mask] - A @ sol
    return sol, np.median(np.abs(res[m])), m.sum()


# initial masks well inside each plane
south = box & (V < VC - 1.5) & (V > VS + 0.8) & (U > -25) & (U < 9)
north = box & (V > VC + 1.5) & (V < VN - 0.8) & (U > -25) & (U < 9)
west = box & (U < UW + 6.5) & (U > UW + 0.8) & (np.abs(V - VC) < 3)
east = box & (U > UE - 6.5) & (U < UE - 0.8) & (np.abs(V - VC) < 3)
planes = {}
for n, m in (("south", south), ("north", north), ("west", west), ("east", east)):
    sol, mad, k = fit(m)
    planes[n] = sol
    print("%-5s z = %.4f u + %.4f v + %.3f   slope %.1f deg  mad %.3f n %d" % (
        n, sol[0], sol[1], sol[2], math.degrees(math.atan(math.hypot(sol[0], sol[1]))), mad, k))


def zp(n, u, v):
    a, b, d = planes[n]
    return a * u + b * v + d


# ridge: south == north plane -> v as function of u (nearly constant)
a1, b1, d1 = planes["south"]
a2, b2, d2 = planes["north"]
for u in (-25.0, -8.0, 9.0):
    v = ((a2 - a1) * u + d2 - d1) / (b1 - b2)
    print("ridge at u=%.1f: v=%.2f z=%.2f" % (u, v, zp("south", u, v)))
vr = ((a2 - a1) * -8 + d2 - d1) / (b1 - b2)
zr = zp("south", -8, vr)
# hip ends: west plane meets ridge height
aw, bw, dw = planes["west"]
ae, be, de = planes["east"]
print("ridge west end u=%.2f  east end u=%.2f (at z=%.2f, v=%.2f)" % ((zr - bw * vr - dw) / aw, (zr - be * vr - de) / ae, zr, vr))
for n, (u, v) in (("south", (-8, VS)), ("north", (-8, VN)), ("west", (UW, VC)), ("east", (UE, VC))):
    print("eave z at %s edge (%.2f, %.2f): %.2f" % (n, u, v, zp(n, u, v)))

# roof model: max of... min of the four planes (a hip roof is the lower envelope)
zroof = np.minimum.reduce([zp(n, U, V) for n in planes])
res = Z - zroof
obj = box & (res > 0.35) & (U > UW + 0.3) & (U < UE - 0.3) & (V > VS + 0.3) & (V < VN - 0.3)
print("roof residual (all in box) median abs %.3f, p95 %.3f" % (np.median(np.abs(res[box])), np.percentile(np.abs(res[box]), 95)))
# cluster rooftop objects on a 0.5 m grid
pts = np.c_[U[obj], V[obj], Z[obj], res[obj]]
cells = {}
for p in pts:
    cells.setdefault((int(math.floor(p[0] / 0.5)), int(math.floor(p[1] / 0.5))), []).append(p)
seen, clusters = set(), []
for k0 in cells:
    if k0 in seen:
        continue
    stack, comp = [k0], []
    seen.add(k0)
    while stack:
        k = stack.pop()
        comp.extend(cells[k])
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                kk = (k[0] + di, k[1] + dj)
                if kk in cells and kk not in seen:
                    seen.add(kk)
                    stack.append(kk)
    comp = np.array(comp)
    if len(comp) >= 3:
        clusters.append(comp)
clusters.sort(key=lambda a: a[:, 0].mean())
print("rooftop objects (n>=3):")
for cl in clusters:
    print("  u %.2f..%.2f  v %.2f..%.2f  n %3d  zmax %.2f  above roof max %.2f" % (
        cl[:, 0].min(), cl[:, 0].max(), cl[:, 1].min(), cl[:, 1].max(), len(cl), cl[:, 2].max(), cl[:, 3].max()))

