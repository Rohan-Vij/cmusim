# Greek Quad house OSM way/27630032 (Phi Delta Theta per the Google pin; 1057 Morewood Pl / 1063 Morewood Ave, CMU)
# massing for CMU Sim. Re-runnable; rebuilds GREEK_HOUSE_27630032 > GREEK_HOUSE_27630032_MASSING, runs the lidar check
# and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630032.blend \
#       --python blender/reference/greek_house_27630032/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/look.py (max-z grids),
# src/edge2.py / edges.py (outermost roof points + wall returns), src/band.py (roof under tree canopy) and
# src/blobs.py (raised parts); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -24.0 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the house (larger u = ESE, toward Morewood Pl's E arm),
#       v across it (larger v = NNE, toward the service drive of Morewood Pl; smaller v = SSW, the Greek Quad lawn).
# Building: a late-1960s / 1970s red-brick chapter house on the N edge of the Greek Quad, stepping up the slope from
# Morewood Ave (W) to Morewood Pl (E). A W block with a flat roof at 24.6 (two shed-roofed clerestory volumes on it and
# a SW wing reaching toward the Quad), a one-storey annex on its W (Morewood Ave) end, and a taller E block (flat roof
# 27.25, thin parapet) with five projecting brick bays that rise ~0.9 m above its roof, a rooftop unit, a two-storey
# annex at its NW corner (service yard, dumpsters) and a tall brick chimney stack against its W wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630032", "GREEK_HOUSE_27630032", "GREEK_HOUSE_27630032_MASSING"

TH = -24.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# W block (flat roof 24.6: thousands of points 24.55-24.65, also under the tree canopy, band.py 24.3-25.0):
#   SW wing W wall u 229.10 (roof edge 229.0, wall returns 229.1-229.2); S wall v 193.80 for u 229.1-235.9 (roof points
#   under the trees end at v 193.7-194.0), v 195.70 for u 235.9-240.65 (24.8 edge cells at v 195.5-196, nothing below);
#   E wall of the wing u 240.65 (25.4 strip ends 240.6-240.75, wall returns 240.1-240.5).
#   S face of the middle part v 203.20 (u 240.65-250.4; open ground under the trees S of it, no roof points).
#   W wall u 228.60 for v 203.0-211.2 (the W shed's high eave, 27.3 at u 228.5), u 230.00 for v 211.2-215.0
#   (24.7 starts at u 230.0; 18.4-19.3 annex roof W of it).
#   N wall v 215.00 (roof 24.5-24.6 to v 215.3, wall-return peak 215.1-215.2; 214.5 at u 249-250).
#   E: meets the E block's W wall u 250.40.
# E block (flat roof 27.2-27.3, edge cells 27.4-27.5 = thin parapet):
#   W wall u 250.40 (roof edge median 250.40, returns 250.1-250.4) for v 207.2-214.6, then u 252.60 for v 214.6-219.4
#   (edge 252.71, returns 252.3-252.6). S wall v 207.20 (edge medians 206.9-207.1, 27.4 rim cells to 207.5) for
#   u 250.4-268.0; v 210.00 for u 268.0-275.1 (edge median 209.99, returns 209.9-210.0). E wall u 275.10 for v 210-215.3
#   (edge 275.08, returns 274.9-275.0), u 276.70 for v 215.3-221.9 (edge 276.9, returns 276.2-276.7).
#   N wall v 221.90 for u 266.0-276.7 (edge 221.9-222.0, returns 221.9), v 223.10 for u 259.6-266.0 (edge 223.07,
#   returns 223.0-223.1), v 219.40 for u 252.6-259.6 (edge 219.1-219.2 outside the bay, returns 219.9-220.2 = bay).
W_PLAN = [  # counter-clockwise (u, v)
    (229.10, 193.80), (235.90, 193.80), (235.90, 195.70), (240.65, 195.70), (240.65, 203.20), (250.40, 203.20),
    (250.40, 214.60), (250.40, 215.00), (230.00, 215.00), (230.00, 211.20), (228.60, 211.20), (228.60, 203.00),
    (229.10, 203.00),
]
E_PLAN = [
    (250.40, 207.20), (268.00, 207.20), (268.00, 210.00), (275.10, 210.00), (275.10, 215.30), (276.70, 215.30),
    (276.70, 221.90), (266.00, 221.90), (266.00, 223.10), (259.60, 223.10), (259.60, 219.40), (252.60, 219.40),
    (252.60, 214.60), (250.40, 214.60),
]
Z_W = 24.60        # W block membrane
Z_E = 27.25        # E block membrane
Z_EPAR = 27.48     # E block parapet / coping (edge cells 27.4-27.5)
PAR_W = 0.30

# Shed-roofed clerestory volumes on the W block (top planes fitted to the 0.5 m max-z grid):
#   W shed u 228.6-234.5, v 203.0-211.2: 27.30 at u 228.6 falling to 25.55 at u 234.5 (rows v 203.5-211: 27.3, 27.1,
#   26.9, 26.7, 26.6, 26.4, 26.2, 26.0, 25.9, 25.7, 25.5 per 0.5 m).
#   S shed u 242.6-250.4, v 203.2-209.8: 27.45 at v 203.2 falling to 25.50 at v 209.8 (1 m rows 27.4, 27.3, 27.0, 26.6,
#   26.2, 25.9, 25.5).
SHEDS = [("M_Shed_W", 228.60, 234.50, 203.00, 211.20, "u", 27.30, 25.55),
         ("M_Shed_S", 242.60, 250.40, 203.20, 209.80, "v", 27.45, 25.50)]

# Projecting brick bays of the E block, ground to 28.13 (blobs.py 27.75-29: med 28.12-28.15, std <= 0.11),
# each overlapping the wall by 0.2 m:   (name, u0, u1, v0, v1)
BAYS = [("M_Bay_S1", 254.60, 258.40, 206.00, 207.40),
        ("M_Bay_S2", 261.80, 265.60, 206.00, 207.40),
        ("M_Bay_S3", 269.20, 273.10, 208.75, 210.20),
        ("M_Bay_N1", 254.60, 258.50, 219.20, 220.50),
        ("M_Bay_N2", 269.00, 273.10, 221.70, 223.00)]
Z_BAY = 28.13

# Roof boxes (name, u0, u1, v0, v1, z0, top)
ROOFBOX = [
    ("M_RTU", 260.50, 261.50, 213.50, 217.25, Z_E - 0.05, 28.45),          # 28.35-28.53, a long narrow unit / hatch
    ("M_Curb_E", 239.40, 240.65, 195.70, 205.25, Z_W - 0.05, 25.45),       # raised strip along the wing's E edge 25.38-25.51
    ("M_Curb_W", 229.10, 230.70, 199.25, 201.50, Z_W - 0.05, 25.45),       # box on the wing's W edge 25.28-25.49
    ("M_Curb_N", 245.00, 248.80, 213.75, 215.00, Z_W - 0.05, 25.47),       # box at the N edge 25.37-25.49
    ("M_Vent_1", 236.00, 237.10, 204.50, 208.20, Z_W - 0.05, 25.86),       # rooftop unit 25.7-25.9 over v 204.6-208.1 (review fix 2)
]
# Chimney stack against the E block's W wall (N of the W block): 29.01-29.19, std 0.03-0.07
CHIMNEY = ("M_Chimney", 250.50, 252.70, 217.00, 219.75, 29.15)

# Low annexes:
#   NW annex (two storeys, service yard): u 252.6-259.6, v 219.4-223.5, roof 21.85 (p10 21.4, med 21.85), parapet 22.65
#   on its W and N edges; N extension u 252.4-257.6, v 223.5-226.9 whose roof falls 22.2 -> 21.2 to the N.
#   W annex (Morewood Ave end, one tall storey): u 226.0-228.6, v 203.0-211.2 roof 19.2 with a 20.0 rim on the W;
#   u 226.0-230.0, v 211.2-218.0 roof rising 18.4 (W) -> 19.3 (E).
ANNEX = [("M_Annex_NW", 252.60, 259.60, 219.40, 223.50, None, 21.85, 21.85),
         ("M_Annex_NWx", 252.40, 257.60, 223.50, 226.90, "v", 22.20, 21.20),
         ("M_Annex_W1", 226.00, 228.60, 203.00, 211.20, None, 19.25, 19.25),
         ("M_Annex_W2", 226.00, 230.00, 211.20, 218.00, "u", 18.40, 19.30)]

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # red-brown face brick everywhere (Street View Nov 2020 /
                                                              # Apr 2023); shared name
    "MAT_RoofMembrane": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roofs: light grey membrane (Google top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop unit, coping, curbs, sheds' metal roofs
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0, slope=None, za=None, zb=None):
    """Box over a G rectangle. slope 'u' / 'v': the top falls linearly from za (at u0 / v0) to zb (at u1 / v1)."""
    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))

    def ztop(u, v):
        if slope == "u":
            return za + (zb - za) * (u - u0) / (u1 - u0)
        if slope == "v":
            return za + (zb - za) * (v - v0) / (v1 - v0)
        return z1
    verts = [(*G(u, v), z0) for u, v in corners] + [(*G(u, v), ztop(u, v)) for u, v in corners]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return add_mesh(name, verts, faces, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_poly_prism(name, ring, z0, z1, mats, top_mat=0, side_mat=0):
    """Closed prism over a (possibly concave) ring of (u, v), ring counter-clockwise."""
    n = len(ring)
    verts = [(*G(u, v), z0) for u, v in ring] + [(*G(u, v), z1) for u, v in ring]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [side_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def parapet_ring(prefix, plan, z0, z1, w, skip=lambda ua, va, ub, vb: False):
    """One box per outline edge, w inside the wall line (CCW ring: interior on the left)."""
    k = 0
    n = len(plan)
    for i in range(n):
        (ua, va), (ub, vb) = plan[i], plan[(i + 1) % n]
        if skip(ua, va, ub, vb):
            continue
        if abs(va - vb) < 1e-6:
            d = 1 if ub > ua else -1
            u0, u1 = min(ua, ub), max(ua, ub)
            v0, v1 = (va, va + w) if d > 0 else (va - w, va)
        else:
            d = 1 if vb > va else -1
            v0, v1 = min(va, vb), max(va, vb)
            u0, u1 = (ua - w, ua) if d > 0 else (ua, ua + w)
        if (u1 - u0) < 0.05 or (v1 - v0) < 0.05:
            continue
        k += 1
        add_box(f"{prefix}_{k:02d}", u0, u1, v0, v1, z0, z1, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)


z_ground = ground_min([G(u, v) for u, v in W_PLAN + E_PLAN]) - 1.0

# ---- main volumes (slot 0 brick sides, slot 1 membrane top) ----
add_poly_prism("M_Block_W", W_PLAN, z_ground, Z_W, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_poly_prism("M_Block_E", E_PLAN, z_ground, Z_E, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
# E block parapet, except along the W wall where the W block / its sheds abut (u 250.4) - kept: it is above Z_W
parapet_ring("M_Parapet_E", E_PLAN, Z_E - 0.05, Z_EPAR, PAR_W)

# ---- shed clerestories on the W block (brick sides, metal sloped tops) ----
for nm, u0, u1, v0, v1, ax, za, zb in SHEDS:
    add_box(nm, u0, u1, v0, v1, Z_W - 0.05, max(za, zb), ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1,
            slope=ax, za=za, zb=zb)

# ---- projecting bays ----
for nm, u0, u1, v0, v1 in BAYS:
    add_box(nm, u0, u1, v0, v1, z_ground, Z_BAY, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- roof boxes ----
for nm, u0, u1, v0, v1, z0, z1 in ROOFBOX:
    add_box(nm, u0, u1, v0, v1, z0, z1, ["MAT_MetalPanel"])

# ---- chimney ----
add_box(CHIMNEY[0], CHIMNEY[1], CHIMNEY[2], CHIMNEY[3], CHIMNEY[4], z_ground, CHIMNEY[5],
        ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- annexes ----
for nm, u0, u1, v0, v1, ax, za, zb in ANNEX:
    add_box(nm, u0, u1, v0, v1, z_ground, max(za, zb), ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1,
            slope=ax, za=za, zb=zb)
# NW annex parapet on its W and N edges (22.6-22.7 cells along u 252.6 and v 223.3-223.5)
add_box("M_AnnexPar_W", 252.60, 252.90, 219.40, 223.50, 21.80, 22.65, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)
add_box("M_AnnexPar_N", 252.60, 259.60, 223.20, 223.50, 21.80, 22.65, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)
# W annex rim on the W edge (20.0 cells at u 226.0-226.5, v 203.5-211)
add_box("M_AnnexPar_W1", 226.00, 226.40, 203.00, 211.20, 19.20, 20.00, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
