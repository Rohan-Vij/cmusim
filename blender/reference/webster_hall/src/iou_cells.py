# Run inside Blender (blender -b blender/webster_hall.blend --python src/iou_cells.py): runs verify_against_lidar.py
# on the saved massing and classifies the lidar-only / model-only cells (by neighbour outline within 1 m, else by
# raw-point roughness: p90-p10 > 1 m = tree) and prints a map ('#' model, 'L' lidar-only beyond 1 m, 'M' model-only).
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
R = ROOT + "/blender/reference/webster_hall/"
g = {"REF_JSON": R + "ref.json", "MODEL_COLLECTION": "WEBSTER_HALL", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
res = g["result"]
print("VERIFY", json.dumps({k: v for k, v in res.items() if k not in ("worst_cells",)}))
ref = g["ref"]; dsm = ref["dsm"]; nx = dsm["nx"]
only_l, only_m, cov_m, cov_l = g["only_lidar"], g["only_model"], g["cov_m"], g["cov_l"]


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def near(x, y, ring, d):
    if pip(x, y, ring):
        return True
    for i in range(len(ring)):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
        L2 = (bx - ax) ** 2 + (by - ay) ** 2
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max(L2, 1e-9)))
        if math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y) < d:
            return True
    return False


P = np.load(R + "src/_pts.npy")
cls = {}
for (i, j) in only_l:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    k = None
    for n in ref["neighbors"]:
        if near(x, y, n["outer"], 1.0):
            k = n["name"] or n["id"]; break
    if k is None:
        m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        zs = P[m, 2]
        k = "no points" if len(zs) == 0 else ("rough(tree?)" if np.percentile(zs, 90) - np.percentile(zs, 10) > 1.0 else "flat")
        if k == "flat":
            k = f"flat"
            cls.setdefault("flat_list", []).append((x, y, round(float(np.median(zs)), 2)))
    cls[k] = cls.get(k, 0) + 1 if not isinstance(cls.get(k), list) else cls[k]
for k, v in cls.items():
    print(k, v if not isinstance(v, list) else sorted(v))
print("model-only", [(dsm["x0"] + i, dsm["y0"] + j) for i, j in only_m])
xs = [i for i, j in cov_m | cov_l]; ys = [j for i, j in cov_m | cov_l]
OL, OM = set(only_l), set(only_m)
for j in range(max(ys), min(ys) - 1, -1):
    row = ""
    for i in range(min(xs), max(xs) + 1):
        row += "L" if (i, j) in OL else "M" if (i, j) in OM else "#" if (i, j) in cov_m else "l" if (i, j) in cov_l else " "
    print(f"{dsm['y0'] + j:6.0f} {row}")
print("x0", dsm["x0"] + min(xs))
