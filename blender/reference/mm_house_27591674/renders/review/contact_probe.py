"""Read-only probe for mm_house_27591674: stoop treads / landings / planters / E pad vs the DEM, door sills vs the landings.
    blender -b blender/mm_house_27591674.blend --python blender/reference/mm_house_27591674/renders/review/contact_probe.py
"""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.0); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/mm_house_27591674/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
def faces(name):
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        yield p, (R @ p.normal).normalized(), pts, me.materials[p.material_index].name
for nm in ("F_Entry",):
    for p, n, pts, mat in faces(nm):
        if n.z > 0.99:
            cen = sum(pts, Vector()) / len(pts); u, v = G(cen.x, cen.y)
            uv = [G(q.x, q.y) for q in pts]
            g = gz(cen.x, cen.y)
            print("TOP", mat, "u", round(min(a for a, b in uv), 2), round(max(a for a, b in uv), 2), "v", round(min(b for a, b in uv), 2), round(max(b for a, b in uv), 2), "z", round(cen.z, 2), "dem", round(g, 2), "rel", round(cen.z - g, 2))
# door / window sills: up-facing faces in skins and detail between 25.5 and 25.7
for nm in ("F_N_skin", "F_E_skin", "F_N_detail", "F_E_detail"):
    for p, n, pts, mat in faces(nm):
        if n.z > 0.99 and 25.4 < pts[0].z < 25.8:
            uv = [G(q.x, q.y) for q in pts]
            print("SILL", nm, mat, "u", round(min(a for a, b in uv), 2), round(max(a for a, b in uv), 2), "v", round(min(b for a, b in uv), 2), round(max(b for a, b in uv), 2), "z", round(pts[0].z, 3))
# DEM profile along each face, 0.6 m out, against the skin bottom
for side, pts in (("N", [(u, -604.7) for u in range(316, 331)]), ("S", [(u, -621.6) for u in range(316, 331)]),
                  ("E", [(331.4, v) for v in range(-620, -605)]), ("W", [(315.0, v) for v in range(-620, -605)])):
    print("DEM", side, " ".join(f"{a}:{gz(*W(a, b)):.2f}" if side in 'NS' else f"{b}:{gz(*W(a, b)):.2f}" for a, b in pts))
