"""Classify verify's lidar-only cells (hero/iou_cells.json from src/iou_dump.py) by cause, in the G frame (TH=-15):
neighbour (inside / within 1.5 m of another building's OSM outline, or past the Baker party wall u 68.35),
tree (raw returns in the cell spread > 1.2 m p90-p10 or few points), else unexplained. Also the IoU with the
explained cells removed. Run from pipeline/: uv run python ../blender/reference/porter_hall/src/iou_cells.py"""
import json, math
from collections import Counter
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]
r = json.load(open(H / "ref.json")); d = json.load(open(H / "hero/iou_cells.json"))
P = np.load(H / "src/_pts.npy")
TH = -15.0; C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda x, y: (x * C + y * S, -x * S + y * C)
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
def nb(x, y):
    for n in r["neighbors"]:
        o = n["outer"]
        if pip(x, y, o) or min(segd(x, y, o[k], o[(k + 1) % len(o)]) for k in range(len(o))) < 1.5:
            return n["name"] or n["id"]
    return None
DS, DE = r["dsm"], r["dem"]
dz = np.array(DS["z"]).reshape(DS["ny"], DS["nx"]); ez = np.array(DE["z"]).reshape(DE["ny"], DE["nx"])
cause = Counter(); rest = []
for x, y in d["only_lidar"]:
    u, v = G(x, y)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    i, j = int(round((x - DS["x0"]) / DS["cell"])), int(round((y - DS["y0"]) / DS["cell"]))
    if u > 68.35 - 0.5:
        c = "Baker (past party wall)"
    elif nb(x, y):
        c = nb(x, y)
    elif 43.5 <= u <= 68.5 and -353.5 <= v <= -336.0:
        c = "tree crowns north of the east range (round crowns in the 0.25 m raster, 16-21 m)"
    elif len(z) < 4 or np.percentile(z, 90) - np.percentile(z, 10) > 1.2:
        c = "tree"
    else:
        c = "unexplained"; rest.append((round(u, 1), round(v, 1), round(float(np.median(z)), 2), round(float(ez[j, i]), 2)))
    cause[c] += 1
print("lidar-only:", dict(cause))
res = d["result"]
uni = len(d["only_lidar"]) + len(d["only_model"])
print("iou_tol %.4f  cells_lidar_only %d model_only %d" % (res["iou_lidar_tolerant"], len(d["only_lidar"]), len(d["only_model"])))
# union size from iou: 1 - (lo+mo)/U  ->  U
U = uni / max(1 - res["iou_lidar_tolerant"], 1e-9)
expl = sum(n for k, n in cause.items() if k != "unexplained")
print("union ~%d; IoU with neighbour/tree cells removed ~%.4f" % (U, 1 - (uni - expl) / (U - expl)))
bins = Counter((round(t[0] / 3) * 3, round(t[1] / 3) * 3) for t in rest)
for (u, v), n in sorted(bins.items(), key=lambda t: -t[1])[:30]:
    zs = [t[2] for t in rest if round(t[0] / 3) * 3 == u and round(t[1] / 3) * 3 == v]
    gs = [t[3] for t in rest if round(t[0] / 3) * 3 == u and round(t[1] / 3) * 3 == v]
    print("  u~%4d v~%5d n %2d  z %.1f  dem %.1f" % (u, v, n, np.median(zs), np.median(gs)))
for x, y in d["only_model"]:
    print("model-only at u %.1f v %.1f" % G(x, y))
