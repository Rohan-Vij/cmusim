"""Lidar analysis for Posvar Hall massing (scratch)."""
import json, math, sys
import numpy as np
from PIL import Image
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
d = json.load(open(R + "ref.json"))
fp = np.array(d["footprint"][0])
# edge angles weighted by length
angs = []
for i in range(len(fp)):
    a, b = fp[i], fp[(i + 1) % len(fp)]
    dx, dy = b - a
    L = math.hypot(dx, dy)
    t = math.degrees(math.atan2(dy, dx)) % 90
    angs.append((t, L))
angs = np.array(angs)
print("edge angles mod 90 (len>8):", sorted([(round(t, 2), round(L, 1)) for t, L in angs if L > 8]))
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 18.6
th = math.radians(TH); C, S = math.cos(th), math.sin(th)
def UV(x, y): return (x * C + y * S, -x * S + y * C)
print("footprint uv:")
for x, y in fp: u, v = UV(x, y); print(f"  ({u:8.2f},{v:8.2f})")
P = np.array(d["points"]).reshape(-1, 3)
np.save(R + "src/_pts.npy", P)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
print("pts", len(P), "z range", P[:, 2].min(), P[:, 2].max())
# grid 0.5 m max z in uv
g = 0.5
u0, v0 = u.min(), v.min()
nu, nv = int((u.max() - u0) / g) + 1, int((v.max() - v0) / g) + 1
Z = np.full((nv, nu), np.nan)
iu = ((u - u0) / g).astype(int); iv = ((v - v0) / g).astype(int)
order = np.argsort(P[:, 2])
Z[iv[order], iu[order]] = P[order, 2]
np.save(R + "src/_grid05.npy", Z)
json.dump({"u0": float(u0), "v0": float(v0), "g": g, "TH": TH}, open(R + "src/_grid05.json", "w"))
zz = np.nan_to_num(Z, nan=0)
img = np.clip((zz - 0) / 35 * 255, 0, 255).astype(np.uint8)
# colorize by band to see levels
rgb = np.zeros(zz.shape + (3,), np.uint8)
bands = [(0, 3, (0, 0, 0)), (3, 8, (60, 60, 160)), (8, 12, (0, 120, 200)), (12, 16, (0, 200, 120)), (16, 20, (150, 220, 0)),
         (20, 24, (250, 220, 0)), (24, 27, (250, 140, 0)), (27, 30, (250, 40, 40)), (30, 34, (250, 0, 200)), (34, 99, (255, 255, 255))]
for lo, hi, c in bands:
    m = (zz >= lo) & (zz < hi)
    rgb[m] = c
# footprint overlay
from PIL import ImageDraw
im = Image.fromarray(rgb[::-1]).resize((nu * 3, nv * 3), Image.NEAREST)
dr = ImageDraw.Draw(im)
pts = []
for x, y in fp:
    a, b = UV(x, y)
    pts.append(((a - u0) / g * 3, (nv - 1 - (b - v0) / g) * 3))
dr.line(pts + [pts[0]], fill=(255, 255, 255), width=1)
# ticks every 10 m
for k in range(int(u0 // 10) * 10, int(u.max()) + 10, 10):
    px = (k - u0) / g * 3
    dr.line([(px, 0), (px, 8)], fill=(255, 255, 255)); dr.text((px + 1, 8), str(k), fill=(255, 255, 255))
for k in range(int(v0 // 10) * 10, int(v.max()) + 10, 10):
    py = (nv - 1 - (k - v0) / g) * 3
    dr.line([(0, py), (8, py)], fill=(255, 255, 255)); dr.text((10, py - 5), str(k), fill=(255, 255, 255))
im.save(R + "renders/_lidar_bands.png")
print("img", im.size, "u0 v0", u0, v0)
