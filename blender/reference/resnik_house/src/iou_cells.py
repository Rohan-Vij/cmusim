"""Attribute the lidar-only cells of the verify check (python, after src/iou_dump.py has written hero/iou_cells.json).

    python blender/reference/resnik_house/src/iou_cells.py

Each lidar-only cell (world x/y of the cell corner, as verify samples it) is labelled:
  tartans  - inside the Tartans Pavilion OSM outline (way/1000419332, the separate one-storey dining pavilion against
             the bar's north wall, roof 20-22 m) or within 1 m of it
  neighbour- inside another OSM outline in ref.json
  south_trees - cells south of the bar (v < -148) under 6.5 m: the row of small round-crowned trees on the south walk
  light_mast  - single tall poles north of v -118 (Gesling Stadium lights)
  low_edge    - DSM less than 3.2 m over grade or no raw returns: smear next to the walls
  tree     - raw returns penetrate: p90 - p10 > 1.0 m or max - min > 1.5 m within the cell (crowns along the south walk,
             the trees west of the west pavilion and east of the NE pavilion)
  solid    - anything else (must be explained)
Prints counts and the tolerant IoU with each class removed."""
import json, math
from collections import Counter
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]
r = json.load(open(HERE / "ref.json"))
d = json.load(open(HERE / "hero/iou_cells.json"))
P = np.load(Path(__file__).with_name("_pts.npy"))
dsm, dem = r["dsm"], r["dem"]
TH = -15.9
C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i - 1]; x2, y2 = ring[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def near(x, y, ring, dd):
    return pip(x, y, ring) or any(pip(x + a, y + b, ring) for a, b in ((dd, 0), (-dd, 0), (0, dd), (0, -dd)))


tart = [n for n in r["neighbors"] if n["id"] == "way/1000419332"][0]["outer"]
others = [n["outer"] for n in r["neighbors"] if n["id"] != "way/1000419332"]
lab = []
for x, y in d["only_lidar"]:
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    i, j = int(round((x - dem["x0"]) / dem["cell"])), int(round((y - dem["y0"]) / dem["cell"]))
    zg = dem["z"][j * dem["nx"] + i]
    u, v = x * C + y * S, -x * S + y * C
    hag = float(z.max() - zg) if len(z) else 0.0
    if near(x, y, tart, 1.0):
        L = "tartans"
    elif any(pip(x, y, o) for o in others):
        L = "neighbour"
    elif len(z) >= 3 and (np.percentile(z, 90) - np.percentile(z, 10) > 1.0 or z.max() - z.min() > 1.5):
        L = "tree"
    elif v < -148.0 and hag < 6.5:
        L = "south_trees"    # row of small round-crowned trees along the south walk (3-5 m, crowns v -148..-153)
    elif v > -118.0 and hag > 15:
        L = "light_mast"     # Gesling Stadium light masts on the north side (z 36-38, single poles)
    elif hag < 2.6 + 0.6 or len(z) == 0:
        L = "low_edge"       # DSM barely over the 2.5 m cover threshold / no raw returns (smear)
    else:
        L = "solid"
    lab.append((L, x, y, round(float(z.max()) if len(z) else -1, 2), round(float(z.max() - zg) if len(z) else -1, 2),
                len(z)))
cnt = Counter(l[0] for l in lab)
res = d["result"]
print("lidar-only", len(lab), dict(cnt), "model-only", len(d["only_model"]))
# union size from the reported tolerant IoU: iou = 1 - (L + M) / U
U = (len(lab) + len(d["only_model"])) / max(1 - res["iou_lidar_tolerant"], 1e-9)
for drop in (("tartans",), ("tartans", "tree", "south_trees"), ("tartans", "tree", "south_trees", "light_mast", "low_edge", "neighbour")):
    n = sum(cnt[k] for k in drop)
    print("IoU without", "+".join(drop), round(1 - (len(lab) - n + len(d["only_model"])) / (U - n), 4))
for l in lab:
    if l[0] == "solid":
        print("solid", l[1:])
