# DEM (bilinear) along each wall 0.6 m outside it, h = Z - 6.60
import json, math
ref = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/ref.json"))
D = ref["dem"]
OX, OY, TH = -245.064, 131.335, math.radians(4.96)
c, s = math.cos(TH), math.sin(TH)
G = lambda u, v: (OX + u * c - v * s, OY + u * s + v * c)
def dz(x, y):
    nx, x0, y0, cc, z = D["nx"], D["x0"], D["y0"], D["cell"], D["z"]
    fx, fy = (x - x0) / cc, (y - y0) / cc
    i, j = int(fx), int(fy); tx, ty = fx - i, fy - j
    a, b, c2, d = z[j*nx+i], z[j*nx+i+1], z[(j+1)*nx+i], z[(j+1)*nx+i+1]
    return (a*(1-tx)+b*tx)*(1-ty)+(c2*(1-tx)+d*tx)*ty
walls = {"N front v15.4": [(u, 16.0) for u in (1, 3, 5, 7, 8.5, 9.5)], "stoop foot v17.7": [(u, 17.8) for u in (7.6, 8.5, 9.3)],
         "E main u9.85": [(10.45, v) for v in (5, 8, 11, 14.5)], "E rear u9.75": [(10.35, v) for v in (0, 2, 4)],
         "S rear v-0.3": [(u, -0.9) for u in (-0.5, 1.5, 4, 6.2, 8.5, 9.5)], "W main u0.98": [(0.4, v) for v in (5, 7, 9, 11, 13, 15)],
         "W porch u-0.7": [(-1.3, v) for v in (0, 2.5, 5, 6.5)]}
for k, pts in walls.items():
    print(f"{k:18s}", [round(dz(*G(u, v)) - 6.60, 2) for u, v in pts])
