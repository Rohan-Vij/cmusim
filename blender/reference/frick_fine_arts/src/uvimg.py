# analysis helper: lidar max-z grid in the plan frame as a colour image: lo hi out.png
import numpy as np, json, sys, math, colorsys
from PIL import Image, ImageDraw
U = np.load('src/_uvz.npy')
ref = json.load(open('ref.json'))
TH = math.radians(59.4); C, S = math.cos(TH), math.sin(TH)
u0, u1, v0, v1 = -620, -515, 175, 258
c = 0.25; K = 3
lo, hi = float(sys.argv[1]), float(sys.argv[2])
nx, ny = int((u1 - u0) / c), int((v1 - v0) / c)
g = np.full((ny, nx), np.nan)
i = ((U[:, 0] - u0) / c).astype(int); j = ((U[:, 1] - v0) / c).astype(int)
m = (i >= 0) & (i < nx) & (j >= 0) & (j < ny) & (U[:, 2] >= lo - 3)
order = np.argsort(U[m, 2])
g[j[m][order], i[m][order]] = U[m, 2][order]
t = np.clip((g - lo) / (hi - lo), 0, 1)
img = np.zeros((ny, nx, 3), np.uint8)
ok = ~np.isnan(t)
H = 0.75 * (1 - t[ok])
h6 = H * 6; k = np.floor(h6).astype(int) % 6; f = h6 - np.floor(h6)
q = 1 - f; z = np.zeros_like(f); o = np.ones_like(f)
tab = [(o, f, z), (q, o, z), (z, o, f), (z, q, o), (f, z, o), (o, z, q)]
rgb = np.zeros((len(H), 3))
for kk, (r, gg, bb) in enumerate(tab):
    s_ = k == kk; rgb[s_] = np.c_[r[s_], gg[s_], bb[s_]]
img[ok] = (rgb * 255).astype(np.uint8)
im = Image.fromarray(img[::-1]).resize((nx * K, ny * K), Image.NEAREST)
d = ImageDraw.Draw(im)
def px(u, v): return ((u - u0) / c * K, (v1 - v) / c * K)
F = ref['footprint'][0]
FU = [(x * C + y * S, -x * S + y * C) for x, y in F]
d.line([px(*p) for p in FU + [FU[0]]], fill=(255, 255, 255), width=1)
for uu in range(u0, u1, 5):
    d.line([px(uu, v0), px(uu, v1)], fill=(80, 80, 80)); d.text(px(uu + 0.2, v0 + 1.5), str(uu), fill=(255, 255, 255))
for vv in range(v0, v1, 5):
    d.line([px(u0, vv), px(u1, vv)], fill=(80, 80, 80)); d.text(px(u0 + 0.3, vv), str(vv), fill=(255, 255, 255))
im.save(sys.argv[3])
print(im.size)
