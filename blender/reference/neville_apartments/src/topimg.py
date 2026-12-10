# Top-down lidar max-z image in frame G (u right, v up) with the OSM outline (red) and a 1 m grid (labels every 5 m).
# usage: python topimg.py out.png [u0 u1 v0 v1 zlo zhi ppm]
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
TH = 5.71
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
g = lambda x, y: (x * c_ + y * s_, -x * s_ + y * c_)
U, V = g(P[:, 0], P[:, 1]); Z = P[:, 2]
a = sys.argv[2:]
u0, u1, v0, v1, zlo, zhi, ppm = (list(map(float, a)) + [0] * 7)[:7] if a else (-136, -90, 268, 306, 6.5, 15.5, 16)
W, H = int((u1 - u0) * ppm), int((v1 - v0) * ppm)
img = np.zeros((H, W), float) - 1
o = np.argsort(Z)
for uu, vv, zz in zip(U[o], V[o], Z[o]):
    i, j = int((uu - u0) * ppm), int((v1 - vv) * ppm)
    r = max(int(ppm * 0.18), 1)
    if 0 <= i < W and 0 <= j < H:
        img[max(j - r, 0):j + r + 1, max(i - r, 0):i + r + 1] = np.maximum(img[max(j - r, 0):j + r + 1, max(i - r, 0):i + r + 1], zz)
t = np.clip((img - zlo) / (zhi - zlo), 0, 1)
# colour ramp: blue -> green -> yellow -> red -> white
stops = np.array([[30, 40, 160], [40, 170, 80], [230, 220, 40], [220, 60, 30], [255, 255, 255]], float)
idx = t * (len(stops) - 1); k = np.clip(idx.astype(int), 0, len(stops) - 2); f = (idx - k)[..., None]
rgb = stops[k] * (1 - f) + stops[k + 1] * f
rgb[img < 0] = 0
im = Image.fromarray(rgb.astype(np.uint8)); dr = ImageDraw.Draw(im)
for uu in range(int(u0), int(u1) + 1):
    x = (uu - u0) * ppm; dr.line([(x, 0), (x, H)], fill=(70, 70, 70) if uu % 5 else (160, 160, 160), width=1)
    if uu % 5 == 0: dr.text((x + 2, 2), str(uu), fill=(255, 255, 255))
for vv in range(int(v0), int(v1) + 1):
    y = (v1 - vv) * ppm; dr.line([(0, y), (W, y)], fill=(70, 70, 70) if vv % 5 else (160, 160, 160), width=1)
    if vv % 5 == 0: dr.text((2, y + 2), str(vv), fill=(255, 255, 255))
ring = [g(x, y) for x, y in d["footprint"][0]]
dr.line([((uu - u0) * ppm, (v1 - vv) * ppm) for uu, vv in ring + ring[:1]], fill=(255, 0, 255), width=2)
for n in d["neighbors"]:
    r2 = [g(x, y) for x, y in n["outer"]]
    dr.line([((uu - u0) * ppm, (v1 - vv) * ppm) for uu, vv in r2 + r2[:1]], fill=(0, 255, 255), width=1)
im.save(sys.argv[1]); print(sys.argv[1], W, H, f"z {zlo}..{zhi}")
