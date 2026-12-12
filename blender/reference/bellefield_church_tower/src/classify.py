"""Classify verify's lidar-only cells (analysis helper). Rebuilds verify's masks from ref.json, this model's
_plan.json (every massing object rises > 2 m) and bellefield_towers' _plan.json (read only)."""
import json
from pathlib import Path
import numpy as np


class MPath:
    def __init__(self, pts):
        self.p = [tuple(map(float, q)) for q in pts]

    def inside(self, x, y):
        ins, n = False, len(self.p)
        for i in range(n):
            (x1, y1), (x2, y2) = self.p[i], self.p[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
                ins = not ins
        return ins

    def dist(self, x, y):
        import numpy as _np
        P = _np.array(self.p); q = _np.array([x, y])
        return min(seg_d(q, P[i], P[(i + 1) % len(P)]) for i in range(len(P)))

    def contains_point(self, xy, radius=0.0):
        x, y = xy
        return self.inside(x, y) or (radius > 0 and self.dist(x, y) <= radius)

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
ref = json.load(open(HERE / "ref.json"))
plan = json.load(open(HERE / "src" / "_plan.json"))
tow = json.load(open(ROOT / "blender/reference/bellefield_towers/src/_plan.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
fp = np.array(ref["footprint"][0])


def seg_d(p, a, b):
    t = np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9), 0, 1)
    return np.linalg.norm(a + (b - a) * t - p)


def near(x, y, d):
    p = np.array([x, y])
    return any(seg_d(p, fp[i], fp[(i + 1) % len(fp)]) < d for i in range(len(fp)))


fpp = MPath(fp)
mods = [MPath(np.array(v)) for k, v in plan.items()]
towers = [MPath(np.array(tow[k])) for k in ("M_Body",) if k in tow]
cov_m, cov_l, lab = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not fpp.contains_point((x, y)) and not near(x, y, 6.0):
            continue
        if any(m.contains_point((x, y)) for m in mods):
            cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5:
            cov_l.add((i, j))
            h = DS[j, i]
            if any(t.contains_point((x, y), radius=-2.0) or t.contains_point((x, y), radius=2.0) for t in towers):
                lab[(i, j)] = "bellefield_towers slab / curve (DSM %.1f)" % h
            elif h - DE[j, i] < 4.0:
                lab[(i, j)] = "hedge / low planting"
            else:
                lab[(i, j)] = "tree canopy (DSM %.0f)" % h


def dil(s):
    return {(a + p, b + q) for a, b in s for p in (-1, 0, 1) for q in (-1, 0, 1)}


lo = sorted(cov_l - dil(cov_m)); mo = sorted(cov_m - dil(cov_l))
print(f"model cells {len(cov_m)}  lidar cells {len(cov_l)}  lidar-only {len(lo)}  model-only {len(mo)}")
print(f"iou_lidar_tolerant {1 - (len(lo) + len(mo)) / len(cov_m | cov_l):.4f}")
from collections import Counter
cnt = Counter(lab[k].split(" (")[0] for k in lo)
print(cnt)
for k in lo:
    x, y = dsm["x0"] + k[0] * c, dsm["y0"] + k[1] * c
    print(f"  ({x:.0f},{y:.0f}) {lab[k]}")
others = [k for k in lo if not lab[k].startswith("bellefield") and not lab[k].startswith("tree") and not lab[k].startswith("hedge")]
excl = {k for k in lo if lab[k].split(" (")[0] in ("bellefield_towers slab / curve", "tree canopy", "hedge / low planting")}
U = (cov_m | cov_l) - excl
print(f"excluding neighbour + vegetation: iou_tolerant {1 - (len(lo) - len(excl) + len(mo)) / len(U):.4f}")
