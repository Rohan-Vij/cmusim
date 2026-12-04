# Lidar-only / model-only cells (same rule as verify_against_lidar.py), model coverage from the massing rings.
import json, math, sys
import numpy as np
sys.argv = [sys.argv[0]]
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
src = open(ROOT + "/blender/reference/wqed/src/massing.py").read()
head = src.split("# =====")[0].replace("import bpy", "").replace("import bmesh", "")
g = {}
exec(head, g)
ref = json.load(open(ROOT + "/blender/reference/wqed/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
c_, s_ = g["_c"], g["_s"]
def pip(u, v, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > v) != (y2 > v) and u < (x2 - x1) * (v - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
R = lambda u0, u1, v0, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
rings = [g["MAIN_RING"], g["SLOT_RING"], R(g["U_E11_W"], g["U_E11_E"], g["V_E_3"], g["V_E11_N"]),
         R(g["U_E13_W"], g["U_E13_E"], g["V_E11_N"], g["V_E13_N"])]
fp = ref["footprint"][0]
def near(x, y, d):
    for i in range(len(fp)):
        ax, ay = fp[i]; bx, by = fp[(i + 1) % len(fp)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < d:
            return True
    return False
def infp(x, y):
    return pip(x, y, fp)
cm, cl = set(), set()
info = {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not infp(x, y) and not near(x, y, 6.0):
            continue
        u, v = x * c_ + y * s_, -x * s_ + y * c_
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if any(pip(u, v, r) for r in rings): cm.add((i, j))
        if zd - zg > 2.5: cl.add((i, j))
        info[(i, j)] = (round(u, 1), round(v, 1), round(zd, 1), round(zg, 1))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
ol = sorted(cl - dil(cm)); om = sorted(cm - dil(cl))
print("lidar-only", len(ol), "model-only", len(om), "iou_tol", round(1 - (len(ol) + len(om)) / len(cm | cl), 4))
for k in ol: print("L", info[k])
for k in om: print("M", info[k])
