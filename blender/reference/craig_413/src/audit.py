"""Run in Blender after massing (read-only, never saves):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_413.blend --python blender/reference/craig_413/src/audit.py
Classifies every lidar-only cell of the verify check by what is there (neighbour outlines from ref.json, else open
ground = trees / poles / wires), and checks every model-only cell against the raw lidar returns in that cell: a
model-only cell whose returns sit on the model's roof is a real roof that the verify mask (DSM - DEM > 2.5 m) misses
(none expected here: the roof is 7.5 m up). Writes src/_audit.json."""
import json
import math

import numpy as np

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_413"
OX, OY, TH = -266.0, -8.75, math.radians(5.0)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": "CRAIG_413", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref = g["ref"]
dsm, dem = ref["dsm"], ref["dem"]
nx, cell = dsm["nx"], dsm["cell"]
P = np.array(ref["points"]).reshape(-1, 3)


def pin(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def near(x, y, ring, d):
    return any(pin(x + dx, y + dy, ring) for dx in (-d, 0, d) for dy in (-d, 0, d))


def G(x, y):
    dx, dy = x - OX, y - OY
    return round(dx * math.cos(TH) + dy * math.sin(TH), 1), round(-dx * math.sin(TH) + dy * math.cos(TH), 1)


lidar_only = {}
for (i, j) in g["only_lidar"]:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    zd = dsm["z"][j * nx + i]
    who = None
    for nb in ref["neighbors"]:
        if pin(x, y, nb["outer"]):
            who = nb["id"] + " " + (nb.get("name") or "")[:30]
            break
    if who is None:
        for nb in ref["neighbors"]:
            if near(x, y, nb["outer"], 1.0):
                who = "~" + nb["id"] + " " + (nb.get("name") or "")[:30]
                break
    if who is None:
        who = "inside own footprint" if pin(x, y, ref["footprint"][0]) else "open ground (tree/pole/wire)"
    lidar_only.setdefault(who, []).append((*G(x, y), round(zd, 2)))
for k, v in sorted(lidar_only.items(), key=lambda kv: -len(kv[1])):
    print("LIDAR_ONLY", len(v), k, v[:5])

model_only = []
for (i, j) in g["only_model"]:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    m = (abs(P[:, 0] - x) <= 0.5) & (abs(P[:, 1] - y) <= 0.5)
    zs = P[m, 2]
    model_only.append({"uv": G(x, y), "dsm": round(dsm["z"][j * nx + i], 2), "dem": round(dem["z"][j * nx + i], 2),
                       "dsm_minus_dem": round(dsm["z"][j * nx + i] - dem["z"][j * nx + i], 2),
                       "returns": int(m.sum()), "returns_p50": round(float(np.median(zs)), 2) if len(zs) else None})
on_roof = [c for c in model_only if c["returns_p50"] is not None and c["returns_p50"] > 8.7]
print("MODEL_ONLY", len(model_only), "with returns on a roof (Z > 8.7):", len(on_roof),
      "dsm-dem range", min((c["dsm_minus_dem"] for c in model_only), default=None),
      max((c["dsm_minus_dem"] for c in model_only), default=None))
for c in model_only:
    print("  ", c)
json.dump({"lidar_only": lidar_only, "model_only": model_only}, open(ROOT + f"/blender/reference/{SLUG}/src/_audit.json", "w"), indent=0)

# Masked IoU: drop the lidar-only cells that are a neighbour's roof (inside or within 1 m of its outline) or open
# ground west of the street front / east of the rear (street trees, poles, wires); what is left must be ours.
own = [k for k in lidar_only if k == "inside own footprint"]
expl = sum(len(v) for k, v in lidar_only.items() if k not in own)
cov = len(g["cov_m"] | g["cov_l"]) - expl
print("MASKED_IOU", round(1 - (len(g["only_lidar"]) - expl + len(g["only_model"])) / max(cov, 1), 4),
      "unexplained lidar-only", len(g["only_lidar"]) - expl, "model-only", len(g["only_model"]))
