"""Write a colour heightmap of the lidar (plan frame u,v) with the OSM outline, for massing work."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square"
uvz = np.load(HERE + "/src/_pts.npy")
d = json.load(open(HERE + "/ref.json"))
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
fp = np.array(d["footprint"][0])
fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
cell = 0.5; SC = 4
u0, u1, v0, v1 = -282, -145, 250, 342
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
G = np.full((nv, nu), np.nan)
iu = ((uvz[:, 0] - u0) / cell).astype(int); iv = ((uvz[:, 1] - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
order = np.argsort(uvz[m, 2])
for a, b, c in zip(iv[m][order], iu[m][order], uvz[m, 2][order]):
    G[a, b] = c
def col(h):
    if np.isnan(h): return (0, 0, 0)
    t = np.clip((h - 7) / 38, 0, 1)
    # banded palette for readable levels
    band = int(h) % 2
    r = int(255 * t); g = int(255 * (1 - abs(t - 0.5) * 2)); b = int(255 * (1 - t))
    if band: r, g, b = int(r * .85), int(g * .85), int(b * .85)
    return (r, g, b)
img = Image.new("RGB", (nu * SC, nv * SC))
px = img.load()
for j in range(nv):
    for i in range(nu):
        c = col(G[j, i])
        for a in range(SC):
            for b in range(SC):
                px[i * SC + a, (nv - 1 - j) * SC + b] = c
dr = ImageDraw.Draw(img)
pts = [((a - u0) / cell * SC, (nv - (b - v0) / cell) * SC) for a, b in zip(fu, fv)]
dr.line(pts + [pts[0]], fill=(255, 255, 255), width=2)
for k in range(int(u0) // 10 * 10, int(u1), 10):
    x = (k - u0) / cell * SC; dr.line([(x, 0), (x, 12)], fill=(255, 255, 0)); dr.text((x + 2, 2), str(k), fill=(255, 255, 0))
for k in range(int(v0) // 10 * 10 + 10, int(v1), 10):
    y = (nv - (k - v0) / cell) * SC; dr.line([(0, y), (12, y)], fill=(255, 255, 0)); dr.text((2, y + 2), str(k), fill=(255, 255, 0))
img.save(HERE + "/renders/heightmap.png")
print(img.size)
# overlay the massing plan (src/_plan.json, (u, v)) in cyan
import os
pp = HERE + "/src/_plan.json"
if os.path.exists(pp):
    plan = json.load(open(pp))
    for name, poly in plan.items():
        q = [((a - u0) / cell * SC, (nv - (b - v0) / cell) * SC) for a, b in poly]
        dr.line(q + [q[0]], fill=(0, 255, 255), width=1)
    img.save(HERE + "/renders/heightmap_plan.png")
    print("plan overlay written")
