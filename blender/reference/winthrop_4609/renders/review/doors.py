"""Read-only: bottom of door / glazed-door / vestibule faces vs DEM 0.6 m outward (grid G +4.96)."""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(4.96); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/winthrop_4609/ref.json"))["dem"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
for name in ["F_NBlockE_skin", "F_NBlockE_detail", "F_AnnexN_skin", "F_AnnexN_detail", "F_VestN_skin", "F_VestN_detail", "F_RecBack_skin", "F_RecBack_detail", "F_Entrance"]:
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.3 or p.area < 0.3: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        zb = min(q.z for q in pts); zt = max(q.z for q in pts)
        if zt - zb < 1.7 or zb < 3.5: continue
        c = sum(pts, Vector()) / len(pts)
        g = gz(c.x + n.x * 0.6, c.y + n.y * 0.6)
        u, v = G(c.x, c.y)
        print("OPEN", name, me.materials[p.material_index].name, round(u, 2), round(v, 2), "z", round(zb, 2), round(zt, 2), "dem_out", round(g, 2), "gap", round(zb - g, 2))
