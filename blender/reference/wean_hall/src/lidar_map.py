"""Wean Hall lidar survey helper (not run in Blender). Writes a scaled DSM image with the OSM outline
to the path given (default: scratch png next to this file) and prints a coarse height table.

    python blender/reference/wean_hall/src/lidar_map.py [out.png] [zmin zmax]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
ref = json.load(open(ROOT / "blender/reference/wean_hall/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, x0, y0, c = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"], dsm["cell"]
Z = np.array(dsm["z"]).reshape(ny, nx)
G = np.array(dem["z"]).reshape(ny, nx)
out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).with_name("dsm.png"))
zmin, zmax = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (5, 42)
S = 6
img = np.clip((Z - zmin) / (zmax - zmin), 0, 1)
rgb = np.zeros((ny, nx, 3), np.uint8)
# banded colormap: every 2 m a hue step so levels read clearly
band = ((Z - zmin) // 2).astype(int)
pal = np.array([[68,1,84],[59,82,139],[33,145,140],[94,201,98],[253,231,37],[240,120,40],[200,40,40],[255,255,255]])
rgb[:] = pal[np.clip(band, 0, 999) % len(pal)] * (0.5 + 0.5 * img[..., None])
rgb[(Z - G) < 2.5] = (30, 30, 30)
im = Image.fromarray(rgb[::-1]).resize((nx * S, ny * S), Image.NEAREST)
d = ImageDraw.Draw(im)
def P(x, y):
    return ((x - x0) * S + S / 2, (ny - 1 - (y - y0)) * S + S / 2)
for ring in ref["footprint"]:
    d.line([P(*p) for p in ring + [ring[0]]], fill=(255, 0, 255), width=2)
for n in ref["neighbors"]:
    if "27551364" in n["id"]:
        continue
    d.line([P(*p) for p in n["outer"] + [n["outer"][0]]], fill=(0, 255, 255), width=1)
for gx in range(int(x0 // 10 * 10), int(x0 + nx), 10):
    d.line([P(gx, y0), P(gx, y0 + ny)], fill=(90, 90, 90) if gx % 50 else (200, 200, 200), width=1)
for gy in range(int(y0 // 10 * 10), int(y0 + ny), 10):
    d.line([P(x0, gy), P(x0 + nx, gy)], fill=(90, 90, 90) if gy % 50 else (200, 200, 200), width=1)
im.save(out)
print("wrote", out, "grid lines every 10 m, bright every 50 m; x0", x0, "y0", y0)
