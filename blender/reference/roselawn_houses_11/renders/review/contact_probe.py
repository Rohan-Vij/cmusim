"""Read-only probe for roselawn_houses_11: door thresholds vs the porch deck, porch-detail feet, stoop / step bottoms vs the DEM.
    blender -b blender/roselawn_houses_11.blend --python blender/reference/roselawn_houses_11/renders/review/contact_probe.py
"""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_11/ref.json"))["dem"]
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
# 1. up-facing faces at z 22.95..23.05 in F_E_skin and F_Porches (door sills vs deck)
for nm in ("F_E_skin", "F_Porches", "F_W_skin"):
    for p, n, pts, mat in faces(nm):
        if n.z > 0.99 and all(abs(q.z - 23.0) < 0.06 for q in pts):
            uv = [G(q.x, q.y) for q in pts]
            print("UP23", nm, mat, "u", round(min(a for a, b in uv), 2), round(max(a for a, b in uv), 2), "v", round(min(b for a, b in uv), 2), round(max(b for a, b in uv), 2), "z", round(pts[0].z, 3))
# 2. lowest points of F_Porch_detail / F_Porches components: report vertices below 22.6 with DEM
for nm in ("F_Porch_detail",):
    o = bpy.data.objects[nm]; M = o.matrix_world
    seen = set()
    for v in o.data.vertices:
        w = M @ v.co
        if w.z < 22.4:
            u, vv = G(w.x, w.y); k = (round(u, 1), round(vv, 1))
            if k in seen: continue
            seen.add(k); print("PDLOW", nm, k, round(w.z, 2), "dem", round(gz(w.x, w.y), 2))
# 3. step / stoop / foundation bottoms vs DEM in F_Porches: bottom faces (n.z < -0.99)
for p, n, pts, mat in faces("F_Porches"):
    if n.z < -0.99:
        cen = sum(pts, Vector()) / len(pts); u, v = G(cen.x, cen.y)
        g = min(gz(q.x, q.y) for q in pts); gx = max(gz(q.x, q.y) for q in pts)
        print("BOT", mat, "c", round(u, 2), round(v, 2), "z", round(cen.z, 2), "dem", round(g, 2), round(gx, 2), "gap", round(cen.z - g, 2))
# 4. stair treads: top faces of concrete in F_Porches not at 23.0, vs DEM at their centre
for p, n, pts, mat in faces("F_Porches"):
    if n.z > 0.99 and mat == "MAT_Concrete":
        cen = sum(pts, Vector()) / len(pts); u, v = G(cen.x, cen.y)
        print("TREAD", "c", round(u, 2), round(v, 2), "z", round(cen.z, 2), "dem", round(gz(cen.x, cen.y), 2), "rel", round(cen.z - gz(cen.x, cen.y), 2), "area", round(p.area, 2))
