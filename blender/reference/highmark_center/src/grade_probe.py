"""Grade (DEM) profiles 1.5 m outside each facade line, G frame (TH -15.5). Plain python: python grade_probe.py"""
import json, math
TH = math.radians(-15.5); C, S = math.cos(TH), math.sin(TH)
r = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/highmark_center/ref.json"))
d = r["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
print("WEST  (u 425.5) v:", [(v, round(gz(425.5, v), 1)) for v in range(-280, -390, -5)])
print("WEST2 (u 427.0 just outside ledge/ramp) v:", [(v, round(gz(427.5 if v > -346 else 425.5, v), 1)) for v in range(-300, -350, -4)])
print("NORTH (v -268.7) u:", [(u, round(gz(u, -268.7), 1)) for u in range(437, 492, 4)])
print("EAST  (u 480.3) v:", [(v, round(gz(480.3, v), 1)) for v in range(-300, -400, -6)])
print("EASTN (u 491.7) v:", [(v, round(gz(491.7, v), 1)) for v in range(-271, -298, -4)])
print("SOUTH (v -399.1) u:", [(u, round(gz(u, -399.1), 1)) for u in range(449, 480, 4)])
print("CONC S (v -384.5) u:", [(u, round(gz(u, -384.5), 1)) for u in range(427, 450, 3)])
print("NES (v -299) u:", [(u, round(gz(u, -299.1), 1)) for u in range(479, 491, 2)])
