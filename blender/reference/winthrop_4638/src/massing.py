# 4638 Winthrop St. (CMU-owned three-family house, 1915; OSM way/543159706) massing for CMU Sim.
# Re-runnable; rebuilds WINTHROP_4638 > WINTHROP_4638_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_4638.blend \
#       --python blender/reference/winthrop_4638/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/winthrop_4638/ref.json with
# src/prof.py (writes src/_pts.npy in grid G), src/fit.py (edges, roof planes) and src/map.py (height maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = house grid: origin O = the OSM SW corner (-147.47, 86.06), rotated +5.85 deg (CCW):
#       x = OX + u cos - v sin,  y = OY + u sin + v cos.   +u = ENE (toward S Neville St), +v = NNW (Winthrop St).
#   h = Z - H0, H0 = -1.11 (ground median around the house; the DEM falls from +0.3 W to -2.0 E, front walk -0.6..-1.6).
# Building (Street View Nov 2024 from Winthrop St; Google top-down): grey-painted brick, three storeys in three parts:
#   - a two-storey FRONT section on Winthrop St with a dark flat roof falling 13 deg toward the street behind a white
#     bracketed cornice; it is wider than the house behind it (0.5 m W, 0.85 m E) and the E bay is a lower
#     shed-roofed side-entry vestibule (door + steps on the E face, "4638" plaque on the front at the E corner);
#   - the three-storey MAIN block set back 3.65 m behind it, red-brown low gable (27 deg) with the ridge along the
#     street, gable ends W and E, a chimney at each gable end on the ridge;
#   - a three-storey REAR section with a white flat roof (4 deg shed to the S), narrower than the main block
#     (SE notch u 7.6..10.25, v < 3.9).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "winthrop_4638", "WINTHROP_4638", "WINTHROP_4638_MASSING"

OX, OY, TH = -147.47, 86.06, 5.85
H0 = -1.11
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, h above H0) ----------------
# Main gable (fit.py, robust LSQ; inliers / median |res|):
#   front slope h = 12.626 - 0.0080u - 0.5197v (182, 0.015) 27.5 deg; back slope h = 6.297 - 0.0064u + 0.5066v
#   (120, 0.018) 26.9 deg -> ridge v 6.167, h 9.42 (ridge band returns p98 9.33).
#   Front eave p100 v 8.85-8.89 (h 8.03); the front-section roof runs in under it to v 8.4 -> front wall v 8.40.
#   Back eave over the SE notch p2 v 3.44 (h 8.04); the back slope meets the rear roof at v 3.89 -> back wall v 3.90.
#   W wall / rake p0 u -0.05 (no overhang on the W gable); E rake p98 u 10.19 / p100 10.31 -> E wall u 10.25.
MAIN = dict(u0=0.0, u1=10.25, v0=3.90, v1=8.40)
RAKE_W, RAKE_E = -0.05, 10.28
EAVE_F, EAVE_B = 8.86, 3.43
V_RIDGE = (12.626 - 6.297) / (0.5197 + 0.5066)


def hMF(v):
    return 12.626 - 0.5197 * v


def hMB(v):
    return 6.297 + 0.5066 * v


H_RIDGE = hMF(V_RIDGE)
# Ridge cap (review): ridge band returns p50 9.27 / max 9.32, so the plane intersection (9.42) is capped flat at 9.32.
H_CAP = 9.32
V_CAPB, V_CAPF = (H_CAP - 6.297) / 0.5066, (12.626 - H_CAP) / 0.5197

# Rear section (three storeys, flat roof): h = 7.966 - 0.0043u + 0.0773v (215, 0.013), 4.4 deg falling to the S.
#   S edge p0 -0.71 / p2 -0.55 (coping) -> wall v -0.55; W edge p0 -0.05 -> u 0.0; E edge p98 7.58 / p100 7.63 -> 7.60.
REAR = dict(u0=0.0, u1=7.60, v0=-0.55, v1=3.96)


def hR(v):
    return 7.966 + 0.0773 * v


# Front section (two storeys, flat roof falling to the street):
#   h = 7.917 - 0.0060u - 0.2423v (230, 0.034) over u 1.9..10; the W strip u -0.75..0 reads +0.17 (cornice lip).
#   Front eave p98 v 12.33-12.35 (W third p100 12.07); W eave p0 u -0.77; walls set 0.25-0.30 in from the eaves.
#   Review: 62 front-wall returns give the wall at v 11.83 (IQR 11.76-11.89) -> wall v 11.85 (0.5 m cornice overhang).
#   Review: the front roof's E end (u 9.45..10.25) is flat at h 5.11-5.28 like the vestibule -> the vestibule bay starts
#   at u 9.45 (U_VX) and the front section stops there.
U_VX = 9.45
FRONT = dict(u0=-0.50, u1=U_VX, v0=8.10, v1=11.85, eave_u0=-0.75, eave_v1=12.35)


def hFS(u, v):
    return 7.917 - 0.0060 * u - 0.2423 * v


# E side-entry vestibule: flat-in-v shed falling to the E: h 5.06-5.13 at u 10.3..10.9, 4.85-4.92 at u 11.0..11.4
#   (48 returns, v 8.05..12.22) -> h = 5.10 - 0.19 (u - 10.25); eave p100 u 11.42; wall u 11.10.
VEST = dict(u0=U_VX, u1=11.10, v0=8.05, v1=FRONT["v1"], eave_u1=11.42, eave_v1=12.25)
# E entry door (SV juFnj: deep shadowed side reveal under a plain lintel): a niche 0.30 m deep in the vestibule's E wall
# over v 9.85..10.75 from the door sill (h -0.30) to the lintel (h 1.75); facades.py puts the leaf at its back.
DOOR = dict(v0=9.85, v1=10.75, h0=-0.30, h1=1.75, depth=0.30)


def hV(u):
    return 5.10 - 0.19 * (u - 10.25)          # extended W to u 9.45: h 5.25 there (lidar 5.11-5.28)


# W-bay false front (review: lidar returns over u -0.8..3.0, v 11.5-12.1 at h 5.53-5.67, stopping at v 12.07-12.11; the
# WNW SV shows the raised cornice step at ~0.6 m, between the middle window and the W pair -> u 3.6). Painted masonry to
# h 5.55 with a white crown to 5.65 (front v 12.18). The front roof slab under it stops at v 12.10 (W third p100 12.07).
PARW = dict(u0=-0.77, u1=3.60, v0=11.45, v1=12.08, top=5.55, crown=5.65, crown_v1=12.18, slab_v1=12.10)


# Chimneys on the ridge at the gable ends (returns > 9.45):
#   W: u 0.49..0.84, v 5.74..6.47, top p90 10.65 / max 10.75.   E: u 9.46..10.29, v 5.65..6.65, top p90 10.06 / max 10.11.
CHIM_W = dict(u0=0.30, u1=0.95, v0=5.70, v1=6.50, top=10.70)
CHIM_E = dict(u0=9.40, u1=10.30, v0=5.62, v1=6.68, top=10.08)

# Not modelled here (NOTES.md): windows, doors, the cornices and brackets, the W cornice lip, the E entry steps,
# the W side fence / hood (u -0.9..-0.2, v 1.2..5.5, h 2.3..2.9) and the 3 returns behind the rear wall (h 5.6..6.0).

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


def ground_min(ring, buf=1.0):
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


def rect(u0, u1, v0, v1):
    return [G(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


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
    "MAT_PaintedMasonry": ((0.60, 0.62, 0.64, 1), 0.85, 0.0),    # blue-grey painted brick, all faces (Street View Nov 2024)
    "MAT_RoofShingleBrown": ((0.42, 0.26, 0.21, 1), 0.85, 0.0),  # red-brown low gable of the main block (Google top-down)
    "MAT_RoofMembraneLight": ((0.80, 0.80, 0.78, 1), 0.85, 0.0), # white membrane on the rear section (Google top-down)
    "MAT_RoofMembraneDark": ((0.30, 0.30, 0.31, 1), 0.85, 0.0),  # dark flat roof of the front section (Google top-down)
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),          # cornices / fascia (facade pass refines)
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


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None):
    """prism: closed polygon `poly` of (s, h) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v.  h above H0."""
    n = len(poly)

    def P(a, s, h):
        return (*G(a, s), Z(h)) if axis == "u" else (*G(s, a), Z(h))

    verts = [P(a0, s, h) for s, h in poly] + [P(a1, s, h) for s, h in poly]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [cap_mat, cap_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mats[k] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


def add_slab(name, poly_uv, bot, top, mats, top_mat=0, bot_mat=0, side_mat=0):
    """vertical prism over a convex (u, v) polygon, bottom and top given as planar functions h(u, v)."""
    n = len(poly_uv)
    verts = [(*G(u, v), Z(bot(u, v))) for u, v in poly_uv] + [(*G(u, v), Z(top(u, v))) for u, v in poly_uv]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [bot_mat, top_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def box_uv(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


z_ground = ground_min(rect(FRONT["u0"], VEST["u1"], REAR["v0"], FRONT["v1"]))
hb = z_ground - H0 - 0.4          # base 0.4 m under the lowest ground near the house

ROOF_T = 0.22                     # pitched roof slab thickness (vertical)
FLAT_T = 0.30                     # flat roof slab / cornice depth
WALL = ["MAT_PaintedMasonry"]

# --- main block walls: gable prism along u (W gable -> E gable), top just under the roof planes
M = MAIN
add_extrude("M_Main_Walls",
            [(M["v0"], hb), (M["v1"], hb), (M["v1"], hMF(M["v1"]) - ROOF_T - 0.02),
             (V_RIDGE, H_RIDGE - ROOF_T - 0.02), (M["v0"], hMB(M["v0"]) - ROOF_T - 0.02)],
            M["u0"], M["u1"], "u", WALL)

# --- main gable roof slab: back eave -> ridge -> front eave, W rake -> E rake.
#     Slots: 0 = shingle (top), 1 = trim (eave fascia, underside, rake ends)
_rp = [(EAVE_B, hMB(EAVE_B) - ROOF_T), (EAVE_B, hMB(EAVE_B)), (V_CAPB, H_CAP), (V_CAPF, H_CAP), (EAVE_F, hMF(EAVE_F)),
       (EAVE_F, hMF(EAVE_F) - ROOF_T), (V_RIDGE, H_RIDGE - ROOF_T)]
add_extrude("M_Main_Roof", _rp, RAKE_W, RAKE_E, "u", ["MAT_RoofShingleBrown", "MAT_TrimWhite"],
            cap_mat=1, side_mats=[1, 0, 0, 0, 1, 1, 1])

# --- chimneys on the ridge at both gable ends
for nm, K_ in (("M_Chimney_W", CHIM_W), ("M_Chimney_E", CHIM_E)):
    add_slab(nm, box_uv(K_["u0"], K_["u1"], K_["v0"], K_["v1"]),
             lambda u, v: H_RIDGE - 0.6, lambda u, v, t=K_["top"]: t, WALL)

# --- rear section: three storeys under a white flat roof falling 4 deg to the S
R_ = REAR
add_slab("M_Rear", box_uv(R_["u0"], R_["u1"], R_["v0"], R_["v1"]),
         lambda u, v: hb, lambda u, v: hR(v), WALL + ["MAT_RoofMembraneLight"], top_mat=1)

# --- front section: two-storey walls + flat roof slab (cornice overhang W and N) falling to the street
F_ = FRONT
add_slab("M_Front_Walls", box_uv(F_["u0"], F_["u1"], F_["v0"], F_["v1"]),
         lambda u, v: hb, lambda u, v: hFS(u, v) - FLAT_T - 0.02, WALL)
P_ = PARW
add_slab("M_Front_Roof_W", box_uv(F_["eave_u0"], P_["u1"], F_["v0"], P_["slab_v1"]),
         lambda u, v: hFS(u, v) - FLAT_T, hFS, ["MAT_RoofMembraneDark", "MAT_TrimWhite"],
         top_mat=0, bot_mat=1, side_mat=1)
add_slab("M_Front_Roof", box_uv(P_["u1"], F_["u1"], F_["v0"], F_["eave_v1"]),
         lambda u, v: hFS(u, v) - FLAT_T, hFS, ["MAT_RoofMembraneDark", "MAT_TrimWhite"],
         top_mat=0, bot_mat=1, side_mat=1)
# W-bay false front (painted) + white crown; bottom 0.05 under the roof plane
add_slab("M_Front_Parapet", box_uv(P_["u0"], P_["u1"], P_["v0"], P_["v1"]),
         lambda u, v: hFS(u, v) - 0.05, lambda u, v: P_["top"] + 0.01, WALL)
add_slab("M_Front_Parapet_Crown", box_uv(P_["u0"] - 0.02, P_["u1"] + 0.02, P_["v0"] - 0.02, P_["crown_v1"]),
         lambda u, v: P_["top"], lambda u, v: P_["crown"], ["MAT_TrimWhite"])

# --- E side-entry vestibule: walls + shed roof falling to the E (walls overlap the front section by 0.25 m; the roof
#     starts at the front section's E edge so it never pokes through the front roof near the street)
V_ = VEST
D_ = DOOR
_vt = lambda u, v: hV(u) - FLAT_T - 0.02
add_slab("M_Vestibule_Walls", box_uv(V_["u0"], V_["u1"], V_["v0"], D_["v0"]), lambda u, v: hb, _vt, WALL)
add_slab("M_Vestibule_Walls_N", box_uv(V_["u0"], V_["u1"], D_["v1"], V_["v1"]), lambda u, v: hb, _vt, WALL)
add_slab("M_Vestibule_Walls_Niche", box_uv(V_["u0"], V_["u1"] - D_["depth"], D_["v0"], D_["v1"]),
         lambda u, v: hb, _vt, WALL)
add_slab("M_Vestibule_Lintel", box_uv(V_["u1"] - D_["depth"], V_["u1"], D_["v0"], D_["v1"]),
         lambda u, v: D_["h1"], _vt, WALL)
add_slab("M_Vestibule_Roof", box_uv(V_["u0"], V_["eave_u1"], V_["v0"], V_["eave_v1"]),
         lambda u, v: hV(u) - FLAT_T, lambda u, v: hV(u), ["MAT_RoofMembraneDark", "MAT_TrimWhite"],
         top_mat=0, bot_mat=1, side_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "base h", round(hb, 2), "RIDGE v", round(V_RIDGE, 3), "z", round(Z(H_RIDGE), 2),
      "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
