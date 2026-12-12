"""Review probe for oakland_post_office (read-only, never saves). Door sills vs grade, frame/glass planes, canopy clearances.
    blender -b blender/oakland_post_office.blend --python blender/reference/oakland_post_office/renders/review/probe.py
"""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(53.4); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/oakland_post_office/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
def gu(u, v): return gz(*W(u, v))
print("DOCK grade under doors (v 151.3 .. 145)")
for uc in (-801.4, -797.15, -792.9):
    print(" door", uc, [(vv, round(gu(uc, vv), 2)) for vv in (151.3, 150.5, 149.5, 148, 146, 144)])
    for ue in (uc - 1.5, uc + 1.5):
        print("   jamb", ue, round(gu(ue, 151.3), 2), round(gu(ue, 150.3), 2))
print("TIP door grade (u out from -769)")
for k in range(6):
    uu = -769.2 + k * 0.5
    print("  ", uu, round(gu(uu, 175.6), 2))
print("SW doors grade")
for vv in (176.85, 175.2, 155.09, 151.96):
    print("  ", vv, [(uu, round(gu(uu, vv), 2)) for uu in (-813.6, -814.4, -815.35, -816.5)])
for on in ("F_SE_Dock_Doors", "F_SE_Dock_DoorDetail", "F_NW_Frames", "F_NW_Glass", "F_Tip_Doors", "F_SW_Doors"):
    o = bpy.data.objects[on]; me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    print("OBJ", on)
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        if abs(n.z) > 0.5: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]
        mat = me.materials[p.material_index].name
        if on in ("F_NW_Frames",) and abs(n.dot(Vector((-S, C, 0)))) < 0.9: continue
        print("  ", mat, "n_uv", tuple(round(c, 2) for c in G(n.x, n.y)), "u", round(min(a for a, b in g), 3), round(max(a for a, b in g), 3), "v", round(min(b for a, b in g), 3), round(max(b for a, b in g), 3), "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2))
