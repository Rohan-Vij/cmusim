"""Reproduce verify's lidar-only cells (lidar structure mask minus dilated model cover) from the massing plan
(_plan.json) and classify each with the raw points: 'tree' if the returns in the cell spread over > 1.5 m
vertically (canopy), 'flat' if they sit within 0.5 m (roof / deck), else 'mixed'. Prints counts and the
non-tree cells in (u, v)."""
import json, math
import numpy as np
HERE = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square"
ref = json.load(open(HERE + "/ref.json"))
plan = json.load(open(HERE + "/src/_plan.json"))
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
P = np.load(HERE + "/src/_pts.npy")
PX = P[:, 0] * C - P[:, 1] * S; PY = P[:, 0] * S + P[:, 1] * C; PZ = P[:, 2]
def pin(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def segd(x, y, ring):
    best = 1e9; n = len(ring)
    for i in range(n):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        best = min(best, math.hypot(ax + dx * t - x, ay + dy * t - y))
    return best
fp = ref["footprint"][0]
model_rings = [[(u * C - v * S, u * S + v * C) for u, v in poly] for k, poly in plan.items() if k in ("M_Body", "M_Podium")]
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
covm, covl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not pin(x, y, fp) and segd(x, y, fp) >= 6.0:
            continue
        if any(pin(x, y, r) for r in model_rings): covm.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5: covl.add((i, j))
dil = lambda s: {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(covl - dil(covm)); only_m = sorted(covm - dil(covl))
print("model", len(covm), "lidar", len(covl), "only_lidar", len(only_l), "only_model", len(only_m),
      "tolerant IoU ~", round(1 - (len(only_l) + len(only_m)) / len(covm | covl), 4))
cls = {"tree": [], "flat": [], "mixed": [], "nopts": []}
for i, j in only_l:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    m = (np.abs(PX - x) < 0.5) & (np.abs(PY - y) < 0.5)
    z = PZ[m]
    if len(z) < 3: k = "nopts"
    else:
        sp = np.percentile(z, 90) - np.percentile(z, 10)
        k = "tree" if sp > 1.5 else "flat" if sp < 0.5 else "mixed"
    cls[k].append((x, y, i, j, len(z), round(float(np.median(z)), 2) if len(z) else None))
for k, v in cls.items():
    print(k, len(v))
for k in ("flat", "mixed", "nopts"):
    for x, y, i, j, n, zm in cls[k]:
        u = x * C + y * S; vv = -x * S + y * C
        print(f"  {k:5s} uv=({u:7.1f},{vv:6.1f}) n={n} zmed={zm} dsm={dsm['z'][j*nx+i]:.2f} dem={dem['z'][j*nx+i]:.2f} infp={pin(x,y,fp)}")
json.dump({k: [(x, y) for x, y, *_ in v] for k, v in cls.items()}, open(HERE + "/renders/lidar_only.json", "w"))
