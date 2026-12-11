# 4618 Henry St. (CMU offices; OSM way/543159705) massing for CMU Sim.
# Re-runnable; rebuilds HENRY_4618 > HENRY_4618_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4618.blend \
#       --python blender/reference/henry_4618/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/henry_4618/ref.json with
# src/prof.py (writes src/_pts.npy in grid G), src/fit.py (roof planes), src/map.py / src/prof2.py (height maps,
# profiles); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = house grid: origin O = the OSM SW corner (-212.818, 131.278), rotated +5.28 deg (CCW):
#       x = OX + u cos - v sin,  y = OY + u sin + v cos.   +u = ENE (toward 4620 Henry St), +v = NNW (Henry St).
#   h = Z - H0, H0 = 6.40 (ground median around the house; the DEM is 6.1..6.9 here).
# Building (Street View Nov 2024 from Henry St, Nov 2020 from the Zebina Way lot; Google 3D / top-down): a
#   two-and-a-half-storey painted-brick (tan) rowhouse-type house, front gable roof ridge parallel to Henry St
#   (~25 deg, grey shingle), a small shed dormer on the front slope, one brick chimney on the front slope at the
#   W wall. On the back slope a flat-roofed third-floor addition (full width except a 0.8 m strip at the W gable).
#   A two-storey rear ell (gable along the depth, ridge off-centre) and a one-storey lean-to W of the ell
#   (roof deck with a solid parapet). The E side is a party wall against the taller flat-roofed 4620 Henry St
#   block (way/543159694, parapet from u 6.95; not part of this hero). OSM's outline is ~0.6 m too far E and
#   ~1 m too narrow: the lidar walls are u -0.50..6.88.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "henry_4618", "HENRY_4618", "HENRY_4618_MASSING"

OX, OY, TH = -212.818, 131.278, 5.28
H0 = 6.40
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, h above H0) ----------------
# Main gable (fit.py, robust LSQ; inliers / median |res|):
#   front slope  h = 14.671 - 0.0004u - 0.4722v  (232, 0.019)  25.3 deg
#   back slope   h =  4.272 + 0.0716u + 0.4819v  (33, 0.021, only the W strip u < 0.15 is exposed) 25.7 deg
#   ridge v 10.90, h 9.52.  Front eave (p98 of the slope returns) v 16.58 -> h 6.84; back eave (p0) v 5.42 -> h 6.86.
#   Front wall: facade returns v 15.66 / 15.87 / 16.00 (p10/50/90) -> v 16.00 (0.58 m bracketed cornice overhang).
#   W gable rake: p2 u -0.62; W wall u -0.50. E party wall u 6.88 (main roof returns to 7.0, 4620 parapet from 6.95).
MAIN = dict(u0=-0.50, u1=6.88, v0=5.50, v1=16.00)
RAKE_W = -0.62
EAVE_F, EAVE_B = 16.58, 5.42
V_RIDGE, H_RIDGE = 10.90, 9.52


def hF(v):
    return 14.671 - 0.4722 * v


def hB(v):
    return 4.250 + 0.4819 * v       # at u ~ -0.3


# Third-floor addition on the back slope (fit: h = 8.684 - 0.0065u + 0.0748v, 247 pts, 0.018 = a ~4 deg shed
# rising to the ridge): S edge p2 v 5.50 (flush with the back wall), W edge u 0.30 (map: 7.6-8.0 at u <= 0.1,
# 9.1+ from u 0.5), meets the front slope at v 10.95..11.02 (h 9.50..9.47).
ADD = dict(u0=0.30, u1=6.88, v0=5.50, v1=10.96)


def hA(v):
    return 8.684 + 0.0748 * v


# Chimney (returns > 0.3 m above the front slope): u 0.02..0.44, v 12.73..13.43, top p90 9.58 -> padded box.
CHIM = dict(u0=-0.12, u1=0.56, v0=12.62, v1=13.52, top=9.60)
# Front dormer: u 2.92..4.29, v 12.55..14.49, top p90 9.13 / max 9.15 -> shed dormer, face at v 14.52.
DORM = dict(u0=2.86, u1=4.35, v0=12.30, v1=14.52, top_back=9.15, top_front=9.05)
# Rear ell (two storeys): W slope h = 5.969 + 0.5119u (141, 0.022) 27 deg; E slope h = 10.698 - 0.4941u (42, 0.013);
#   ridge u 4.67 h 8.36. W eave p0 u 1.48 (h 6.73); S eave p2 v -0.53; E side to the party wall (h 7.30 at u 6.90).
#   A flat patch on the E slope at v 2.32..5.38, u 5.12..6.88, h 8.17 (8.484 - 0.025u - 0.045v; 20 pts, 0.017).
ELL = dict(u0=1.60, u1=6.88, v0=-0.42, v1=MAIN["v0"] + 0.05, eave_u=1.48, eave_v=-0.53, ridge_u=4.67)
ELL_FLAT = dict(u0=5.12, u1=6.88, v0=2.32, v1=5.45, top=8.17)


def hEW(u):
    return 5.969 + 0.5119 * u


def hEE(u):
    return 10.698 - 0.4941 * u


# One-storey lean-to W of the ell: roof h = 3.816 - 0.206u (62 pts, 0.05; deck with a solid parapet, Street View),
#   W edge u -0.60 (wall line of the main W wall), S edge p2 v -0.15, N edge p98 v 4.34 / max 4.73 (no returns at
#   v 4.8..5.4: open at grade between the lean-to and the main back wall).
LEAN = dict(u0=-0.55, u1=ELL["u0"] + 0.05, v0=-0.15, v1=4.75)


def hL(u):
    return 3.816 - 0.206 * u


# Not modelled here (NOTES.md): windows, doors, the front stoop and steps, the cornice brackets, the W-side stair
# and the lean-to parapet details; the street tree in front of 4620.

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
    "MAT_BrickPaintedTan": ((0.56, 0.50, 0.39, 1), 0.9, 0.0),   # painted brick, tan / khaki (Street View Nov 2024)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # grey asphalt shingle (Google 3D); shared name
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # addition / lean-to flat roofs (Google top-down)
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),          # cornice / fascia (facade pass refines)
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


def add_box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    return add_extrude(name, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], u0, u1, "u", mats,
                       cap_mat=side_mat, side_mats=[side_mat, side_mat, top_mat, side_mat])


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], ELL["v0"], M["v1"]))
hb = z_ground - H0 - 0.4          # base 0.4 m under the lowest ground near the house

ROOF_T = 0.22                     # roof slab thickness (vertical)
BRICK = ["MAT_BrickPaintedTan"]

# --- main walls: gable prism along u (W gable wall -> E party wall), top 0.10 m under the roof planes
add_extrude("M_Main_Walls",
            [(M["v0"], hb), (M["v1"], hb), (M["v1"], hF(M["v1"]) - ROOF_T - 0.02),
             (V_RIDGE, H_RIDGE - ROOF_T - 0.02), (M["v0"], hB(M["v0"]) - ROOF_T - 0.02)],
            M["u0"], M["u1"], "u", BRICK)

# --- main roof slab: back eave -> ridge -> front eave, extruded from the W rake to the party wall.
#     Slots: 0 = shingle (top), 1 = trim (eave fascia, underside, rake ends)
_rp = [(EAVE_B, hB(EAVE_B) - ROOF_T), (EAVE_B, hB(EAVE_B)), (V_RIDGE, H_RIDGE), (EAVE_F, hF(EAVE_F)),
       (EAVE_F, hF(EAVE_F) - ROOF_T), (V_RIDGE, H_RIDGE - ROOF_T)]
add_extrude("M_Main_Roof", _rp, RAKE_W, M["u1"], "u", ["MAT_RoofShingle", "MAT_TrimWhite"],
            cap_mat=1, side_mats=[1, 0, 0, 1, 1, 1])

# --- third-floor addition on the back slope: walls from the eave line up to a ~4 deg shed roof rising to the ridge
A_ = ADD
add_extrude("M_Rear_Addition",
            [(A_["v0"], hB(A_["v0"]) - 0.6), (A_["v1"], hB(A_["v0"]) - 0.6), (A_["v1"], hA(A_["v1"])),
             (A_["v0"], hA(A_["v0"]))],
            A_["u0"], A_["u1"], "u", BRICK + ["MAT_RoofMembraneDark"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- chimney on the front slope at the W wall
K_ = CHIM
add_box("M_Chimney", K_["u0"], K_["u1"], K_["v0"], K_["v1"], hF(K_["v0"]) - 0.4, K_["top"], BRICK)

# --- front shed dormer: face on v 14.52, back into the slope; roof falls 0.10 m to the front
D_ = DORM
add_extrude("M_Dormer",
            [(D_["v0"], hF(D_["v1"]) - 0.3), (D_["v1"], hF(D_["v1"]) - 0.3), (D_["v1"], D_["top_front"]),
             (D_["v0"], D_["top_back"])],
            D_["u0"], D_["u1"], "u", BRICK + ["MAT_RoofShingle"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- rear ell: walls (gable prism along v) + roof slab with an off-centre ridge, to the party wall
E_ = ELL
add_extrude("M_Ell_Walls",
            [(E_["u0"], hb), (E_["u1"], hb), (E_["u1"], hEE(E_["u1"]) - ROOF_T - 0.02),
             (E_["ridge_u"], hEW(E_["ridge_u"]) - ROOF_T - 0.02), (E_["u0"], hEW(E_["u0"]) - ROOF_T - 0.02)],
            E_["v0"], E_["v1"], "v", BRICK)
_hr = hEW(E_["ridge_u"])
add_extrude("M_Ell_Roof",
            [(E_["eave_u"], hEW(E_["eave_u"]) - ROOF_T), (E_["eave_u"], hEW(E_["eave_u"])), (E_["ridge_u"], _hr),
             (E_["u1"], hEE(E_["u1"])), (E_["u1"], hEE(E_["u1"]) - ROOF_T), (E_["ridge_u"], _hr - ROOF_T)],
            E_["eave_v"], E_["v1"], "v", ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1,
            side_mats=[1, 0, 0, 1, 1, 1])
F_ = ELL_FLAT
add_box("M_Ell_FlatPatch", F_["u0"], F_["u1"], F_["v0"], F_["v1"], hEE(F_["u0"]) - 0.3, F_["top"],
        BRICK + ["MAT_RoofMembraneDark"], top_mat=1)

# --- one-storey lean-to W of the ell: shed roof falling to the E (roof deck behind a parapet)
L_ = LEAN
add_extrude("M_LeanTo",
            [(L_["u0"], hb), (L_["u1"], hb), (L_["u1"], hL(L_["u1"])), (L_["u0"], hL(L_["u0"]))],
            L_["v0"], L_["v1"], "v", BRICK + ["MAT_RoofMembraneDark"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- party-wall fill (review defect 2): the procedural 4620 block (way/543159694) keeps its OSM west wall at u 7.47
#     over v 0.60..21.85, 0.59 m E of the lidar party wall (u 6.88). Without a fill that leaves a full-height slot open to
#     the sky. This prism carries the 4618 east elevation (walls, front cornice overhang, front slope, addition shed,
#     ell flat patch, ell eave at the party wall) from u 6.88 to u 7.50 (3 cm into the 4620 wall).
#     Slots: 0 = brick (front face stays tan in facades.py, the rest painted), 1 = shingle, 2 = membrane.
PW = dict(u0=MAIN["u1"], u1=7.50, v0=0.60)
_hEell = hEE(ELL["u1"])
_pw = [(PW["v0"], hb), (MAIN["v1"], hb), (MAIN["v1"], 6.58), (EAVE_F, 6.58), (EAVE_F, hF(EAVE_F)),
       (ADD["v1"], hA(ADD["v1"])), (ADD["v0"], hA(ADD["v0"])), (ADD["v0"], ELL_FLAT["top"]),
       (ELL_FLAT["v0"], ELL_FLAT["top"]), (ELL_FLAT["v0"], _hEell), (PW["v0"], _hEell)]
add_extrude("M_PartyWall_Fill", _pw, PW["u0"], PW["u1"], "u",
            BRICK + ["MAT_RoofShingle", "MAT_RoofMembraneDark"], cap_mat=0,
            side_mats=[0, 0, 0, 0, 1, 2, 0, 2, 0, 1, 0])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "base h", round(hb, 2), "RIDGE z", round(Z(H_RIDGE), 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
