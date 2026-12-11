"""Zoomed heightmap (plan frame) of a window: zoom_png.py u0 u1 v0 v1 zlo zhi out.png"""
import sys, numpy as np, json, math
from PIL import Image, ImageDraw
HERE = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square"
P = np.load(HERE + "/src/_pts.npy")
u0, u1, v0, v1, zlo, zhi = map(float, sys.argv[1:7]); out = sys.argv[7]
cell = 0.25; SC = 4
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
img = Image.new("RGB", (nu * SC, nv * SC)); dr = ImageDraw.Draw(img)
U, V, Z = P.T
m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
for a, b, c in sorted(zip(U[m], V[m], Z[m]), key=lambda t: t[2]):
    t = np.clip((c - zlo) / (zhi - zlo), 0, 1)
    col = (int(255 * t), int(255 * (1 - abs(t - .5) * 2)), int(255 * (1 - t)))
    x = (a - u0) / cell * SC; y = (v1 - b) / cell * SC
    dr.rectangle([x - 2, y - 2, x + 2, y + 2], fill=col)
d = json.load(open(HERE + "/ref.json"))
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
fp = np.array(d["footprint"][0]); fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
pts = [((a - u0) / cell * SC, (v1 - b) / cell * SC) for a, b in zip(fu, fv)]
dr.line(pts + [pts[0]], fill=(255, 255, 255), width=1)
for k in range(int(u0) + 1, int(u1)):
    if k % 5 == 0:
        x = (k - u0) / cell * SC; dr.line([(x, 0), (x, 10)], fill=(255, 255, 0)); dr.text((x + 2, 2), str(k), fill=(255, 255, 0))
for k in range(int(v0) + 1, int(v1)):
    if k % 5 == 0:
        y = (v1 - k) / cell * SC; dr.line([(0, y), (10, y)], fill=(255, 255, 0)); dr.text((2, y + 2), str(k), fill=(255, 255, 0))
img.save(HERE + "/renders/" + out); print(img.size)
