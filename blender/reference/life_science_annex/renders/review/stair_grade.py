import json, math
TH = math.radians(43.35); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/life_science_annex/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = int(math.floor(fx)); j0 = int(math.floor(fy)); tx = fx - i0; ty = fy - j0
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
u = -424.0
while u <= -403.0:
    vs = [599.6 + 0.1 * k for k in range(21)]
    g = [gz(*W(u, v)) for v in vs]
    print(f"{u:8.2f} min {min(g):6.2f} max {max(g):6.2f} in {g[0]:6.2f} out {g[-1]:6.2f}")
    u += 0.2
