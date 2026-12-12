"""Sample ref.json DEM/DSM along a G-frame (theta 43) grid: args u0 u1 v0 v1 step [dsm]"""
import json, math, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
r = json.load(open(R / "ref.json"))
key = "dsm" if len(sys.argv) > 6 else "dem"
d = r[key]
c, s = math.cos(math.radians(43)), math.sin(math.radians(43))
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
def at(u, v):
    x, y = u * c - v * s, u * s + v * c
    i, j = round((x - d["x0"]) / d["cell"]), round((y - d["y0"]) / d["cell"])
    return d["z"][j * d["nx"] + i] if 0 <= i < d["nx"] and 0 <= j < d["ny"] else float("nan")
us = [u0 + k * st for k in range(int((u1 - u0) / st) + 1)]
print(key, "u->", " ".join(f"{u:6.0f}" for u in us))
v = v1
while v >= v0 - 1e-6:
    print(f"v{v:6.1f}", " ".join(f"{at(u, v):6.1f}" for u in us))
    v -= st
