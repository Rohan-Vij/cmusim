# Roof height PNG in grid frame with a 1 m grid: python roof_png.py u0 u1 v0 v1 zlo zhi out.png
import math, sys, colorsys
import numpy as np
from PIL import Image, ImageDraw
P = np.load("blender/reference/schenley_place/src/_pts.npy")
u0, u1, v0, v1, zlo, zhi = map(float, sys.argv[1:7]); out = sys.argv[7]
cell, S = 0.25, 8
TH = 43.8
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
M = np.full((nv, nu), -1e9)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
np.maximum.at(M, (((v[m] - v0) / cell).astype(int), ((u[m] - u0) / cell).astype(int)), z[m])
rgb = np.zeros((nv, nu, 3), np.uint8)
for a in range(nv):
    for b in range(nu):
        if M[a, b] > -1e8:
            g = min(1, max(0, (M[a, b] - zlo) / (zhi - zlo)))
            r_, g_, b_ = colorsys.hsv_to_rgb(0.75 * (1 - g), 1, 1)
            rgb[nv - 1 - a, b] = (r_ * 255, g_ * 255, b_ * 255)
im = Image.fromarray(rgb).resize((nu * S, nv * S), Image.NEAREST)
d = ImageDraw.Draw(im)
px = S / cell
for t in np.arange(math.ceil(u0), u1, 1):
    X = (t - u0) * px
    d.line([(X, 0), (X, nv * S)], fill=(90, 90, 90) if t % 5 else (255, 255, 255))
    if t % 5 == 0: d.text((X + 2, 2), "%d" % t, fill=(255, 255, 255))
for t in np.arange(math.ceil(v0), v1, 1):
    Y = nv * S - (t - v0) * px
    d.line([(0, Y), (nu * S, Y)], fill=(90, 90, 90) if t % 5 else (255, 255, 255))
    if t % 5 == 0: d.text((2, Y - 12), "%d" % t, fill=(255, 255, 255))
im.save(out); print(im.size)
