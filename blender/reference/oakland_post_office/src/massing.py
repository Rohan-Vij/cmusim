# Oakland Post Office (USPS Oakland Station, 345-347 S Bouquet Street, Oakland) massing for CMU Sim.
# Not CMU (cmu:false).
# Re-runnable; rebuilds OAKLAND_POST_OFFICE > OAKLAND_POST_OFFICE_MASSING and saves the .blend:
#   blender -b blender/oakland_post_office.blend --python blender/reference/oakland_post_office/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar in blender/reference/oakland_post_office/ref.json
# (src/fit_edges.py, src/ne_scan.py, src/rect_stats.py, src/roof_blobs.py, src/uvmap.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid rotated +53.4 deg (CCW) from world (src/frame.py): x = u cos - v sin, y = u sin + v cos.
#       u runs NE (S Bouquet St -> Yarrow Way), v runs NW (truck lot / Bates St end -> Joncaire St end).
# Plan: a two-storey front block along S Bouquet St (10 m deep, roof 4.43, parapet 4.75) in front of a big one-storey
# (on Bouquet) work-room block whose roof is LOWER (1.18). The site falls ~12 m to Joncaire St / Yarrow Way, so the
# rear block stands ~10-16 m tall on its NW / NE sides (white-painted brick, garage door at the Joncaire tip).
# An open loading-dock canopy on steel posts (roof 2.03) covers the dock on the SE side over the truck lot.
import json
import math
import sys

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "oakland_post_office", "OAKLAND_POST_OFFICE", "OAKLAND_POST_OFFICE_MASSING"

TH = 53.4
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Bouquet St face: strip-roof min u per 2 m slice -813.71..-814.01 (fit_edges.py)
U_FRONT = -813.85
# step between the front block and the lower work-room roof: front deck max u -803.9..-804.1, work-room min u
# -803.2..-803.6 (the step wall between)
U_STEP = -803.80
# NW face (Joncaire side / 343 S Bouquet party wall): max v 177.4..177.9 on both roofs
V_NW = 177.75
# front block SE end wall: min v 150.0..150.4; work-room SE wall (behind the dock canopy): 150.96..151.3 for
# u <= -790.5, and ~150.0 for u -790.5..NE corner (0.5 m rows, uvmap.py)
V_FRONT_SE, V_MAIN_SE, U_MAIN_JOG, V_MAIN_SE2 = 150.10, 151.05, -790.50, 150.00


# NE face (Yarrow Way): last flat-roof cell per 0.5 m row (ne_scan.py) runs u -783.0 @ v151 .. -767.75 @ v173.5,
# du/dv = 0.68 (parallel to the canopy's NE edge and the OSM line). Trees overhang it, so only clear rows were used.
def u_ne(v):
    return -782.80 + 0.68 * (v - 151.0)


# Joncaire St tip (chamfer, garage door face): roof ends u -768.75 @ v175 .. -770.25 @ v177, du/dv = -0.75
def u_tip(v):
    return -768.75 - 0.75 * (v - 175.0)


V_TIP = round((-768.75 + 0.75 * 175.0 + 782.80 + 0.68 * 151.0) / (0.68 + 0.75), 2)  # NE x tip intersection
U_TIP = round(u_ne(V_TIP), 2)
U_TIP_NW = round(u_tip(V_NW), 2)

# heights (rect_stats.py, p50 / p90)
Z_FDECK, Z_FPAR, FPAR_W = 4.43, 4.75, 0.30     # front block deck 4.43; parapets 4.71-4.79 (Bouquet, NW, SE; none rear)
Z_MDECK, Z_MPAR, MPAR_W = 1.18, 1.52, 0.30     # work-room deck 1.18 (1.14-1.23); NW / NE parapet 1.37-1.60
Z_CAN, Z_CAN_SOFFIT = 2.03, 1.40               # canopy roof 2.03 (1.99-2.07); soffit ~4.3 m over the lot (-2.9)
# dock canopy (z 1.8-2.4 returns): SE edge v 142.56..142.85, W edge u -808.16..-808.41, NE edge
# u -794.6 @ v143 .. -789.9 @ v150 (du/dv 0.69)
V_CAN_SE, U_CAN_W = 142.65, -808.30


def u_can_ne(v):
    return -794.90 + 0.69 * (v - 142.65)


V = []


def add(name, ring, top, base="ground", mat="MAT_PaintedMasonry", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


UNIT = dict(mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
FRONT = dict(mat="MAT_Stucco", roofmat="MAT_RoofMembraneDark")
FCOPE = dict(mat="MAT_Stucco", roofmat="MAT_Stucco")
MCOPE = dict(mat="MAT_PaintedMasonry", roofmat="MAT_PaintedMasonry")

# ---- front block (S Bouquet St public face: two storeys, painted smooth render, lettering, lobby at SE end) ----
add("M_Front", rectG(U_FRONT, U_STEP, V_FRONT_SE, V_NW), Z_FDECK, **FRONT)
add("M_Front_ParapetSW", rectG(U_FRONT, U_FRONT + FPAR_W, V_FRONT_SE, V_NW), Z_FPAR, base=Z_FDECK, **FCOPE)
add("M_Front_ParapetNW", rectG(U_FRONT + FPAR_W, U_STEP, V_NW - FPAR_W, V_NW), Z_FPAR, base=Z_FDECK, **FCOPE)
add("M_Front_ParapetSE", rectG(U_FRONT + FPAR_W, U_STEP, V_FRONT_SE, V_FRONT_SE + FPAR_W), Z_FPAR, base=Z_FDECK,
    **FCOPE)
# rooftop units on the front deck (roof_blobs.py, 0.5 m cells): tops 5.33 / 6.15 / 6.20 / 5.20 / 5.40
for i, (u0, u1, v0, v1, zt) in enumerate([
        (-811.85, -810.35, 153.60, 154.60, 5.33),
        (-812.35, -809.85, 157.60, 159.10, 6.15),
        (-811.85, -810.35, 163.60, 166.10, 6.20),
        (-810.35, -809.35, 171.60, 172.60, 5.20),
        (-807.85, -804.85, 172.60, 175.10, 5.40)]):
    add(f"M_FrontUnit{i + 1}", rectG(u0, u1, v0, v1), zt, base=Z_FDECK, **UNIT)

# ---- work-room block (one storey on Bouquet St, 2-4 storeys down the slope; white-painted brick) ----
MAIN = [(U_STEP, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE2), (u_ne(V_MAIN_SE2), V_MAIN_SE2),
        (U_TIP, V_TIP), (U_TIP_NW, V_NW), (U_STEP, V_NW)]
add("M_Main", [G(u, v) for u, v in MAIN], Z_MDECK)
# parapets: NW (party wall / Joncaire lot side), NE (Yarrow Way) and the Joncaire tip; the SE (dock) edge has none
add("M_Main_ParapetNW", rectG(U_STEP, U_TIP_NW, V_NW - MPAR_W, V_NW), Z_MPAR, base=Z_MDECK, **MCOPE)


def strip_along(p, q, w):
    """inward strip of width w along edge p->q of the CCW ring (G coords)"""
    du, dv = q[0] - p[0], q[1] - p[1]
    L = math.hypot(du, dv)
    nu, nv = -dv / L * w, du / L * w      # left normal = inward for a CCW ring
    return [G(*p), G(*q), G(q[0] + nu, q[1] + nv), G(p[0] + nu, p[1] + nv)]


add("M_Main_ParapetNE", strip_along((u_ne(V_MAIN_SE2), V_MAIN_SE2), (U_TIP, V_TIP), MPAR_W), Z_MPAR, base=Z_MDECK,
    **MCOPE)
add("M_Main_ParapetTip", strip_along((U_TIP, V_TIP), (U_TIP_NW, V_NW - MPAR_W), MPAR_W), Z_MPAR, base=Z_MDECK,
    **MCOPE)
# rooftop unit on the work-room roof: u -794.1..-788.6, v 162.05..164.55, 2.1-2.7 (stepped; top 2.65)
add("M_MainUnit", rectG(-794.10, -788.60, 162.05, 164.55), 2.65, base=Z_MDECK, **UNIT)

# ---- loading-dock canopy (open, flat roof on steel posts over the truck lot; dock doors in the SE walls) ----
CAN = [(U_CAN_W, V_CAN_SE), (u_can_ne(V_CAN_SE), V_CAN_SE), (u_can_ne(V_MAIN_SE2), V_MAIN_SE2),
       (U_MAIN_JOG, V_MAIN_SE2), (U_MAIN_JOG, V_MAIN_SE), (U_STEP, V_MAIN_SE), (U_STEP, V_FRONT_SE),
       (U_CAN_W, V_FRONT_SE)]
add("M_Canopy", [G(u, v) for u, v in CAN], Z_CAN, base=Z_CAN_SOFFIT, mat="MAT_TrimDark", roofmat="MAT_RoofMembraneDark")
# posts (0.25 m steel) along the SE edge and the NE corner (Street View, Bates St Mar 2025: a row of posts on the
# lot side; exact spacing is the facade pass's call)
for i, u0 in enumerate([-807.90, -803.40, -798.90, -795.20]):
    add(f"M_CanopyPost{i + 1}", rectG(u0, u0 + 0.25, V_CAN_SE + 0.15, V_CAN_SE + 0.40), Z_CAN_SOFFIT, base=-3.30,
        mat="MAT_TrimDark", roofmat="MAT_TrimDark")
# post 5 (review defect 2): was at v 148, 0.25 m inside dock door 3's width (u -794.4..-791.4). Moved to the jog
# corner, 0.3 m in front of the work-room E wall (v 150.0) and 1 m clear of door 3: it still carries the canopy's NE
# edge near the wall.
add("M_CanopyPost5", rectG(-790.70, -790.45, 149.45, 149.70), Z_CAN_SOFFIT, base=-4.60,
    mat="MAT_TrimDark", roofmat="MAT_TrimDark")

# =====================================================================================================
# Build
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
    "MAT_Stucco": ((0.78, 0.77, 0.72, 1), 0.9, 0.0),            # front block: light grey-beige painted render (SV 2022/25)
    "MAT_PaintedMasonry": ((0.84, 0.83, 0.80, 1), 0.85, 0.0),   # work-room block: white-painted brick (Joncaire SV 2025)
    "MAT_RoofMembraneDark": ((0.30, 0.30, 0.31, 1), 0.85, 0.0), # dark grey flat roofs (Google 3D top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),        # rooftop units
    "MAT_TrimDark": ((0.20, 0.21, 0.22, 1), 0.6, 0.3),          # dock canopy fascia and posts (dark grey steel)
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


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


built = []
for vol in V:
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    rid = mats.index(vol["roofmat"])
    bm = bmesh.new()
    ring = list(vol["poly"])
    if signed_area(ring) < 0:
        ring = ring[::-1]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    ft.material_index = rid
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    me = bpy.data.meshes.new(vol["name"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for mname in mats:
        me.materials.append(bpy.data.materials[mname])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), round(z1, 2)))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TIP", U_TIP, V_TIP, "TIP_NW", U_TIP_NW)
print("TRIS", tris, "objects", len(coll.objects))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
