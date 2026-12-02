"""Verify's lidar-structure mask (dsm - dem > 2.5 within 6 m of the OSM outline) drawn in the G frame (TH=-15),
coloured by DSM height, with the OSM outline (white), neighbour outlines (green) and optional plan rects (env RECTS
'u0,u1,v0,v1;...'). Run from pipeline/: uv run python ../blender/reference/porter_hall/src/mask.py out.png zmin zmax"""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
D, E = r["dsm"], r["dem"]; nx, ny, c = D["nx"], D["ny"], D["cell"]
dz = np.array(D["z"]).reshape(ny, nx); ez = np.array(E["z"]).reshape(ny, nx)
TH = -15.0; C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda x, y: (x * C + y * S, -x * S + y * C)
ring = r["footprint"][0]
def pip(x, y, rg):
    ins = False
    for i in range(len(rg)):
        x1, y1 = rg[i]; x2, y2 = rg[(i + 1) % len(rg)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def segd(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)
out, zmin, zmax = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
u0, u1, v0, v1, Sc = -30, 90, -410, -320, 8
im = Image.new("RGB", ((u1 - u0) * Sc, (v1 - v0) * Sc), (25, 25, 25)); d = ImageDraw.Draw(im)
px = lambda u, v: ((u - u0) * Sc, (v1 - v) * Sc)
def col(t):
    t = min(max(t, 0), 1)
    return tuple(int(255 * min(max(1.5 - abs(4 * t - k), 0), 1)) for k in (3, 2, 1))
for j in range(ny):
    for i in range(nx):
        x, y = D["x0"] + i * c, D["y0"] + j * c
        ins = pip(x, y, ring)
        near = ins or min(segd(x, y, ring[k], ring[(k + 1) % len(ring)]) for k in range(len(ring))) < 6
        u, v = G(x, y)
        corners = [px(*G(x + a * 0.5, y + b * 0.5)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if dz[j, i] - ez[j, i] > 2.5:
            cc = col((dz[j, i] - zmin) / (zmax - zmin))
            if not near: cc = tuple(int(k * 0.35) for k in cc)
            d.polygon(corners, fill=cc)
        elif near:
            d.polygon(corners, fill=(55, 55, 70))
for g in range(u0, u1, 5):
    d.line([px(g, v0), px(g, v1)], fill=(90, 90, 90) if g % 10 else (150, 150, 150))
    if g % 10 == 0: d.text((px(g, v1)[0] + 2, 2), str(g), fill=(255, 255, 255))
for g in range(v0, v1, 5):
    d.line([px(u0, g), px(u1, g)], fill=(90, 90, 90) if g % 10 else (150, 150, 150))
    if g % 10 == 0: d.text((2, px(u0, g)[1] + 2), str(g), fill=(255, 255, 255))
for n in r["neighbors"]:
    pts = [px(*G(*p)) for p in n["outer"]]; d.line(pts + [pts[0]], fill=(0, 220, 0), width=1)
pts = [px(*G(*p)) for p in ring]; d.line(pts + [pts[0]], fill=(255, 255, 255), width=2)
for rc in filter(None, os.environ.get("RECTS", "").split(";")):
    a, b, e, f = map(float, rc.split(","))
    d.rectangle([px(a, f), px(b, e)], outline=(255, 0, 255), width=2)
im.save(out); print("saved", out, im.size)
