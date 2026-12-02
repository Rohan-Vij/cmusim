"""Label the verify lidar-only cells (hero/verify_cells.json from verify_dump.py) and compute a masked IoU.

    python blender/reference/roberts_hall/src/classify_cells.py [-v]

Labels (G frame TH -15.5, as massing.py):
  'nb:<name>'  inside or within 1.5 m of a neighbour building outline;
  'nb:Hamerschlag Hall (lidar wall)'  u > -51.0: Hamerschlag's lidar west wall / tower base, ~2-7 m west of its OSM
               outline (the light well u -56.0..-49.6 between the two buildings is empty in the lidar);
  'tree'       raw returns in the 2 x 2 m around the cell spread > 2 m (p90 - p10), or sparse returns > 6 m up;
  'low'        h = dsm - dem < 5 m outside the model plan: the DEM under the hollow-side service strip, the north
               drive and the SE equipment yard is 2.5-4.5 m below the lidar's lowest returns (ground-level
               returns, retaining / yard walls), not building;
  'building?'  everything else (must be explained or fixed).
"""
import json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
REFD = ROOT / "blender/reference/roberts_hall"
ref = json.load(open(REFD / "ref.json"))
cells = json.load(open(REFD / "hero/verify_cells.json"))
P = np.array(ref["points"]).reshape(-1, 3)


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def dseg(px, py, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        best = min(best, math.hypot(ax + t * dx - px, ay + t * dy - py))
    return best


def label(cl):
    x, y = cl["x"], cl["y"]
    if cl["u"] > -51.0:
        return "nb:Hamerschlag Hall (lidar wall)"
    for n in ref["neighbors"]:
        if pip(x, y, n["outer"]) or dseg(x, y, n["outer"]) < 1.5:
            return "nb:" + n["name"]
    m = (np.abs(P[:, 0] - x) <= 1.0) & (np.abs(P[:, 1] - y) <= 1.0)   # 2 x 2 m neighbourhood
    z = P[m, 2]
    if len(z) >= 3 and np.percentile(z, 90) - np.percentile(z, 10) > 2.0:
        return "tree"
    if len(z) < 3 and cl["h"] > 6:
        return "tree"
    if cl["h"] < 5:
        return "low"
    return "building?"


counts = {}
rows = []
for cl in cells["lidar_only"]:
    lab = label(cl)
    key = lab if lab.startswith("nb:") or lab == "tree" else lab
    counts[key] = counts.get(key, 0) + 1
    rows.append((lab, cl))
excl = sum(v for k, v in counts.items() if k != "building?")
keep = counts.get("building?", 0) + len(cells["model_only"])
union = cells["union"] - excl
print("lidar_only", len(cells["lidar_only"]), "model_only", len(cells["model_only"]), counts)
print("masked tolerant IoU %.4f" % (1 - keep / max(union, 1)))
if "-v" in sys.argv:
    for lab, cl in rows:
        if lab == "building?":
            print(f"  u {cl['u']:7.1f} v {cl['v']:7.1f} dsm {cl['dsm']:6.2f} dem {cl['dem']:6.2f} h {cl['h']:5.2f}")
