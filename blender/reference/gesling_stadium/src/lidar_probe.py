"""Lidar probes used for the Gesling Stadium massing (run from pipeline/, which has numpy/scipy/shapely):

  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py vprof <u0> <u1>        # z per 0.25 m of v
  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py uprof <v0> <v1> <zmin>  # high points per 0.5 m of u
  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py rake                    # rake plane fit per section
  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py masts                   # mast heads (z > 34) on the site
  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py box <x0> <x1> <y0> <y1> [zmin]  # max-z grid, 1 m
  uv run python ../blender/reference/gesling_stadium/src/lidar_probe.py scoreboard              # east-end scoreboard fit

Points come from ref_site.json (the leisure=stadium outline way/220799873 + 15 m; above-ground returns only, so
anything lower than ~1.5 m over the DEM is absent). Frame G as in massing.py: origin (411.95, -131.83), -16.216 deg.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
site = json.loads((HERE / "ref_site.json").read_text())
P = np.array(site["points"]).reshape(-1, 3)
dem = site["dem"]
E = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
ii = np.clip(((P[:, 0] - dem["x0"]) / dem["cell"]).round().astype(int), 0, dem["nx"] - 1)
jj = np.clip(((P[:, 1] - dem["y0"]) / dem["cell"]).round().astype(int), 0, dem["ny"] - 1)
H = P[:, 2] - E[jj, ii]
TH = math.atan2(-27.90, 95.93)
C, S = math.cos(TH), math.sin(TH)
dx, dy = P[:, 0] - 411.95, P[:, 1] + 131.83
u, v, z = dx * C + dy * S, -dx * S + dy * C, P[:, 2]

cmd, args = sys.argv[1], [float(a) for a in sys.argv[2:]]
if cmd == "vprof":
    m = (u >= args[0]) & (u < args[1])
    for vb in np.arange(-15, 4, 0.25):
        mm = m & (v >= vb) & (v < vb + 0.25)
        if mm.sum():
            print("v %6.2f n%4d p10 %.2f p50 %.2f p90 %.2f max %.2f" % (vb, mm.sum(), *np.percentile(z[mm], [10, 50, 90]), z[mm].max()))
elif cmd == "uprof":
    m = (v >= args[0]) & (v < args[1]) & (z > args[2])
    for ub in np.arange(-15, 115, 0.5):
        mm = m & (u >= ub) & (u < ub + 0.5)
        if mm.sum():
            print("u %6.1f n%3d max %.2f p50 %.2f v %.2f..%.2f" % (ub, mm.sum(), z[mm].max(), np.median(z[mm]), v[mm].min(), v[mm].max()))
elif cmd == "rake":
    for a, b in ((1, 20), (22, 39), (62, 78), (81, 99), (1, 99)):
        m = (u > a) & (u < b) & (v > -11.6) & (v < -2.4) & (z < 24) & ~((u > 40) & (u < 60))
        k, c0 = np.polyfit(v[m], z[m], 1)
        keep = np.abs(z[m] - (k * v[m] + c0)) < 0.5
        k, c0 = np.polyfit(v[m][keep], z[m][keep], 1)
        r = z[m][keep] - (k * v[m][keep] + c0)
        print("u %d-%d z = %.3f + %.4f v  (z(-11.9) %.2f, z(-2.25) %.2f) rms %.2f" % (a, b, c0, k, c0 - 11.9 * k, c0 - 2.25 * k, np.sqrt((r ** 2).mean())))
elif cmd == "masts":
    from scipy.spatial import cKDTree
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    Q = P[P[:, 2] > 34.0]
    pairs = cKDTree(Q[:, :2]).query_pairs(2.0, output_type="ndarray")
    M = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(Q), len(Q)))
    n, lab = cg.connected_components(M, directed=False)
    for k in range(n):
        q = Q[lab == k]
        if len(q) < 4:
            continue
        if np.ptp(q[:, 0]) > 7 or np.ptp(q[:, 1]) > 7:
            print("tree/building n%d (%.1f, %.1f) zmax %.1f" % (len(q), q[:, 0].mean(), q[:, 1].mean(), q[:, 2].max()))
            continue
        w, vec = np.linalg.eigh(np.cov((q[:, :2] - q[:, :2].mean(0)).T))
        ang = math.degrees(math.atan2(vec[1, 1], vec[0, 1]))
        print("head n%3d (%.1f, %.1f) z %.2f-%.2f long axis %.0f deg" % (len(q), q[:, 0].mean(), q[:, 1].mean(), q[:, 2].min(), q[:, 2].max(), ang))
elif cmd == "box":
    x0, x1, y0, y1 = args[:4]
    zmin = args[4] if len(args) > 4 else 0
    m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1) & (z >= zmin)
    B = P[m]
    for y in np.arange(y1 - 1, y0 - 1, -1.0):
        row = []
        for x in np.arange(x0, x1, 1.0):
            mm = (B[:, 0] >= x) & (B[:, 0] < x + 1) & (B[:, 1] >= y) & (B[:, 1] < y + 1)
            row.append("%4.1f" % B[mm, 2].max() if mm.any() else "  . ")
        print("%6.0f " % y + " ".join(row))
    print("x      " + " ".join("%4d" % x for x in np.arange(x0, x1, 1.0)))
elif cmd == "scoreboard":
    m = (P[:, 0] > 533) & (P[:, 0] < 540) & (P[:, 1] > -235) & (P[:, 1] < -224.5) & (z > 25.5) & (z < 28)
    q = P[m]
    c0 = q[:, :2].mean(0)
    w, vec = np.linalg.eigh(np.cov((q[:, :2] - c0).T))
    ax = vec[:, 1]
    p = (q[:, :2] - c0) @ ax
    print("top edge n%d centre (%.2f, %.2f) axis %.1f deg length %.2f z p50 %.2f max %.2f ground %.2f" % (
        len(q), *c0, math.degrees(math.atan2(ax[1], ax[0])), np.ptp(p), np.median(q[:, 2]), q[:, 2].max(), (q[:, 2] - H[m]).mean()))
