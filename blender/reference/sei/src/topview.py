# Top-down height image of the REF lidar (max z per 0.25 m cell) with the OSM footprint, a 5 m grid.
# usage (from pipeline/): uv run python ../blender/reference/sei/src/topview.py out.png [x0 x1 y0 y1 ppm zlo zhi]
import json, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
R = json.load(open(ROOT + "/blender/reference/sei/ref.json"))
P = np.array(R["points"], float).reshape(-1, 3)
np.save(ROOT + "/blender/reference/sei/src/_pts.npy", P)
a = sys.argv[2:]
x0, x1, y0, y1 = [float(v) for v in a[:4]] if len(a) >= 4 else (-430, -345, 85, 200)
ppm = float(a[4]) if len(a) > 4 else 8
zlo = float(a[5]) if len(a) > 5 else 8
zhi = float(a[6]) if len(a) > 6 else 40
W, H = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
img = np.zeros((H, W, 3), np.uint8)
zb = np.full((H, W), -1e9)
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
ii0 = ((Q[:, 0] - x0) * ppm).astype(int); jj0 = ((y1 - Q[:, 1]) * ppm).astype(int)
Q = Q[(ii0 >= 0) & (ii0 < W) & (jj0 >= 0) & (jj0 < H)]
ii = ((Q[:, 0] - x0) * ppm).astype(int); jj = ((y1 - Q[:, 1]) * ppm).astype(int)
order = np.argsort(Q[:, 2])
for k in order:
    zb[jj[k], ii[k]] = Q[k, 2]
t = np.clip((zb - zlo) / (zhi - zlo), 0, 1)
# colour ramp blue->green->yellow->red
cm = np.array([[30, 30, 160], [40, 160, 200], [60, 200, 80], [230, 220, 50], [230, 60, 40], [255, 255, 255]], float)
idx = t * (len(cm) - 1); i0 = np.floor(idx).astype(int).clip(0, len(cm) - 2); f = (idx - i0)[..., None]
col = cm[i0] * (1 - f) + cm[i0 + 1] * f
col[zb < -1e8] = 0
im = Image.fromarray(col.astype(np.uint8)); d = ImageDraw.Draw(im)
for gx in range(int(np.ceil(x0 / 5)) * 5, int(x1) + 1, 5):
    X = (gx - x0) * ppm; d.line([(X, 0), (X, H)], fill=(90, 90, 90) if gx % 25 else (200, 200, 200))
    if gx % 25 == 0: d.text((X + 2, 2), str(gx), fill=(255, 255, 255))
for gy in range(int(np.ceil(y0 / 5)) * 5, int(y1) + 1, 5):
    Y = (y1 - gy) * ppm; d.line([(0, Y), (W, Y)], fill=(90, 90, 90) if gy % 25 else (200, 200, 200))
    if gy % 25 == 0: d.text((2, Y + 2), str(gy), fill=(255, 255, 255))
for ring in R["footprint"]:
    pts = [((x - x0) * ppm, (y1 - y) * ppm) for x, y in ring]
    d.line(pts + [pts[0]], fill=(255, 0, 255), width=1)
im.save(sys.argv[1])
print(sys.argv[1], W, H, len(Q))
