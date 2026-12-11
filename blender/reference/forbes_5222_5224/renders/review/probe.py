"""Read-only probes for the forbes_5222_5224 review (never saves)."""
import bpy, math, json, collections
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.95); C, S = math.cos(TH), math.sin(TH); OX, OY = 684.232, -334.442
d = json.load(open(ROOT + "/blender/reference/forbes_5222_5224/ref.json"))["dem"]
def G(x, y):
    x -= OX; y -= OY
    return (x * C + y * S, -x * S + y * C)
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
H0 = 20.61
print("DEM rear line u0.2..1.25:", [(v, round(gz(*W(0.6, v)) - H0, 2), round(gz(*W(1.25, v)) - H0, 2)) for v in (0.5, 2, 3.5, 5, 6.5, 8, 9.5)])
print("DEM front base u16.05:", [(v, round(gz(*W(16.05, v)) - H0, 2)) for v in (-0.1, 1, 2.5, 4, 5, 6.5, 8, 10.1)])
print("DEM SE gable v-0.1:", [(u, round(gz(*W(u, -0.1)) - H0, 2)) for u in (1.2, 4, 7, 10, 12.9, 14.5, 16)])
print("DEM NW gable v10.1:", [(u, round(gz(*W(u, 10.1)) - H0, 2)) for u in (1.2, 4, 7, 10, 12.9, 14.5, 16)])
print("DEM stair runs:", [(u, round(gz(*W(u, 1.8)) - H0, 2), round(gz(*W(u, 5.8)) - H0, 2)) for u in (16, 17, 18, 19, 20, 21, 22, 23)])
# per-material face boxes in G for chosen objects
def faces(oname, matsub=None, nz=None):
    o = bpy.data.objects[oname]; me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    out = []
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if matsub and matsub not in mn: continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]
        out.append((mn, tuple(round(c, 2) for c in n), round(min(a for a, b in g), 2), round(max(a for a, b in g), 2), round(min(b for a, b in g), 2), round(max(b for a, b in g), 2), round(min(q.z for q in pts) - H0, 2), round(max(q.z for q in pts) - H0, 2), round(p.area, 3)))
    return out
for on in ("F_Rear_skin",):
    for f in faces(on, "Concrete"): print("REARCONC", on, f)
for f in faces("F_Rear_detail"):
    if f[0] == "MAT_TrimWhite" and f[6] < 1.4 and f[8] > 0.05: print("REARDET_LOW", f)
# rear door openings: skin faces bottoms in the first floor
lows = collections.Counter()
for f in faces("F_Rear_skin", "Brick"):
    if f[1][2] > 0.9 and f[6] < 2.0: print("REAR_BRICK_UPFACE", f)
# downspouts: MetalDark? TrimWhite tall thin parts in F_Roof_detail
o = bpy.data.objects["F_Roof_detail"]
import bmesh
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
islands = []
seen = set()
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; isl = []
    while st:
        a = st.pop()
        if a.index in seen: continue
        seen.add(a.index); isl.append(a)
        for e in a.link_edges: st.append(e.other_vert(a))
    zs = [q.co.z for q in isl]; g = [G(q.co.x, q.co.y) for q in isl]
    if max(zs) - min(zs) > 2.0 and (max(a for a, b in g) - min(a for a, b in g)) < 0.4:
        cu = sum(a for a, b in g) / len(g); cv = sum(b for a, b in g) / len(g)
        print("DOWNSPOUT u %.2f v %.2f h %.2f..%.2f groundDEM %.2f" % (cu, cv, min(zs) - H0, max(zs) - H0, gz(*W(cu, cv)) - H0))
bm.free()
# sign
s = bpy.data.objects["SIGN_1"]; print("SIGN", dict(s.items()), faces("SIGN_1")[:2])
# Porch: landing and stair treads (+Z faces of F_Porch concrete)
tops = [f for f in faces("F_Porch", "Concrete") if f[1][2] > 0.9]
for f in sorted(tops, key=lambda t: (t[4], t[2]))[:80]: print("PTOP", f)
