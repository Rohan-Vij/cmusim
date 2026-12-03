"""Read-only: low glass faces (doors / tall lobby glazing) vs the DEM in front, and AC/basement grille offsets.
    blender -b blender/fairfax_apartments.blend --python blender/reference/fairfax_apartments/renders/review/door_probe.py
"""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/fairfax_apartments/ref.json"))["dem"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
for o in bpy.data.collections["FAIRFAX_APARTMENTS"].all_objects:
    if o.type != "MESH": continue
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if "Glass" not in mn: continue
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        c = sum(pts, Vector()) / len(pts)
        g = gz(c.x + n.x * 0.8, c.y + n.y * 0.8)
        if zb - g < 0.6:
            u, v = G(c.x, c.y)
            print("LOWGLASS", o.name, "u", round(u, 2), "v", round(v, 2), "zb", round(zb, 2), "zt", round(zt, 2), "dem", round(g, 2), "gap", round(zb - g, 2), "w", round(max(G(q.x, q.y)[0] for q in pts) - min(G(q.x, q.y)[0] for q in pts), 2))
