import json, sys
import numpy as np
from PIL import Image, ImageDraw
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
Z = np.load(R + "src/_grid05.npy"); m = json.load(open(R + "src/_grid05.json"))
u0, v0, g = m["u0"], m["v0"], m["g"]
ua, ub, va, vb, sc = [float(a) for a in sys.argv[1:6]]; out = sys.argv[6]
i0, i1 = int((ua - u0) / g), int((ub - u0) / g); j0, j1 = int((va - v0) / g), int((vb - v0) / g)
zz = Z[j0:j1, i0:i1]
bands = [(-9, 4, (0, 0, 0)), (4, 6, (40, 40, 90)), (6, 8, (60, 60, 200)), (8, 14, (0, 140, 200)), (14, 20, (0, 200, 120)), (20, 24.3, (150, 220, 0)),
         (24.3, 25.2, (250, 150, 0)), (25.2, 27, (250, 230, 120)), (27, 29.6, (200, 60, 60)), (29.6, 30.7, (250, 0, 200)), (30.7, 32, (160, 0, 255)), (32, 99, (255, 255, 255))]
rgb = np.full(zz.shape + (3,), 20, np.uint8)
for lo, hi, c in bands:
    rgb[(zz >= lo) & (zz < hi)] = c
nv, nu = zz.shape; s = int(sc)
im = Image.fromarray(rgb[::-1]).resize((nu * s, nv * s), Image.NEAREST)
dr = ImageDraw.Draw(im)
for k in range(int(ua // 2) * 2, int(ub) + 2, 2):
    px = (k - ua) / g * s
    L = 10 if k % 10 == 0 else 4
    dr.line([(px, 0), (px, L)], fill=(255, 255, 255))
    if k % 10 == 0: dr.text((px + 1, 10), str(k), fill=(255, 255, 255))
for k in range(int(va // 2) * 2, int(vb) + 2, 2):
    py = (nv - (k - va) / g) * s
    L = 10 if k % 10 == 0 else 4
    dr.line([(0, py), (L, py)], fill=(255, 255, 255))
    if k % 10 == 0: dr.text((12, py - 5), str(k), fill=(255, 255, 255))
im.save(R + "renders/" + out)
print(im.size)
