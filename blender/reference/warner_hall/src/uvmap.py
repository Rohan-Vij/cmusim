"""Raster the REF lidar points in the building grid frame (u along -15 deg) as a PNG: max z per 0.5 m cell.
    uv run python uvmap.py out.png zmin zmax u0 u1 v0 v1 [cell] [scale]"""
import json, math, sys, colorsys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
TH = -15.0
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
out = sys.argv[1]; zmin, zmax = float(sys.argv[2]), float(sys.argv[3])
u0, u1, v0, v1 = map(float, sys.argv[4:8])
cell = float(sys.argv[8]) if len(sys.argv) > 8 else 0.5
S = int(sys.argv[9]) if len(sys.argv) > 9 else 8
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
M = np.full((nv, nu), np.nan)
iu = ((U - u0) / cell).astype(int); iv = ((V - v0) / cell).astype(int)
ok = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
for a, b, z in zip(iu[ok], iv[ok], Z[ok]):
    if not (M[b, a] >= z): M[b, a] = z
rgb = np.zeros((nv, nu, 3))
for j in range(nv):
    for i in range(nu):
        z = M[j, i]
        if np.isnan(z): rgb[j, i] = (0.1, 0.1, 0.1)
        else:
            t = min(max((z - zmin) / (zmax - zmin), 0), 1)
            rgb[j, i] = colorsys.hsv_to_rgb((t * 0.85) % 1, 0.8, 0.95)
img = Image.fromarray((rgb[::-1] * 255).astype(np.uint8)).resize((nu * S, nv * S), Image.NEAREST)
d = ImageDraw.Draw(img); H = nv * S
px = lambda u, v: ((u - u0) / cell * S, H - (v - v0) / cell * S)
for g in range(int(math.ceil(u0 / 5) * 5), int(u1) + 1, 5):
    d.line([px(g, v0), px(g, v1)], fill=(0, 0, 0) if g % 10 else (255, 255, 255), width=1); d.text((px(g, v0)[0] + 2, H - 12), str(g), fill=(255, 255, 255))
for g in range(int(math.ceil(v0 / 5) * 5), int(v1) + 1, 5):
    d.line([px(u0, g), px(u1, g)], fill=(0, 0, 0) if g % 10 else (255, 255, 255), width=1); d.text((2, px(u0, g)[1] - 12), str(g), fill=(255, 255, 255))
for ring in r["footprint"]:
    d.line([px(x * c + y * s, -x * s + y * c) for x, y in ring + [ring[0]]], fill=(255, 255, 255), width=2)
img.save(out); print("saved", out, img.size)
