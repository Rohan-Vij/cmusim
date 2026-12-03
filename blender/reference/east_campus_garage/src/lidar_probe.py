"""Lidar probes for the East Campus Garage massing (run from pipeline/, which has numpy):

  uv run python ../blender/reference/east_campus_garage/src/lidar_probe.py grid <step> [stat] [u0 u1 v0 v1]   # z grid in frame G
  uv run python ../blender/reference/east_campus_garage/src/lidar_probe.py vprof <u0> <u1> [zmin]  # z per 0.5 m of v
  uv run python ../blender/reference/east_campus_garage/src/lidar_probe.py uprof <v0> <v1> [zmin]  # z per 1 m of u
  uv run python ../blender/reference/east_campus_garage/src/lidar_probe.py hist <u0> <u1> <v0> <v1>  # z histogram (0.25 m)
  uv run python ../blender/reference/east_campus_garage/src/lidar_probe.py dsm|dem <step> [u0 u1 v0 v1]    # 1 m rasters sampled in frame G

Frame G is the Gesling Stadium hero's frame (blender/reference/gesling_stadium/NOTES.md): origin (411.95, -131.83),
the west end of the garage/stadium shared edge, rotated -16.216 deg. u runs ESE along the garage, v NNE across it:
v = 0 is the shared edge with the grandstand, v ~ 34 is the Forbes Avenue side.
Points are class-1 returns > 1.5 m above bare earth (USGS 3DEP 2024).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
ref = json.loads((HERE / "ref.json").read_text())
P = np.array(ref["points"]).reshape(-1, 3)
TH = math.atan2(-27.90, 95.93)
C, S = math.cos(TH), math.sin(TH)
OX, OY = 411.95, -131.83
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u, v, z = dx * C + dy * S, -dx * S + dy * C, P[:, 2]


def G(uu, vv):
    return OX + uu * C - vv * S, OY + uu * S + vv * C


def raster(key, uu, vv):
    d = ref[key]
    x, y = G(uu, vv)
    i = np.clip(np.round((x - d["x0"]) / d["cell"]).astype(int), 0, d["nx"] - 1)
    j = np.clip(np.round((y - d["y0"]) / d["cell"]).astype(int), 0, d["ny"] - 1)
    return np.array(d["z"]).reshape(d["ny"], d["nx"])[j, i]


cmd, args = sys.argv[1], sys.argv[2:]
if cmd == "grid":
    st = float(args[0])
    stat = args[1] if len(args) > 1 else "max"
    u0, u1, v0, v1 = [float(a) for a in args[2:6]] if len(args) >= 6 else (-46, 146, -8, 38)
    for vb in np.arange(v1 - st, v0 - st, -st):
        row = []
        for ub in np.arange(u0, u1, st):
            m = (u >= ub) & (u < ub + st) & (v >= vb) & (v < vb + st)
            if not m.any():
                row.append("  . ")
            else:
                q = z[m]
                val = q.max() if stat == "max" else np.median(q) if stat == "p50" else q.min() if stat == "min" else len(q)
                row.append("%4.1f" % val if stat != "n" else "%4d" % val)
        print("%6.1f " % vb + " ".join(row))
    print("u      " + " ".join("%4d" % ub for ub in np.arange(u0, u1, st)))
elif cmd in ("dsm", "dem"):
    st = float(args[0])
    u0, u1, v0, v1 = [float(a) for a in args[1:5]] if len(args) >= 5 else (-46, 146, -8, 38)
    for vb in np.arange(v1 - st, v0 - st, -st):
        uu = np.arange(u0, u1, st) + st / 2
        zz = raster(cmd, uu, np.full_like(uu, vb + st / 2))
        print("%6.1f " % vb + " ".join("%4.1f" % q for q in zz))
    print("u      " + " ".join("%4d" % ub for ub in np.arange(u0, u1, st)))
elif cmd == "vprof":
    a = [float(x) for x in args]
    zmin = a[2] if len(a) > 2 else 0
    m = (u >= a[0]) & (u < a[1]) & (z >= zmin)
    for vb in np.arange(-8, 38, 0.5):
        mm = m & (v >= vb) & (v < vb + 0.5)
        if mm.sum():
            print("v %6.2f n%4d p10 %.2f p50 %.2f p90 %.2f max %.2f" % (vb, mm.sum(), *np.percentile(z[mm], [10, 50, 90]), z[mm].max()))
elif cmd == "uprof":
    a = [float(x) for x in args]
    zmin = a[2] if len(a) > 2 else 0
    m = (v >= a[0]) & (v < a[1]) & (z >= zmin)
    for ub in np.arange(-48, 148, 1.0):
        mm = m & (u >= ub) & (u < ub + 1)
        if mm.sum():
            print("u %6.1f n%4d p10 %.2f p50 %.2f p90 %.2f max %.2f" % (ub, mm.sum(), *np.percentile(z[mm], [10, 50, 90]), z[mm].max()))
elif cmd == "hist":
    a = [float(x) for x in args]
    m = (u >= a[0]) & (u < a[1]) & (v >= a[2]) & (v < a[3])
    h, e = np.histogram(z[m], bins=np.arange(16, 45, 0.25))
    for k in range(len(h)):
        if h[k]:
            print("%.2f %5d %s" % (e[k], h[k], "#" * min(80, h[k] // 5 + 1)))
elif cmd == "poles":
    # clusters of returns above zmin (default 30.0) inside the garage band: light poles, stair towers, masts
    zmin = float(args[0]) if args else 30.0
    m = (z > zmin) & (v > -8) & (v < 36) & (u > -46) & (u < 146)
    Q = np.c_[u[m], v[m], z[m]]
    lab = -np.ones(len(Q), int)
    k = 0
    for i in range(len(Q)):
        if lab[i] >= 0:
            continue
        stack = [i]
        lab[i] = k
        while stack:
            j = stack.pop()
            near = np.where((lab < 0) & (np.abs(Q[:, 0] - Q[j, 0]) < 1.5) & (np.abs(Q[:, 1] - Q[j, 1]) < 1.5))[0]
            lab[near] = k
            stack += list(near)
        k += 1
    for c in range(k):
        q = Q[lab == c]
        x, y = G(q[:, 0].mean(), q[:, 1].mean())
        print("n%4d u %7.2f v %6.2f  (%.1f, %.1f)  extent %.1f x %.1f  z %.2f-%.2f" % (
            len(q), q[:, 0].mean(), q[:, 1].mean(), x, y, np.ptp(q[:, 0]), np.ptp(q[:, 1]), q[:, 2].min(), q[:, 2].max()))
