"""Raw-point lidar map in the Margaret Morrison grid frame G (TH, see massing.py). Run from pipeline/:

    uv run python ../blender/reference/margaret_morrison/src/lidar_map.py <out.png> [zmin zmax] [u0 u1 v0 v1] [px/m] [TH]

Each cell = p95 z of the class-1 returns in it; hue cycles every 1 m, brightness by height; ground-level cells
(< 2 m above the DEM) grey. 5 m grid (labelled every 10 m) and the OSM outline in white.
"""
import colorsys
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

D = Path(__file__).resolve().parent
r = json.load(open(D.parent / "ref.json"))
if not (D / "_pts.npy").exists():
    np.save(D / "_pts.npy", np.array(r["points"], dtype=np.float32).reshape(-1, 3))
P = np.load(D / "_pts.npy").astype(float)
a = sys.argv[1:]
out = a[0]
zmin, zmax = (float(a[1]), float(a[2])) if len(a) > 2 else (15.0, 40.0)
TH = float(a[8]) if len(a) > 8 else -15.5
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
if len(a) > 6:
    u0, u1, v0, v1 = map(float, a[3:7])
else:
    u0, u1, v0, v1 = U.min(), U.max(), V.min(), V.max()
S = float(a[7]) if len(a) > 7 else 2.0   # cells per metre
dem = r["dem"]
DG = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def ground(x, y):
    i = np.clip(np.round((x - dem["x0"]) / dem["cell"]).astype(int), 0, dem["nx"] - 1)
    j = np.clip(np.round((y - dem["y0"]) / dem["cell"]).astype(int), 0, dem["ny"] - 1)
    return DG[j, i]


nu, nv = int((u1 - u0) * S) + 1, int((v1 - v0) * S) + 1
iu = ((U - u0) * S).astype(int)
iv = ((V - v0) * S).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
cells = {}
for a_, b_, z_ in zip(iu[m], iv[m], Z[m]):
    cells.setdefault((a_, b_), []).append(z_)
PX = 4
HP = float(__import__("os").environ.get("HP", "6"))
img = Image.new("RGB", (nu * PX, nv * PX), (0, 0, 0))
dr = ImageDraw.Draw(img)
for (i, j), zs in cells.items():
    z = float(np.percentile(zs, 95))
    uc, vc = u0 + (i + 0.5) / S, v0 + (j + 0.5) / S
    x, y = uc * c - vc * s, uc * s + vc * c
    g = float(ground(np.array([x]), np.array([y]))[0])
    if z - g < 2.0:
        col = (70, 70, 70)
    else:
        t = min(max((z - zmin) / (zmax - zmin), 0), 1)
        rr, gg, bb = colorsys.hsv_to_rgb((z % HP) / HP, 0.75, 0.45 + 0.55 * t)
        col = (int(rr * 255), int(gg * 255), int(bb * 255))
    X, Y = i * PX, (nv - 1 - j) * PX
    dr.rectangle([X, Y, X + PX - 1, Y + PX - 1], fill=col)


def to_px(u, v):
    return ((u - u0) * S * PX, (nv - (v - v0) * S) * PX)


for k in range(int(math.floor(u0 / 5)) * 5, int(u1) + 5, 5):
    X = to_px(k, 0)[0]
    dr.line([(X, 0), (X, nv * PX)], fill=(255, 255, 255) if k % 10 == 0 else (120, 120, 120), width=1)
    if k % 10 == 0:
        dr.text((X + 2, 2), str(k), fill=(255, 255, 255))
for k in range(int(math.floor(v0 / 5)) * 5, int(v1) + 5, 5):
    Y = to_px(0, k)[1]
    dr.line([(0, Y), (nu * PX, Y)], fill=(255, 255, 255) if k % 10 == 0 else (120, 120, 120), width=1)
    if k % 10 == 0:
        dr.text((2, Y + 2), str(k), fill=(255, 255, 255))
fp = r["footprint"][0]
pts = []
for (x, y) in fp + [fp[0]]:
    pts.append(to_px(x * c + y * s, -x * s + y * c))
dr.line(pts, fill=(255, 255, 255), width=2)
img.save(out)
print(out, img.size, "u %.1f..%.1f v %.1f..%.1f" % (u0, u1, v0, v1))
