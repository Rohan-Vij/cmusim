"""Lidar analysis helper (plain Python, run with `uv run` from pipeline/): renders the DSM as a coloured PNG
with a 10 m grid + OSM footprint so roof levels / wing edges can be read off.

    uv run python ../blender/reference/morewood_gardens/src/dsm_map.py <out.png> [zmin zmax] [x0 x1 y0 y1] [scale]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
d, g = r["dsm"], r["dem"]
nx, ny, x0, y0, c = d["nx"], d["ny"], d["x0"], d["y0"], d["cell"]
Z = np.array(d["z"]).reshape(ny, nx)
G = np.array(g["z"]).reshape(ny, nx)
out = sys.argv[1]
zmin, zmax = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0.0, 25.0)
if len(sys.argv) > 7:
    bx0, bx1, by0, by1 = map(float, sys.argv[4:8])
else:
    bx0, bx1, by0, by1 = x0, x0 + (nx - 1) * c, y0, y0 + (ny - 1) * c
S = int(sys.argv[8]) if len(sys.argv) > 8 else 6

i0, i1 = int((bx0 - x0) / c), int((bx1 - x0) / c) + 1
j0, j1 = int((by0 - y0) / c), int((by1 - y0) / c) + 1
sub = Z[j0:j1, i0:i1]
gsub = G[j0:j1, i0:i1]
t = np.clip((sub - zmin) / (zmax - zmin), 0, 1)
# banded colormap: hue cycles every 1 m for reading levels; brightness by height
import colorsys
rgb = np.zeros(sub.shape + (3,))
for jj in range(sub.shape[0]):
    for ii in range(sub.shape[1]):
        h = sub[jj, ii]
        if h - gsub[jj, ii] < 2.0:
            v = 0.25 + 0.3 * t[jj, ii]
            rgb[jj, ii] = (v, v, v)
        else:
            rgb[jj, ii] = colorsys.hsv_to_rgb((t[jj, ii] * 0.85) % 1.0, 0.8, 0.95)
img = Image.fromarray((rgb[::-1] * 255).astype(np.uint8)).resize((sub.shape[1] * S, sub.shape[0] * S), Image.NEAREST)
dr = ImageDraw.Draw(img)
H = sub.shape[0] * S


def px(x, y):
    return ((x - (x0 + i0 * c)) / c * S + S / 2, H - ((y - (y0 + j0 * c)) / c * S + S / 2))


for gx in range(int(bx0 // 10 * 10), int(bx1) + 1, 10):
    dr.line([px(gx, by0), px(gx, by1)], fill=(0, 0, 0), width=1)
    dr.text((px(gx, by0)[0] + 2, H - 12), str(gx), fill=(255, 255, 255))
for gy in range(int(by0 // 10 * 10), int(by1) + 1, 10):
    dr.line([px(bx0, gy), px(bx1, gy)], fill=(0, 0, 0), width=1)
    dr.text((2, px(bx0, gy)[1] - 12), str(gy), fill=(255, 255, 255))
for ring in r["footprint"]:
    dr.line([px(*p) for p in ring + [ring[0]]], fill=(255, 255, 255), width=2)
img.save(out)
print("saved", out, img.size, "colour: hue = (z-%.1f)/%.1f" % (zmin, zmax - zmin))
for n in r.get("neighbors", []):
    dr.line([px(*p) for p in n["outer"] + [n["outer"][0]]], fill=(0, 0, 0), width=2)
img.save(out)
