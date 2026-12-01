"""Auto-extract rooftop mechanical boxes / screens of the CIC from REF lidar -> roof_boxes.json.

    cd pipeline && uv run python ../blender/reference/cic/src/extract_roof.py

Max-z raster (0.5 m) of raw points in the building's grid frame (rotated 2.57 deg CCW), restricted to
the top-floor polygon inset by 1.2 m (drops the parapet). Cells above three thresholds form layers;
each layer's connected components are covered greedily by maximal rectangles (>= MIN_AREA m2).
A rectangle's top is the median max-z of its cells (clipped to the layer). Higher layers nest in lower.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geom  # noqa: E402

ROOT = HERE.parents[3]
ref = json.load(open(ROOT / "blender/reference/cic/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)

TH = math.radians(2.57)
C, S = math.cos(TH), math.sin(TH)
to_uv = lambda x, y: (x * C + y * S, -x * S + y * C)
to_xy = lambda u, v: (u * C - v * S, u * S + v * C)

RES = 0.5
MIN_AREA = 2.0
LAYERS = [(geom.Z_ROOF + 0.9, 23.9), (23.9, 26.0), (26.0, 40.0)]  # ~22.9 screens/units, ~24.7, 27.1 penthouse

roofpoly = geom.ccw(geom.offset(geom.ccw(geom.upper_poly()), 1.2))


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


U, V = to_uv(P[:, 0], P[:, 1])
u0, u1 = U[(P[:, 2] > 15)].min(), U[(P[:, 2] > 15)].max()
bb = [to_uv(x, y) for x, y in roofpoly]
u0, u1 = min(b[0] for b in bb) - 1, max(b[0] for b in bb) + 1
v0, v1 = min(b[1] for b in bb) - 1, max(b[1] for b in bb) + 1
nu, nv = int((u1 - u0) / RES) + 1, int((v1 - v0) / RES) + 1
Z = np.full((nv, nu), -99.0)
k = (U > u0) & (U < u1) & (V > v0) & (V < v1)
np.maximum.at(Z, (((V[k] - v0) / RES).astype(int), ((U[k] - u0) / RES).astype(int)), P[k, 2])
inside = np.zeros_like(Z, bool)
for j in range(nv):
    for i in range(nu):
        inside[j, i] = pip(*to_xy(u0 + (i + .5) * RES, v0 + (j + .5) * RES), roofpoly)


def max_rect(M):
    """largest all-True axis rectangle in M -> (area, j0, j1, i0, i1) inclusive-exclusive"""
    h = np.zeros(M.shape[1], int)
    best = (0, 0, 0, 0, 0)
    for j in range(M.shape[0]):
        h = np.where(M[j], h + 1, 0)
        st = []
        for i in range(M.shape[1] + 1):
            cur = h[i] if i < M.shape[1] else 0
            start = i
            while st and st[-1][1] >= cur:
                s, hh = st.pop()
                a = hh * (i - s)
                if a > best[0]:
                    best = (a, j - hh + 1, j + 1, s, i)
                start = s
            st.append((start, cur))
    return best


boxes = []
for li, (zlo, zhi) in enumerate(LAYERS):
    M = (Z >= zlo) & inside
    M = ndimage.binary_closing(M, iterations=1) & inside
    M = ndimage.binary_opening(M, iterations=1)
    while True:
        a, j0, j1, i0, i1 = max_rect(M)
        if a * RES * RES < MIN_AREA:
            break
        cells = Z[j0:j1, i0:i1]
        zs = cells[cells >= zlo]
        top = float(np.median(np.clip(zs, zlo, zhi))) if len(zs) else zlo
        M[j0:j1, i0:i1] = False
        ua, ub, va, vb = u0 + i0 * RES, u0 + i1 * RES, v0 + j0 * RES, v0 + j1 * RES
        poly = [to_xy(ua, va), to_xy(ub, va), to_xy(ub, vb), to_xy(ua, vb)]
        boxes.append({"layer": li, "top": round(top, 2), "area": round(a * RES * RES, 1),
                      "poly": [(round(x, 3), round(y, 3)) for x, y in poly]})

out = HERE / "roof_boxes.json"
json.dump(boxes, open(out, "w"), indent=1)
print(len(boxes), "boxes ->", out)
for b in boxes:
    print(b["layer"], b["top"], b["area"])
