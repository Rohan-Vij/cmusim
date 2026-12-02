"""Attribute the lidar-only cells of the verify check (uv run python from pipeline/, after src/iou_dump.py).

    uv run python ../blender/reference/ansys_hall/src/iou_cells.py [png]

Each lidar-only cell (hero/iou_cells.json, world x/y of the cell corner; cell centre = +0.5) is labelled:
  porter_link     - Porter's north link strip, v' < -371.1 (Porter lane, TH -15: LinkN v -379.9..-372.6, steps from -371.0)
  porter_pavilion - Porter's pyramid pavilion, u' > 7.0 and v' < -355.3 (eave rim u 4.2.. in Porter's frame = u' 7.45)
  porter_terrace  - Porter's one-storey terrace base / north service yard, u' > 8.0 (Porter TerraceN from u' 8.7)
  hamerschlag     - Hamerschlag's arcade band / Mall plaza, v > -329.8 (Hamerschlag lane, same TH -15.5)
  neighbour       - inside another building's OSM outline in ref.json
  gap             - the 1-2 m light gaps between ANSYS and Porter, and the open stair well u 0.3..6.5, v -331..-329.8:
                    DSM within 3 m of grade there means smear from the adjoining walls
  tree            - raw returns penetrate (p90 - p10 > 1.0 m or max - min > 1.5 m)
  ramp_court      - west court / ramp items west of the deck (u < -14.5), < 4 m above grade
  solid           - anything else (must be explained)
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

TH = -15.5
HERE = Path(__file__).resolve().parents[1]
r = json.load(open(HERE / "ref.json"))
cells = json.load(open(HERE / "hero/iou_cells.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dsm, dem = r["dsm"], r["dem"]
nx, ny = dsm["nx"], dsm["ny"]
DS = np.array(dsm["z"]).reshape(ny, nx)
DE = np.array(dem["z"]).reshape(ny, nx)


def G(x, y):
    return x * c + y * s, -x * s + y * c


def inside(pt, ring):
    x, y = pt
    n = len(ring)
    ins = False
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


def label(x, y):
    cx, cy = x + 0.5, y + 0.5
    u, v = G(cx, cy)
    i, j = int(round((x - dsm["x0"]) / dsm["cell"])), int(round((y - dsm["y0"]) / dsm["cell"]))
    hag = DS[j, i] - DE[j, i]
    m = (np.abs(P[:, 0] - cx) < 0.5) & (np.abs(P[:, 1] - cy) < 0.5)
    z = P[m, 2]
    if v > -329.8:
        return "hamerschlag", u, v, hag
    if v < -371.1:
        return "porter_link", u, v, hag
    if u > 7.0 and v < -355.3:
        return "porter_pavilion", u, v, hag
    if u > 8.0:
        return "porter_terrace", u, v, hag
    for n in r["neighbors"]:
        if inside((cx, cy), n["outer"]):
            return "neighbour", u, v, hag
    if (u > 6.0 or (u > 1.5 and v < -368.0) or (0.3 < u < 6.5 and v > -331.0)) and hag < 3.0:
        return "gap", u, v, hag
    if len(z) > 3 and (np.percentile(z, 90) - np.percentile(z, 10) > 1.0 or z.max() - z.min() > 1.5):
        return "tree", u, v, hag
    if u < -14.5 and hag < 4.0:
        return "ramp_court", u, v, hag
    return "solid", u, v, hag


labs = [label(x, y) for x, y in cells["only_lidar"]]
cnt = Counter(l[0] for l in labs)
print("lidar-only cells", len(labs), dict(cnt.most_common()))
for l in labs:
    if l[0] in ("solid", "tree", "ramp_court", "gap"):
        print("  %-11s u %6.1f v %7.1f hag %5.1f" % l)
res = cells["result"]
iou = res["iou_lidar_tolerant"]
n_l, n_m = len(labs), len(cells["only_model"])
union = (n_l + n_m) / (1 - iou)                       # iou_tolerant = 1 - (L + M) / |union|
expl = sum(v for k, v in cnt.items() if k != "solid")  # cells owned by neighbours / trees / gaps
print("tolerant IoU %.4f -> with the explained cells removed %.4f" % (iou, 1 - (n_l - expl + n_m) / (union - expl)))
