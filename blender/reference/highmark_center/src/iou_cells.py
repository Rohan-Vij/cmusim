"""Highmark Center: list lidar-only cells (DSM-DEM > 2.5, within 6 m of the OSM outline, not covered by the model mask
read from hero/verify_cells.json if present, else uses verify.json samples) in G frame with point stats.
Run with uv from pipeline/:  uv run python ../blender/reference/highmark_center/src/iou_cells.py"""
import json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]
r = json.load(open(H / "ref.json"))
P = np.load(H / "src/_pts.npy")
TH = math.radians(-15.5); C, S = math.cos(TH), math.sin(TH)
cells = json.load(open(H / "hero/iou_cells.json"))["only_lidar"]
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C; Z = P[:, 2]
D, E = r["dsm"], r["dem"]
rows = []
for x, y in cells:
    i, j = int(round((x - D["x0"]) / D["cell"])), int(round((y - D["y0"]) / D["cell"]))
    zd, zg = D["z"][j * D["nx"] + i], E["z"][j * D["nx"] + i]
    u, v = x * C + y * S, -x * S + y * C
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    spread = (np.percentile(Z[m], 90) - np.percentile(Z[m], 10)) if m.sum() > 3 else -1
    rows.append((round(u, 1), round(v, 1), round(zd, 1), round(zd - zg, 1), int(m.sum()), round(spread, 1)))
rows.sort(key=lambda t: (t[1], t[0]))
for t in rows: print("u %6.1f v %7.1f dsm %5.1f hag %5.1f n %3d spread %4.1f" % t)
