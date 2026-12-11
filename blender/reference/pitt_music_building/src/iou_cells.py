"""Classify the verify run's disagreement cells: lidar-only cells (DSM - DEM > 2.5 m within 6 m of the outline that the
model does not cover, more than one cell from model cover) as tree (rough point spread / no flat return) or structure.
Run from the repo root after `hero.mjs verify`: uv run --project pipeline python blender/reference/pitt_music_building/src/iou_cells.py"""
import json, math
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
P = np.array(r["points"]).reshape(-1, 3)
dsm, dem = r["dsm"], r["dem"]
nx = dsm["nx"]
fp = r["footprint"][0]


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def near(x, y, d):
    for i in range(len(fp)):
        ax, ay = fp[i]; bx, by = fp[(i + 1) % len(fp)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(ax + dx * t - x, ay + dy * t - y) < d:
            return True
    return False


lid = set()
for j in range(dsm["ny"]):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not (pip(x, y, fp) or near(x, y, 6.0)):
            continue
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            lid.add((i, j))
v = json.load(open(D / "hero" / "verify.json"))
print("verify:", {k: v[k] for k in ("iou_lidar_tolerant", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")})
# re-derive the model cover from the plan polygons is not exact; instead list every lidar cell outside the plan
plan = json.load(open(D / "src" / "_plan.json"))
cats = {"tree": 0, "structure": 0, "inside-plan": 0}
rows = []
for (i, j) in sorted(lid):
    x, y = dsm["x0"] + i, dsm["y0"] + j
    if any(pip(x, y, poly) for poly in plan.values()):
        cats["inside-plan"] += 1
        continue
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    z = P[m, 2]
    sp = np.percentile(z, 90) - np.percentile(z, 10) if len(z) > 2 else 9
    kind = "tree" if (sp > 0.6 or len(z) < 2) else "structure"
    cats[kind] += 1
    u, vv = x * C + y * S, -x * S + y * C
    rows.append((kind, round(u, 1), round(vv, 1), round(dsm["z"][j * nx + i], 1), round(dem["z"][j * nx + i], 1), len(z), round(sp, 2)))
print(cats)
for r_ in rows:
    if r_[0] == "structure":
        print(r_)
