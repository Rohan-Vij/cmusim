"""Lowest vertices vs DEM for the objects whose foot may float (review, read-only).
    blender -b blender/filmore_4631_4633.blend --python blender/reference/filmore_4631_4633/renders/review/ground_probe.py"""
import bpy, math, json
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(6.08); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/filmore_4631_4633/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
for name in ("F_W_N_detail", "F_E_N_detail", "F_Entry_detail", "F_Entry", "F_W_Garage_skin", "F_E_Garage_skin", "F_W_Garage_detail", "F_E_Garage_detail"):
    o = bpy.data.objects[name]; M = o.matrix_world
    seen = {}
    for v in o.data.vertices:
        p = M @ v.co
        u, vv = p.x * C + p.y * S, -p.x * S + p.y * C
        g = gz(p.x, p.y)
        k = (round(u, 1), round(vv, 1))
        # vertices that are the local foot (no other vertex of the object within 0.15 m below in plan)
        if k not in seen or p.z < seen[k][0]: seen[k] = (p.z, g)
    feet = sorted(((z - g, k, z, g) for k, (z, g) in seen.items()), key=lambda t: -t[0])
    lows = [f for f in feet if f[2] - f[3] < 0.8]
    fl = [f for f in lows if f[0] > 0.02]
    print(name, "plan points", len(seen), "feet above DEM by >2 cm (within 0.8 m of grade):", len(fl))
    for f in fl[:8]: print("   gap", round(f[0], 2), "uv", f[1], "z", round(f[2], 2), "dem", round(f[3], 2))
