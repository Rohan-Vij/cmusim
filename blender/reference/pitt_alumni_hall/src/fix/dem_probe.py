"""print DEM samples (plan G) around the Tennyson stair and the rear dock (plain python, reads ref.json)"""
import json, math, sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/pitt_alumni_hall/ref.json"))["dem"]
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(u, v):
    x, y = W(u, v)
    fi, fj = (x - d["x0"]) / d["cell"], (y - d["y0"]) / d["cell"]
    i0, j0 = int(math.floor(fi)), int(math.floor(fj)); a, b = fi - i0, fj - j0
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return z(i0, j0) * (1 - a) * (1 - b) + z(i0 + 1, j0) * a * (1 - b) + z(i0, j0 + 1) * (1 - a) * b + z(i0 + 1, j0 + 1) * a * b
print("TENNYSON rows v, cols u")
us = [-441.85 + 0.5 * k for k in range(17)]
print("      " + " ".join(f"{u:7.2f}" for u in us))
for v in [522.5 + 0.5 * k for k in range(22)]:
    print(f"{v:6.1f} " + " ".join(f"{gz(u, v):7.2f}" for u in us))
print("REAR rows v, cols u")
us = [-485.2 + 1.0 * k for k in range(26)]
print("      " + " ".join(f"{u:6.1f}" for u in us))
for v in [559.8 + 0.5 * k for k in range(18)]:
    print(f"{v:6.1f} " + " ".join(f"{gz(u, v):6.2f}" for u in us))
