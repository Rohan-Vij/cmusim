# Alumni House (CMU Alumni House, Forbes Ave at Morewood Pl / OSM way/27630034) massing for CMU Sim.
# Re-runnable; rebuilds ALUMNI_HOUSE > ALUMNI_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/alumni_house.blend \
#       --python blender/reference/alumni_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/alumni_house/ref.json with
# src/fit.py (roof planes), src/walls.py (wall-face returns), src/profile.py, src/zgrid.py and src/pick.py; see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -11.76 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along Forbes Ave (larger u = ENE), v away from it (larger v =
#       NNW, toward Morewood Pl's back lot). At -11.76 deg the OSM front and E edges are exactly axis-parallel, the
#       main gambrel residual drifts < 0.07 m along u and the wing gable residual < 0.03 m along v.
# Building: a 2 1/2-storey Colonial Revival house. Main block parallel to Forbes under a symmetric GAMBREL roof (ridge
# along u, three gabled wall dormers on the street slope, brick end chimneys), a rear wing of the SAME width under a
# lower plain GABLE (ridge along v) whose slopes run into the gambrel's back slope, one gabled dormer on the wing's E
# slope, three wing chimneys, a full-width flat-roofed front porch, and a one-storey low-hip addition on the N wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "alumni_house", "ALUMNI_HOUSE", "ALUMNI_HOUSE_MASSING"

TH = -11.76
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (src/walls.py, wall-face returns under the eaves): S face v 24.85 (peak 24.8-24.9, 90 returns at z 21.8-24.6
# above the porch roof); W u 281.85 (peak 281.7-282.0); E u 295.65 (peak 295.5-295.8); N gable wall v 40.2 (peak
# 40.0-40.3, 93 returns spread over u 282.3-295.3 at z 21.8-24.5). One rectangle 13.80 x 15.35 m: the rear wing is as
# wide as the main block (its eaves run on in line with the main rakes, Google top-down shows one straight W and E side).
WALL = dict(u0=281.85, u1=295.65, v0=24.85, v1=40.2)
Z_EAVE = 25.0          # flat top of the box cornice / spring line of every slope (DSM flat 24.9-25.05 on all eaves)

# Main gambrel (src/fit.py, 610 raw points on the street slope between the dormers and the W/E ends of the back
# slope, soft-l1): ridge v 30.035 z 31.106; upper slope 0.740 (36.5 deg) for 2.354 m each side of the ridge, lower
# slope 1.451 (55.4 deg); rms 0.087, median |r| 0.052. S-only and N-only fits agree to 0.08 m in v / 0.08 in z.
# The lower slopes reach z 25.0 at v 24.67 (S) and 35.40 (N). Rakes (DSM edge): W u 281.3, E 296.2 (0.55 overhang).
GAM = dict(vr=30.035, zr=31.106, a=0.740, d=2.354, b=1.451, u0=281.30, u1=296.20)
GAM["zb"] = GAM["zr"] - GAM["a"] * GAM["d"]                       # break line z 29.364
GAM["ve0"] = GAM["vr"] - GAM["d"] - (GAM["zb"] - Z_EAVE) / GAM["b"]  # S eave line v 24.674
GAM["ve1"] = GAM["vr"] + GAM["d"] + (GAM["zb"] - Z_EAVE) / GAM["b"]  # N eave line v 35.396

# Rear wing gable (src/fit.py, 1031 points on both slopes clear of chimneys / dormer): ridge u 288.943 z 30.642,
# W slope 0.806 (38.9 deg), E slope 0.828 (39.6 deg), rms 0.063. Its slopes reach z 25.0 at u 281.94 / 295.76, i.e. at
# the walls; the flat DSM strip at z 25.0 out to u 281.45 / 296.35 is the box cornice. N rake v 40.9 (DSM edge 40.75-41.0).
WING = dict(ur=288.943, zr=30.642, aW=0.806, aE=0.828, v1=40.9)

# Box cornice: flat top z 25.0, S edge v 24.25 (DSM flat 24.9-25.05 over v 24.2-24.7), W 281.4, E 296.3.
CORN = dict(u0=281.40, u1=296.30, v0=24.25, z0=24.55, vS1=25.55, vN0=34.40)   # vS1 / vN0: ends of the gambrel-end returns

T = 0.25                # roof slab thickness (vertical)

# Front (S) dormers, gabled, ridge along v; fronts in the wall plane (DSM: dormer tops start at v 24.80).
# src/zgrid.py 0.25 m grid: u 283.75-285.5, 287.75-289.6, 291.75-293.6; ridge 27.80-27.95, cheek eaves 27.1-27.3.
DORMERS_S = [284.70, 288.75, 292.80]   # centres; spacing 4.05 about the house axis u 288.75
DS = dict(w=1.85, v0=24.80, z_eave=27.15, z_ridge=27.88)
# Wing E dormer, gabled, ridge along u at v 37.18 (DSM 27.55-27.70 over v 36.5-37.75, edges 27.1-27.2 at 36.25 / 38.25);
# front at u 295.45 (last dormer returns 295.25-295.5).
DE = dict(u1=295.45, vc=37.18, w=1.95, z_eave=27.12, z_ridge=27.66)

# Chimneys (src/pick.py, points > 31 m / src/fit.py points > 0.35 m above the fitted roofs)
CHIMNEYS = [
    ("M_Chimney_W", 281.85, 282.75, 27.15, 28.80, 32.18),    # W gambrel end, flush with the wall; 33 pts at 31.9-32.2
    ("M_Chimney_E", 294.80, 295.65, 27.00, 28.40, 32.12),    # E gambrel end, flush; 38 pts at 32.0-32.2
    ("M_Chimney_WingW", 282.00, 283.25, 36.75, 38.45, 30.27),  # wing W slope at the eave; tops 30.1-30.3
    ("M_Chimney_Ridge", 287.75, 288.60, 38.30, 39.25, 31.08),  # small stack just W of the wing ridge; 30.9-31.1
    ("M_Chimney_WingE", 291.45, 293.05, 39.20, 40.25, 31.00),  # wing E slope against the N gable wall; 30.7-31.25
]

# Front porch: flat roof z 21.27 (548 points, p5 / p50 / p95 21.07 / 21.25 / 21.43); u 282.7-294.8 (symmetric about
# u 288.75), front edge v 21.0, the centre entrance bay u 287.15-290.35 reaches v 20.55. Columns / deck: facade pass.
PORCH = dict(u0=282.70, u1=294.80, v0=21.00, cu0=287.15, cu1=290.35, cv0=20.55, z0=20.92, z1=21.27)

# N addition: one storey, low hip. DSM eave edges u 280.2 / 288.8, N v 47.3; N wall returns peak v 46.7 (22 pts);
# roof: crown 21.6 at u 284.5 for v 40.2-43.1, falling 0.22 m/m to eaves at 20.65 on W, E and N.
ADD = dict(u0=280.2, u1=288.8, v1=47.3, uw0=280.7, uw1=288.3, vw1=46.7, z_eave=20.65, z_ridge=21.6, ur=284.5, vr1=43.1)
VENT = ("M_Addition_Vent", 287.95, 288.55, 43.90, 44.90, 22.70)   # box on the addition roof, DSM 22.6-22.7

# Not modelled (NOTES.md): the SW tree crown over the roof corner and porch (to z 30.6), shrubs / small trees along the
# W wall (z 20-23), the steel stair / landing cluster off the N wall's E end (u 289-295, v 41-46, z 20-24.6), the
# porch steps (z 18.3 at v 19.5-20.5), shrubs and a tree in the SE front yard, parked cars E and N.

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
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),     # walls + chimneys: tan / buff brick (Street View Nov 2024,
                                                              # street front); W and N read greyer in Google 3D: facade pass
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),          # gambrel + wing + dormer roofs: grey slate (Street View, 3D)
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),     # box cornice, porch roof: white painted trim
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),   # N addition low hip: dark grey (Google 3D)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # vent box on the addition roof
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return add_mesh(name, verts, faces, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_prism(name, sec, a0, a1, axis, mats, side_mats=None, cap_mat=0):
    """Extrude a convex section along an axis. axis 'u': sec = [(v, z)], extruded u a0..a1; axis 'v': sec = [(u, z)],
    extruded v a0..a1. End caps are single n-gons (pass a convex section)."""
    n = len(sec)
    if axis == "u":
        verts = [(*G(a0, q), z) for q, z in sec] + [(*G(a1, q), z) for q, z in sec]
    else:
        verts = [(*G(q, a0), z) for q, z in sec] + [(*G(q, a1), z) for q, z in sec]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    fm = [cap_mat, cap_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, n + i, n + j, j])
        fm.append(side_mats[i] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


def gam_z(v):
    """top surface of the main gambrel at v."""
    t = abs(v - GAM["vr"])
    return GAM["zr"] - GAM["a"] * t if t <= GAM["d"] else GAM["zb"] - GAM["b"] * (t - GAM["d"])


def wing_z(u):
    """top surface of the wing gable at u."""
    return WING["zr"] - (WING["aW"] * (WING["ur"] - u) if u <= WING["ur"] else WING["aE"] * (u - WING["ur"]))


Wl = WALL
z_ground = ground_min([G(u, v) for u, v in ((Wl["u0"], Wl["v0"]), (Wl["u1"], Wl["v0"]), (Wl["u1"], Wl["v1"]),
                                            (Wl["u0"], Wl["v1"]))]) - 1.0
z_ground_add = ground_min([G(u, v) for u, v in ((ADD["uw0"], Wl["v1"]), (ADD["uw1"], Wl["v1"]), (ADD["uw1"], ADD["vw1"]),
                                                (ADD["uw0"], ADD["vw1"]))]) - 1.0

# ---- walls: one box to the cornice line, then the two attic volumes (gable / gambrel end walls) under the roofs ----
add_box("M_Walls", Wl["u0"], Wl["u1"], Wl["v0"], Wl["v1"], z_ground, Z_EAVE, ["MAT_BuffBrick"])

# main attic: gambrel section under the roof (top - T + 0.05), between the S wall and the gambrel's N eave line
zb = Z_EAVE - 0.05
under_g = lambda v: max(gam_z(v) - T + 0.05, zb + 0.01)  # noqa: E731
vN = GAM["ve1"] - 0.25
secA = [(Wl["v0"], zb), (vN, zb), (vN, under_g(vN)), (GAM["vr"] + GAM["d"], under_g(GAM["vr"] + GAM["d"])),
        (GAM["vr"], under_g(GAM["vr"])), (GAM["vr"] - GAM["d"], under_g(GAM["vr"] - GAM["d"])), (Wl["v0"], under_g(Wl["v0"]))]
add_prism("M_Attic_Main", secA, Wl["u0"], Wl["u1"], "u", ["MAT_BuffBrick"])

# wing attic: gable section, from inside the main attic (v 30.0) to the N gable wall
under_w = lambda u: max(wing_z(u) - T + 0.05, zb + 0.01)  # noqa: E731
secW = [(Wl["u0"], zb), (Wl["u1"], zb), (Wl["u1"], under_w(Wl["u1"])), (WING["ur"], under_w(WING["ur"])),
        (Wl["u0"], under_w(Wl["u0"]))]
add_prism("M_Attic_Wing", secW, GAM["vr"], Wl["v1"], "v", ["MAT_BuffBrick"])

# ---- box cornice (S, W and E eaves; the N wall is a gable) ----
# (facade pass) Street View Nov 2020 from Morewood Pl: on the gambrel ends the cornice is only a ~0.7 m RETURN at the S
# corner and runs on from v ~34.4 (where the N lower slope meets the eave) along the wing; between them the brick end wall
# rises to the gambrel rake. So: one S strip (front + both S returns) and two side strips (N returns + wing eaves). The
# lidar only sees the rake overhang above the dropped part, so the fit is unchanged.
add_box("M_Cornice", CORN["u0"], CORN["u1"], CORN["v0"], CORN["vS1"], CORN["z0"], Z_EAVE, ["MAT_WhitePanel"])
add_box("M_Cornice_W", CORN["u0"], Wl["u0"] + 0.15, CORN["vN0"], Wl["v1"], CORN["z0"], Z_EAVE, ["MAT_WhitePanel"])
add_box("M_Cornice_E", Wl["u1"] - 0.15, CORN["u1"], CORN["vN0"], Wl["v1"], CORN["z0"], Z_EAVE, ["MAT_WhitePanel"])

# ---- main gambrel roof: four convex slab segments (S lower, S upper, N upper, N lower), rake to rake ----
vr, d = GAM["vr"], GAM["d"]
pts = [GAM["ve0"], vr - d, vr, vr + d, GAM["ve1"]]
for k, nm in enumerate(("M_Roof_Main_S_Lower", "M_Roof_Main_S_Upper", "M_Roof_Main_N_Upper", "M_Roof_Main_N_Lower")):
    a, b = pts[k], pts[k + 1]
    sec = [(a, gam_z(a) - T), (b, gam_z(b) - T), (b, gam_z(b)), (a, gam_z(a))]
    add_prism(nm, sec, GAM["u0"], GAM["u1"], "u", ["MAT_Slate"])

# ---- wing gable roof: two slab halves from the walls (z 25.0) to the ridge, v from inside the gambrel to the N rake ----
uW, uE = WING["ur"] - (WING["zr"] - Z_EAVE) / WING["aW"], WING["ur"] + (WING["zr"] - Z_EAVE) / WING["aE"]
# (facade pass) the E slope's spring line (u 295.757) lies 0.107 outside the E wall: under the gambrel (v < 35.4) that edge
# poked through the E end wall's brick skin (0.10 proud). Stop the slab at the wall; outside it is the box cornice (25.0).
uE = min(uE, Wl["u1"])
v_in = vr + 0.2          # starts under the gambrel's N upper slope (the wing ridge 30.64 meets it at v 30.55)
for nm, a, b in (("M_Roof_Wing_W", uW, WING["ur"]), ("M_Roof_Wing_E", WING["ur"], uE)):
    sec = [(a, wing_z(a) - T), (b, wing_z(b) - T), (b, wing_z(b)), (a, wing_z(a))]
    add_prism(nm, sec, v_in, WING["v1"], "v", ["MAT_Slate"])

# ---- dormers: closed pentagonal prisms (cheek walls + gable roof), buried into the slope behind. (facade pass) White
# painted fronts and cheeks (Street View Nov 2024 from Forbes), so the prism walls are MAT_WhitePanel ----
for k, uc in enumerate(DORMERS_S):
    h = DS["w"] / 2
    sec = [(uc - h, Z_EAVE - 0.05), (uc + h, Z_EAVE - 0.05), (uc + h, DS["z_eave"]), (uc, DS["z_ridge"]), (uc - h, DS["z_eave"])]
    v_back = GAM["vr"] - GAM["d"] - (GAM["zb"] - DS["z_ridge"]) / GAM["b"] + 0.4
    add_prism(f"M_Dormer_S{k + 1}", sec, DS["v0"], v_back, "v", ["MAT_WhitePanel", "MAT_Slate"], side_mats=[0, 0, 1, 1, 0], cap_mat=0)
h = DE["w"] / 2
secE = [(DE["vc"] - h, Z_EAVE - 0.05), (DE["vc"] + h, Z_EAVE - 0.05), (DE["vc"] + h, DE["z_eave"]), (DE["vc"], DE["z_ridge"]),
        (DE["vc"] - h, DE["z_eave"])]
u_back = WING["ur"] + (WING["zr"] - DE["z_ridge"]) / WING["aE"] - 0.4
add_prism("M_Dormer_E", secE, u_back, DE["u1"], "u", ["MAT_WhitePanel", "MAT_Slate"], side_mats=[0, 0, 1, 1, 0], cap_mat=0)

# ---- chimneys ----
for nm, u0, u1, v0, v1, ztop in CHIMNEYS:
    add_box(nm, u0, u1, v0, v1, Z_EAVE - 0.3, ztop, ["MAT_BuffBrick"])

# ---- front porch roof slab (open porch: columns, deck and steps are the facade pass's) ----
P_ = PORCH
# (export pass, review defect 2) Google 3D shows dark roofing on top with a white edge: +Z faces MAT_RoofShingle, the
# fascia sides and soffit stay MAT_WhitePanel.
add_box("M_Porch_Roof", P_["u0"], P_["u1"], P_["v0"], Wl["v0"] + 0.05, P_["z0"], P_["z1"],
        ["MAT_WhitePanel", "MAT_RoofShingle"], top_mat=1)
add_box("M_Porch_Roof_Centre", P_["cu0"], P_["cu1"], P_["cv0"], P_["v0"] + 0.05, P_["z0"], P_["z1"],
        ["MAT_WhitePanel", "MAT_RoofShingle"], top_mat=1)

# ---- N addition: walls + low hip roof (closed solid: base at the eave - 0.2, ridge against the house wall) ----
add_box("M_Addition_Walls", ADD["uw0"], ADD["uw1"], Wl["v1"] - 0.05, ADD["vw1"], z_ground_add, ADD["z_eave"], ["MAT_BuffBrick"])
zr0 = ADD["z_eave"] - 0.2
va = Wl["v1"] - 0.05
rv = [(ADD["u0"], va, zr0), (ADD["u1"], va, zr0), (ADD["u1"], ADD["v1"], zr0), (ADD["u0"], ADD["v1"], zr0),
      (ADD["u0"], va, ADD["z_eave"]), (ADD["u1"], va, ADD["z_eave"]), (ADD["u1"], ADD["v1"], ADD["z_eave"]),
      (ADD["u0"], ADD["v1"], ADD["z_eave"]), (ADD["ur"], va, ADD["z_ridge"]), (ADD["ur"], ADD["vr1"], ADD["z_ridge"])]
rverts = [(*G(u, v), z) for u, v, z in rv]
rfaces = [[0, 3, 2, 1],              # bottom
          [0, 1, 5, 8, 4],           # S (against the house wall)
          [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],   # eave fascias
          [5, 6, 9, 8],              # E slope
          [6, 7, 9],                 # N hip
          [7, 4, 8, 9]]              # W slope
add_mesh("M_Addition_Roof", rverts, rfaces, ["MAT_RoofShingle", "MAT_WhitePanel"], [1, 1, 1, 1, 1, 0, 0, 0])
add_box(VENT[0], VENT[1], VENT[2], VENT[3], VENT[4], ADD["z_eave"], VENT[5], ["MAT_MetalPanel"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_GROUND_ADD", round(z_ground_add, 2), "GAMBREL eaves v", round(GAM["ve0"], 3),
      round(GAM["ve1"], 3), "break z", round(GAM["zb"], 3), "WING spring u", round(uW, 3), round(uE, 3), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
