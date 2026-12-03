"""Lidar-only cells of the verify IoU (approximation outside Blender): DSM cells within 6 m of the OSM outline whose
dsm - dem > 2.5 and that are > 1 cell from the model plan (union of the massing rectangles in G, hard-coded below).
Prints each cell in G with dsm, dem, hag and the raw-point spread (p10/p90) so trees (wide spread) separate from
structures (tight). uv run python from pipeline/."""
import json, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
P = np.load(D / "src" / "_pts.npy")
TH = 28.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
PU = P[:, 0] * c + P[:, 1] * s; PV = -P[:, 0] * s + P[:, 1] * c; PZ = P[:, 2]
RECTS = [(182.7, 233.4, -513.2, -505.15), (185.25, 233.4, -517.85, -505.15), (222.3, 233.4, -519.75, -505.15), (231.0, 273.6, -524.95, -512.2),
         (221.1, 231.0, -524.95, -517.85), (221.1, 234.6, -535.0, -524.95)]
def in_model(u, v, d=0.0):
    return any(u0 - d <= u <= u1 + d and v0 - d <= v <= v1 + d for u0, u1, v0, v1 in RECTS)
ring = r["footprint"][0]
def near(x, y, d):
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < d: return True
    return False
def pip(x, y):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
ds, de = r["dsm"], r["dem"]
nx = ds["nx"]
out = []
for j in range(ds["ny"]):
    for i in range(nx):
        x, y = ds["x0"] + i * ds["cell"], ds["y0"] + j * ds["cell"]
        if not (pip(x, y) or near(x, y, 6.0)): continue
        zd, zg = ds["z"][j * nx + i], de["z"][j * nx + i]
        if zd - zg <= 2.5: continue
        u, v = x * c + y * s, -x * s + y * c
        if in_model(u, v, 1.45): continue
        k = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        z = PZ[k]
        out.append((u, v, zd, zg, z.size, np.percentile(z, 10) if z.size else 0, np.percentile(z, 90) if z.size else 0))
print(len(out), "lidar-only cells")
for u, v, zd, zg, n, p10, p90 in sorted(out, key=lambda t: (round(t[1]), t[0])):
    print("u %6.1f v %7.1f  dsm %5.1f dem %5.1f hag %4.1f  n %3d p10 %5.1f p90 %5.1f %s" % (u, v, zd, zg, zd - zg, n, p10, p90, "TREE?" if p90 - p10 > 1.5 else ""))
