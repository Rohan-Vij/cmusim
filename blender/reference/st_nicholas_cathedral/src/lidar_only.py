"""List DSM cells the verify step counts as lidar-only (DSM > 2.5 m over DEM, within 6 m of the OSM footprint, more than
one cell from the model's plan).  Model plan = the rectangles below (keep in step with massing.py).
Writes renders/analysis/lidar_only.txt (cell x, y, u, v, dsm-dem, and the lidar point p90 height in the cell)."""
import json, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
RECTS = [(-398.3, -357.7, -34.45, -9.8), (-394.5, -358.9, -10.85, 1.2), (-394.5, -380.5, -4.0, 3.85), (-382.4, -358.6, 1.2, 34.0), (-376.4, -370.7, 34.0, 36.9)]
fp = r["footprint"][0]
def inring(x, y, ring):
    c = False
    for i in range(len(ring)):
        (xa, ya), (xb, yb) = ring[i], ring[(i + 1) % len(ring)]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: c = not c
    return c
def dseg(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        a, b = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)]); p = np.array([x, y])
        t = max(0, min(1, (p - a) @ (b - a) / ((b - a) @ (b - a))))
        best = min(best, np.linalg.norm(a + (b - a) * t - p))
    return best
d, g = r["dsm"], r["dem"]
nx, ny = d["nx"], d["ny"]
pts = np.load(D / "src/_pts.npy")
cov_l, cov_m = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not inring(x, y, fp) and dseg(x, y, fp) >= 6: continue
        u, v = x * C + y * S, -x * S + y * C
        if any(a <= u <= b and c <= v <= e for a, b, c, e in RECTS): cov_m.add((i, j))
        if d["z"][j * nx + i] - g["z"][j * nx + i] > 2.5: cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
out = []
for i, j in sorted(cov_l - dil, key=lambda k: (k[1], k[0])):
    x, y = d["x0"] + i, d["y0"] + j
    u, v = x * C + y * S, -x * S + y * C
    m = (np.abs(pts[:, 0] - x - 0.5) < 0.5) & (np.abs(pts[:, 1] - y - 0.5) < 0.5)
    zz = pts[m, 2]
    out.append("%7.1f %7.1f  u %7.1f v %6.1f  dsm-dem %5.1f  pts %3d p10 %5.1f p90 %5.1f" % (
        x, y, u, v, d["z"][j * nx + i] - g["z"][j * nx + i], len(zz),
        np.percentile(zz, 10) if len(zz) else -1, np.percentile(zz, 90) if len(zz) else -1))
(D / "renders/analysis").mkdir(parents=True, exist_ok=True)
(D / "renders/analysis/lidar_only.txt").write_text("\n".join(out))
print(len(out), "lidar-only cells; union", len(cov_l | cov_m))
print("\n".join(out))
