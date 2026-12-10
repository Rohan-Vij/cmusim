# Lidar-only cells (DSM - DEM > 2.5 m, > 1 cell from the model footprint) near the outline, in grid G, with the
# lidar returns in each cell, to sort trees from structure. Model footprint approximated by the massing rectangles.
import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_300/ref.json"))
OX, OY, TH, H0 = -312.0, 57.0, 5.55, 6.40
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def toG(x, y): dx, dy = x - OX, y - OY; return dx * c + dy * s, -dx * s + dy * c
RECTS = [(-24.05, 15.6, 0.40, 25.65), (-24.05, -17.45, -5.25, 0.4), (-17.45, 22.65, -23.95, 0.5),
         (10.4, 17.15, 7.2, 11.05), (-23.65, -17.45, -8.95, -5.25), (15.55, 17.4, 0.9, 6.7), (15.55, 17.55, 15.7, 19.9)]
def inmodel(u, v): return any(a <= u <= b and c_ <= v <= d for a, b, c_, d in RECTS)
dsm, dem = r["dsm"], r["dem"]; nx, ny = dsm["nx"], dsm["ny"]
fp = r["footprint"][0]
def near_fp(x, y, d):
    for k in range(len(fp)):
        ax, ay = fp[k]; bx, by = fp[(k + 1) % len(fp)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < d: return True
    return False
def pip(x, y):
    inside = False
    for k in range(len(fp)):
        ax, ay = fp[k]; bx, by = fp[k - 1]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: inside = not inside
    return inside
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not pip(x, y) and not near_fp(x, y, 6.0): continue
        if inmodel(*toG(x, y)): cm.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5: cl.add((i, j))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = sorted(cl - dil(cm)); mo = sorted(cm - dil(cl))
print("lidar-only", len(lo), "model-only", len(mo), "tol IoU", round(1 - (len(lo) + len(mo)) / len(cm | cl), 4))
P = np.array(r["points"]).reshape(-1, 3)
groups = {}
for i, j in lo:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    u, v = toG(x, y)
    side = "E" if u > 22.6 or (u > 15.6 and v > 0.5) else "S" if v < -23.9 else "N" if v > 25.6 else "W"
    groups.setdefault(side, []).append((u, v, dsm["z"][j * nx + i] - dem["z"][j * nx + i]))
for k, L in groups.items():
    A = np.array(L)
    print(k, len(L), "u %.1f..%.1f v %.1f..%.1f dH p50 %.1f max %.1f" % (A[:, 0].min(), A[:, 0].max(), A[:, 1].min(), A[:, 1].max(), np.median(A[:, 2]), A[:, 2].max()))
print("cells (u, v, dH, n returns, h p10/p50/p90 of returns in the cell):")
for i, j in lo:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    hz = P[m, 2] - H0
    u, v = toG(x, y)
    if len(hz):
        print(f"  {u:6.1f} {v:6.1f}  dH {dsm['z'][j*nx+i]-dem['z'][j*nx+i]:5.1f}  n {len(hz):3d}  {np.percentile(hz,10):5.1f} {np.median(hz):5.1f} {np.percentile(hz,90):5.1f}")
    else:
        print(f"  {u:6.1f} {v:6.1f}  dH {dsm['z'][j*nx+i]-dem['z'][j*nx+i]:5.1f}  n   0")
