# ground (DEM) and DSM profile along the front stair line (u 1.15 / 2.0 / 2.85), v 19 -> 30; plain python
import json, math
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/forbes_5218/ref.json", encoding="utf-8"))
print(list(ref.keys()))
OX, OY, TH = 672.438, -317.176, -60.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda u, v: (OX + u * c - v * s, OY + u * s + v * c)
def grid(d):
    return lambda x, y: d["z"][min(max(int((y - d["y0"]) / d["cell"]), 0), d["ny"] - 1) * d["nx"] + min(max(int((x - d["x0"]) / d["cell"]), 0), d["nx"] - 1)]
dem = grid(ref["dem"]); print("cell", ref["dem"]["cell"])
dsm = grid(ref["dsm"]) if "dsm" in ref else None
v = 19.0
while v <= 31:
    row = [round(dem(*G(u, v)) - 20.45, 2) for u in (1.15, 2.0, 2.85)]
    if dsm: row += [round(dsm(*G(2.0, v)) - 20.45, 2)]
    print(round(v, 1), row)
    v += 0.5
