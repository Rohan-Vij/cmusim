"""Classify the verify 'lidar-only beyond 1 m' cells (recomputes the verify masks in plain Python from the massing
rectangles). uv run python ../blender/reference/hall_of_the_arts/src/lidar_only.py"""
import json, math
from pathlib import Path
import numpy as np
TH = -15.04
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
ring = r["footprint"][0]
RECTS = [(337.45, 375.8, -396.4, -378.2), (371.15, 387.35, -393.9, -384.85), (333.65, 345.3, -385.5, -363.3),
         (333.65, 341.85, -363.3, -358.35), (328.3, 334.15, -385.5, -379.7), (328.3, 337.6, -402.15, -385.5),
         (341.85, 367.3, -364.4, -349.8), (345.3, 368.3, -369.8, -364.4), (366.6, 368.3, -376.5, -369.8),
         (368.3, 375.8, -378.2, -364.4), (375.8, 386.85, -382.0, -364.4), (375.8, 386.85, -384.85, -382.0)]
def G(x, y): return x * c + y * s, -x * s + y * c
def pin(x, y):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def dseg(x, y):
    best = 1e9
    for i in range(len(ring)):
        a = np.array(ring[i]); b = np.array(ring[(i + 1) % len(ring)]); p = np.array([x, y])
        t = max(0, min(1, (p - a) @ (b - a) / ((b - a) @ (b - a))))
        best = min(best, np.linalg.norm(a + (b - a) * t - p))
    return best
d, e = r["dsm"], r["dem"]
nx, ny = d["nx"], d["ny"]
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not pin(x, y) and dseg(x, y) >= 6: continue
        u, v = G(x, y)
        if any(a <= u <= b and cc <= v <= dd for a, b, cc, dd in RECTS): cm.add((i, j))
        if d["z"][j * nx + i] - e["z"][j * nx + i] > 2.5: cl.add((i, j))
dil = {(i + a, j + b) for i, j in cm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = cl - dil
cats = {}
for i, j in only:
    u, v = G(d["x0"] + i, d["y0"] + j)
    if u > 366.5 and v > -365: k = "posner"
    elif 345 < u < 367 and -378.5 < v < -369: k = "courtyard trees"
    elif v < -396: k = "south of bar (Frew St trees)"
    elif u < 333: k = "west (Peace Garden / CFA)"
    elif v > -350: k = "north (Kraus Campo / CFA)"
    elif u > 386: k = "east (Tech St)"
    else: k = "other %.1f %.1f" % (u, v)
    cats.setdefault(k, []).append((round(u, 1), round(v, 1), round(d["z"][j * nx + i] - e["z"][j * nx + i], 1)))
print("model", len(cm), "lidar", len(cl), "lidar-only", len(only), "tolerant iou %.4f" % (1 - len(only) / len(cm | cl)))
expl = sum(len(v) for k, v in cats.items() if k.startswith(("posner", "south of bar", "courtyard")))
print("tolerant iou without Posner + tree cells %.4f" % (1 - (len(only) - expl) / (len(cm | cl) - expl)))
for k, v in sorted(cats.items(), key=lambda t: -len(t[1])):
    print("%-32s %4d  e.g. %s" % (k, len(v), v[:4]))
