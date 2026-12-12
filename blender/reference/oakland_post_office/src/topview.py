# Top-view PNG of the lidar (max z per 0.25 m cell, colour-ramped) with the OSM footprint and a 5 m grid.
# uv run --project pipeline python blender/reference/oakland_post_office/src/topview.py [zlo] [zhi]
import json, sys
import numpy as np
from PIL import Image, ImageDraw
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
r = json.load(open(B + "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
fp = np.array(r["footprint"][0])
zlo = float(sys.argv[1]) if len(sys.argv) > 1 else -2
zhi = float(sys.argv[2]) if len(sys.argv) > 2 else 6
x0, x1, y0, y1 = -640, -575, -575, -500
S = 8  # px per m
W, H = int((x1 - x0) * S), int((y1 - y0) * S)
img = np.zeros((H, W, 3), np.uint8) + 30
m = (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1)
Q = P[m]
Q = Q[np.argsort(Q[:, 2])]
px = ((Q[:, 0] - x0) * S).astype(int); py = ((y1 - Q[:, 1]) * S).astype(int)
t = np.clip((Q[:, 2] - zlo) / (zhi - zlo), 0, 1)
col = np.stack([255 * t, 255 * (1 - abs(2 * t - 1)), 255 * (1 - t)], 1).astype(np.uint8)
col[Q[:, 2] < zlo] = (90, 90, 90)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        img[np.clip(py + dy, 0, H - 1), np.clip(px + dx, 0, W - 1)] = col
im = Image.fromarray(img); d = ImageDraw.Draw(im)
for x in range(x0, x1 + 1, 5):
    d.line([((x - x0) * S, 0), ((x - x0) * S, H)], fill=(255, 255, 255) if x % 25 == 0 else (80, 80, 80))
    if x % 25 == 0: d.text(((x - x0) * S + 2, 2), str(x), fill=(255, 255, 255))
for y in range(y0, y1 + 1, 5):
    d.line([(0, (y1 - y) * S), (W, (y1 - y) * S)], fill=(255, 255, 255) if y % 25 == 0 else (80, 80, 80))
    if y % 25 == 0: d.text((2, (y1 - y) * S + 2), str(y), fill=(255, 255, 255))
d.line([((x - x0) * S, (y1 - y) * S) for x, y in list(fp) + [fp[0]]], fill=(255, 255, 255), width=2)
import os; os.makedirs(B + "renders", exist_ok=True)
im.save(B + f"renders/lidar_top_{zlo:g}_{zhi:g}.png")
print("saved", W, H)
