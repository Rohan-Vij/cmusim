# Bramer House lidar audit (run headless, never saves):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bramer_house.blend \
#       --python blender/reference/bramer_house/src/audit.py
# 1. Raw-point roof check: the DSM is tree canopy over almost the whole roof (verify compares 1 cell), so the roof is
#    checked against raw returns instead: every 0.5 m cell inside the model plan whose points have a z spread
#    < 0.3 m (pure roof, no canopy over it) -> residual = model top (ray) - median z of the cell.
# 2. Lidar-only cells of hero.py verify (DSM - DEM > 2.5 m, > 1 cell from the model, within 6 m of OSM): classify each
#    from its raw points: canopy (z spread >= 2 m), low (top < DEM + 2.5 m returns only... i.e. cars / shrubs below
#    2.5 m in the raw points, the DSM cell catching a neighbour), solid (spread < 2 m, above 2.5 m), none.
# Writes blender/reference/bramer_house/renders/review/audit.json and prints a summary.
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
sys.path.insert(0, str(ROOT / "blender/scripts"))
from kit import common  # noqa: E402

SLUG = "bramer_house"
ref = json.load(open(ROOT / f"blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
coll = common.model_collection(SLUG)
verts, polys = common.world_mesh_data(common.model_objects(coll, {"MESH"}))
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))


def top(x, y):
    h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
    return h[0].z if h[0] is not None else None


# ---- 1. raw-point roof residual
cs = 0.5
ix = np.floor(P[:, 0] / cs).astype(int)
iy = np.floor(P[:, 1] / cs).astype(int)
cells = {}
for k, key in enumerate(zip(ix, iy)):
    cells.setdefault(key, []).append(k)
res = []
for (i, j), ks in cells.items():
    if len(ks) < 2:
        continue
    z = P[ks, 2]
    if z.max() - z.min() >= 0.3:
        continue
    x, y = (i + 0.5) * cs, (j + 0.5) * cs
    zm = top(x, y)
    if zm is None or zm < 26.0:
        continue
    res.append((zm - float(np.median(z)), x, y, zm, float(np.median(z))))
# cells whose points float > 1 m over the model are single-return canopy tops (crowns over the roof); cells > 1 m
# under the model would be overshoot (model too high / too wide) and are listed
on = [a for a in res if abs(a[0]) <= 1.0]
r = np.array([a[0] for a in on])
roof = {"pure_cells": len(res), "on_roof": len(on),
        "canopy_over_roof": sum(1 for a in res if a[0] < -1.0),
        "model_over_points": [[round(v, 2) for v in a] for a in res if a[0] > 1.0],
        "median_abs": round(float(np.median(np.abs(r))), 3) if len(r) else None,
        "p95_abs": round(float(np.percentile(np.abs(r), 95)), 3) if len(r) else None,
        "bias_median": round(float(np.median(r)), 3) if len(r) else None,
        "worst_on_roof": [[round(v, 2) for v in a] for a in sorted(on, key=lambda a: -abs(a[0]))[:10]]}

# ---- 2. lidar-only cells
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
ring = ref["footprint"][0]


def near(x, y, d):
    for a, b in zip(ring, ring[1:] + ring[:1]):
        ax, ay, bx, by = *a, *b
        L = (bx - ax) ** 2 + (by - ay) ** 2
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max(L, 1e-9)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < d:
            return True
    return False


def inside(x, y):
    ins = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not inside(x, y) and not near(x, y, 6.0):
            continue
        zg = dem["z"][j * nx + i]
        zm = top(x, y)
        if zm is not None and zm - zg > 2.0:
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - zg > 2.5:
            cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil)
kinds = {}
samples = {}
for i, j in only_l:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zg = dem["z"][j * nx + i]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    if len(z) == 0:
        kind = "dsm_only"
    elif z.max() - z.min() >= 2.0:
        kind = "canopy"
    elif z.max() - zg < 2.5:
        kind = "low"
    else:
        kind = "solid"
    kinds[kind] = kinds.get(kind, 0) + 1
    samples.setdefault(kind, []).append((round(x, 1), round(y, 1), round(float(z.max()) if len(z) else 0, 2),
                                         round(float(z.max() - z.min()) if len(z) else 0, 2), round(zg, 2)))
out = {"roof_raw": roof, "lidar_only": len(only_l), "kinds": kinds,
       "solid_cells": samples.get("solid", []), "low_cells": samples.get("low", [])[:20],
       "canopy_sample": samples.get("canopy", [])[::20]}
dst = ROOT / f"blender/reference/{SLUG}/renders/review"
dst.mkdir(parents=True, exist_ok=True)
(dst / "audit.json").write_text(json.dumps(out, indent=1))
print("AUDIT", json.dumps({k: out[k] for k in ("roof_raw", "lidar_only", "kinds", "solid_cells")}))
