# Classify the verify's lidar-only cells (DSM - DEM > 2.5 within 6 m of the OSM outline, > 1 cell from model cover).
# Model cover approximated by the massing polygons in grid G (body with notch + two canopies).
import json, math, os
import numpy as np
TH = 29.1
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
toG = lambda x, y: (x * c_ + y * s_, -x * s_ + y * c_)
PU, PV = toG(P[:, 0], P[:, 1]); PZ = P[:, 2]
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def seg_d(px, py, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay; t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        best = min(best, math.hypot(ax + t * dx - px, ay + t * dy - py))
    return best
fp = d["footprint"][0]
BODY = [(426.55, -577.0), (438.0, -577.0), (438.0, -574.45), (440.8, -574.45), (440.8, -577.0), (450.75, -577.0), (450.75, -563.15), (426.55, -563.15)]
CAN = [[(430.0, -577.0), (436.5, -577.0), (436.5, -578.75), (430.0, -578.75)], [(424.5, -569.7), (426.55, -569.7), (426.55, -566.0), (424.5, -566.0)]]
dsm, dem = d["dsm"], d["dem"]; nx, ny, cell = dsm["nx"], dsm["ny"], dsm["cell"]
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, fp) and seg_d(x, y, fp) >= 6: continue
        u, v = toG(x, y)
        if pip(u, v, BODY) or any(pip(u, v, r) for r in CAN): cm.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5: cl.add((i, j))
dil = {(i + a, j + b) for (i, j) in cm for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = sorted(cl - dil)
print("model cells", len(cm), "lidar cells", len(cl), "lidar-only", len(lo), "approx tolerant IoU", round(1 - len(lo) / len(cm | cl), 4))
nb = d["neighbors"]
cls = {}
for i, j in lo:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    u, v = toG(x, y)
    m = (np.abs(PU - u) < 0.5) & (np.abs(PV - v) < 0.5)
    z = PZ[m]; g = dem["z"][j * nx + i]; top = dsm["z"][j * nx + i]
    hit = next((n["name"] or n["id"] for n in nb if pip(x, y, n["outer"])), None)
    if hit: k = "neighbour:" + hit
    elif len(z) >= 3 and np.percentile(z, 90) - np.percentile(z, 10) > 1.5: k = "tree (multi-return, spread>1.5)"
    elif len(z) == 0: k = "dsm-only (no class-1 points)"
    else: k = "solid/low (spread<=1.5)"
    cls.setdefault(k, []).append((round(u, 1), round(v, 1), round(top - g, 1), len(z)))
for k, a in sorted(cls.items(), key=lambda t: -len(t[1])):
    print(f"{len(a):4d} {k}")
    if not k.startswith("tree"): print("      ", a[:20])

# detail of the low-spread cells: distance to the massing outline, point heights above ground
print("\nlow-spread cells: u v  dist_to_body  dsm-dem  n  z-ground p10/p50/p90  region")
for (u, v, h, n) in cls.get("solid/low (spread<=1.5)", []):
    dist = seg_d(u, v, BODY)
    m = (np.abs(PU - u) < 0.5) & (np.abs(PV - v) < 0.5)
    x = u * c_ - v * s_; y = u * s_ + v * c_
    i, j = int(round((x - dem["x0"]) / cell)), int(round((y - dem["y0"]) / cell)); g = dem["z"][j * nx + i]
    z = PZ[m] - g
    if len(z) == 0:                               # no class-1 points within +-0.5 m (DSM-only signal)
        print(f"  {u:6.1f} {v:7.1f} {dist:4.1f} {h:5.1f} {n:3d}  (no points)")
        continue
    reg = "N street side (Margaret Morrison)" if v > -563.15 else "S rear yard" if v < -577 else "W side" if u < 426.55 else "E (Forbes)"
    print(f"  {u:6.1f} {v:7.1f} {dist:4.1f} {h:5.1f} {n:3d}  {np.percentile(z,10):4.1f}/{np.percentile(z,50):4.1f}/{np.percentile(z,90):4.1f}  {reg}")
