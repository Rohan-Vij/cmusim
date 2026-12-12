# Render a lidar max-z top view (grid frame) to renders/lidar_top.png. python src/topview.py TH
import sys, math, json
import numpy as np
from PIL import Image, ImageDraw
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 44.4
P = np.load("blender/reference/schenley_place/src/_pts.npy")
R = json.load(open("blender/reference/schenley_place/ref.json"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
res = 0.25
u0, v0 = u.min(), v.min()
W, H = int((u.max() - u0) / res) + 1, int((v.max() - v0) / res) + 1
img = np.zeros((H, W))
iu = ((u - u0) / res).astype(int); iv = ((v - v0) / res).astype(int)
np.maximum.at(img, (H - 1 - iv, iu), z)
zmin, zmax = 15, 50
g = np.clip((img - zmin) / (zmax - zmin), 0, 1)
# colormap: hue by height
rgb = np.zeros((H, W, 3), np.uint8)
import colorsys
for k in range(H):
    for j in range(W):
        if img[k, j] > 0:
            r_, g_, b_ = colorsys.hsv_to_rgb(0.75 * (1 - g[k, j]), 1, 1)
            rgb[k, j] = (r_ * 255, g_ * 255, b_ * 255)
im = Image.fromarray(rgb).resize((W * 3, H * 3), Image.NEAREST)
d = ImageDraw.Draw(im)
fp = R["footprint"][0]
pts = []
for x, y in fp + [fp[0]]:
    uu, vv = x * c + y * s, -x * s + y * c
    pts.append(((uu - u0) / res * 3, (H - 1 - (vv - v0) / res) * 3))
d.line(pts, fill=(255, 255, 255), width=2)
# grid ticks every 5 m
for t in np.arange(math.ceil(u0 / 5) * 5, u.max(), 5):
    X = (t - u0) / res * 3
    d.line([(X, 0), (X, 8)], fill=(255, 255, 255)); d.text((X + 1, 10), "%d" % t, fill=(255, 255, 255))
for t in np.arange(math.ceil(v0 / 5) * 5, v.max(), 5):
    Y = (H - 1 - (t - v0) / res) * 3
    d.line([(0, Y), (8, Y)], fill=(255, 255, 255)); d.text((10, Y - 5), "%d" % t, fill=(255, 255, 255))
import os
os.makedirs("blender/reference/schenley_place/renders", exist_ok=True)
im.save("blender/reference/schenley_place/renders/lidar_top.png")
print(im.size, "u0", u0, "v0", v0)
