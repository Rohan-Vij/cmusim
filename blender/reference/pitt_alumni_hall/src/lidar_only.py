"""Lidar-only cells near the outline (verify's mask minus the model's G rectangles), classified by point spread."""
import json, math
import numpy as np
r = json.load(open("../ref.json"))
P = np.load("_pts.npy")
TH = 43.5; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dsm, dem = r["dsm"], r["dem"]; nx, ny, C = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
fp = r["footprint"][0]
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
RECTS = [(-503.04, -441.13, 518.10, 555.70), (-495.8, -448.6, 554.55, 560.4)]
def in_model(u, v, pad=1.0):
    return any(a - pad <= u <= b + pad and cc - pad <= v <= d + pad for a, b, cc, d in RECTS)
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c
out = []
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * C, dsm["y0"] + j * C
        if not (pip(x, y, fp) or min(seg_d(x, y, fp[k], fp[(k + 1) % 4]) for k in range(4)) < 6): continue
        if DS[j, i] - DE[j, i] <= 2.5: continue
        u, v = x * c + y * s, -x * s + y * c
        if in_model(u, v, 1.42): continue
        m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        zs = P[m, 2]
        out.append((round(u, 1), round(v, 1), round(DS[j, i] - DE[j, i], 1), len(zs), round(float(zs.std()) if len(zs) else 0, 2)))
print(len(out), "lidar-only cells; side, n, h p50, spread p50")
sides = {}
for u, v, h, n, sd in out:
    side = "SE(front)" if v < 518 else "NW(rear)" if v > 556 else "SW(Lytton)" if u < -503 else "NE(Tennyson)" if u > -441 else "rear-gap"
    sides.setdefault(side, []).append((u, v, h, n, sd))
for k, L in sides.items():
    A = np.array(L)
    print(k, len(L), "h p50", np.median(A[:, 2]), "spread p50", np.median(A[:, 4]), "flat(<0.3) cells", int((A[:, 4] < 0.3).sum()))
    flat = A[A[:, 4] < 0.3]
    if len(flat): print("   flat sample", flat[:: max(1, len(flat) // 10)][:10].tolist())
