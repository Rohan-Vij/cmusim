# 317-319 S. Craig St. (OSM way/173058901) massing for CMU Sim. Re-runnable; rebuilds
# CRAIG_317_319 > CRAIG_317_319_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_317_319.blend \
#       --python blender/reference/craig_317_319/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_317_319/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 5.80; src/map.py prints height maps,
# src/edges.py wall / eave extents, src/prof2.py roof profiles; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local grid shared with craig_407: origin O = (-266.26, 5.73) = the NW corner of 407 S Craig, rotated
#       TH = 5.0 deg. u = dx cos + dy sin (+u = E, away from S Craig St; the street front is the WEST face),
#       v = -dx sin + dy cos (+v = N, toward Filmore St). v = 0 is 407's north wall = our south party wall.
#   All heights below are h = z - 5.80; Z = 5.80 + h.
# Building: a pair of brick Victorian houses (S = 317, N = 319) joined by a recessed two-storey glazed link.
#   Each house: two brick storeys to a bracketed cornice (eave h ~8.3), a steep E-W gable (front and rear gable
#   ends clad in black slate) and a south-facing cross gable with a gambrel profile in grey slate, chimneys.
#   Behind: two-storey flat-roofed rear wings (S: plain; N: a restaurant kitchen addition with units and a flue)
#   and a one-storey rear link between them. The N house sits on the Filmore St sidewalk.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_317_319", "CRAIG_317_319", "CRAIG_317_319_MASSING"

OX, OY, TH = -266.26, 5.73, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.80


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.80) ----------------
# Walls (edges.py / wall returns h 1.5-7.5):
#   W (S Craig St) 4.60: front-wall returns u 4.39-4.79 (S house), roof edge min u 4.42-4.60 above h 8.6 -> the gable
#     rakes at 4.45. E gable faces: S house 18.55 (roof max u 18.47-18.77), N house 18.35 (max u 18.21-18.52 above h 9).
#   N (Filmore St) 19.35: wall returns v 19.17-19.56 (p25 19.31, p50 19.37); eave v 19.55-19.82 at h 8.36.
#   S 0.00 = 407's north wall (craig_407 NOTES: "317-319's south wall should sit on it"). The S cross-gable rake
#     overhangs to v -0.30 above 407's parapet (returns v -0.20..-0.43 at h > 8.3; 407's coping is h 7.97).
#   Between the houses the glazed link fills v 9.05..10.55, its front recessed to u 6.0 (min u 5.4-6.2); u 4.6..6.0 of
#     that gap is an open entry recess (no returns above h 6.5). Its roof steps: h 7.85 for u 6..12 (p50 7.80-7.89),
#     7.35 for u 12..18.55 (p50 7.26-7.38). The N house's south gable face is at v 10.55: in 0.2 m v-bins over
#     u 8-16 the points at v 10.4-10.8 span h 7.8..13.8 (a vertical face), v <= 10.3 is the link roof.
W_, E_, S_, N_ = 4.60, 18.55, 0.00, 19.35
E_N = 18.35                        # N house rear gable face
RAKE_W, RAKE_E, RAKE_E_N = 4.45, 18.65, 18.45
VS_N, VN_S = 9.05, 10.55          # S house N wall, N house S wall
EAVE_TOP = 8.10                    # wall boxes run to here; the roofs start at 7.85 / 8.0 inside them

# E-W gables (prof2.py v-profiles at u 5-7 and 16-18, single pitch ~1.65/m = 59 deg):
#   S house ridge v 5.45, h 14.40 (p50 14.23 / p90 14.36 / max 14.48 at v 5.5: ridge cap); eaves h 8.30 at v 1.85 / 9.17.
#   N house ridge v 16.05, h 14.40 (p50 14.15-14.26, max 14.47-14.59); N eave v 19.70, h 8.36; S eave v 12.40 (hidden
#   by the cross gable).
# Review fix 1 (REVIEW.md): the E-W gables are broken (gambrel) like the cross gables. A two-segment fit down the
#   N slopes beats the single pitch on all four strips (median |res| 0.096 vs 0.121 / 0.096 vs 0.244 / 0.130 vs 0.190),
#   knees at d 1.8-2.3 m from the ridge, h 10.95-11.85; the Sep 2026 front pano shows the broken rake with cream
#   kneelers at h ~11.3. Knees at h 11.25: upper pitch ~1.47, lower ~1.9-2.0.
GABLE_S = [(1.85, 8.00), (9.17, 8.00), (9.17, 8.30), (7.60, 11.25), (5.45, 14.40), (3.30, 11.25), (1.85, 8.30)]
GABLE_N = [(12.40, 8.00), (19.70, 8.00), (19.70, 8.36), (18.20, 11.25), (16.05, 14.40), (13.90, 11.25),
           (12.40, 8.36)]   # u 4.45 .. 18.45

# South cross gables, gambrel profile along u (prof2.py u-profiles at v 0.3-2.5 and 10.5-12.5, the two houses agree
#   to 0.1 m): lower pitch ~1.2/m from the eaves (u 4.45 / 18.65, h ~8.0) to the knees (u 7.18 h 11.20 / u 15.90
#   h 11.36), upper pitch ~0.55/m to the N-S ridge at u 11.70, h 13.78 (p50 13.52-13.65 at u 11.25-11.75 either
#   side, max 13.75-13.84 = the ridge cap).
#   S house: v -0.30 (rake over 407) .. 5.45 (dies into the main ridge); N house: v 10.35 (0.2 m rake over the link)
#   .. 16.05; its E eave is at the N house's rear face (u 18.45, p50 8.17 at u 18.25).
CROSS = [(RAKE_W, 7.85), (RAKE_E, 7.85), (RAKE_E, 8.00), (15.90, 11.36), (11.70, 13.78), (7.18, 11.20), (RAKE_W, 7.95)]
CROSS_N = [(RAKE_W, 7.85), (RAKE_E_N, 7.85), (RAKE_E_N, 8.00),   # E eave 8.00 = M_Gable_N foot (no coplanar band)
           (15.90, 11.36), (11.70, 13.78), (7.18, 11.20), (RAKE_W, 7.95)]

# North wall dormer of the N house (Street View Nov 2024 from Filmore St: a brick gabled wall dormer with an arched
#   window between the two north chimneys). Points > 0.5 m above the roof plane, 0.3 m u-bins over v 18.3-19.6:
#   p90 10.07 at u 10.05, 11.01 at u 10.95, 10.58 at u 11.55 -> ridge along v at u 10.95, h 11.15, eaves u 9.95 /
#   11.95 at h 10.05; v 18.02..19.65.
DORMER = [(9.95, 8.60), (11.95, 8.60), (11.95, 10.05), (10.95, 11.15), (9.95, 10.05)]

# Chimneys (points > 0.5 m above the roof planes, p5..p95 extents, max h; bottoms buried in the roof at h 8.0):
CHIMNEYS = [
    ("M_Chimney_S_south", 14.90, 16.40, -0.10, 0.60, 14.70),   # on the S rake over 407 (n 25, p50 14.58, max 14.71)
    ("M_Chimney_S_rear", 17.95, 18.55, 4.95, 5.70, 14.60),     # brick base at the rear apex; the flue above is FLUES
    ("M_Chimney_S_n1", 6.95, 7.95, 8.00, 8.80, 12.00),         # N slope of the S house (n 38, max 12.01)
    ("M_Chimney_S_n2", 12.05, 13.30, 7.70, 8.75, 12.40),       # N slope of the S house (n 58, max 12.44)
    ("M_Chimney_N_north", 12.00, 13.35, 18.15, 19.40, 13.90),  # Filmore St wall, E of the dormer (n 31, max 13.93)
    ("M_Chimney_N_west", 7.00, 9.20, 18.80, 19.45, 10.60),     # Filmore St corbelled breast + stack (p90 10.59, max 10.62)
    ("M_Chimney_N_south", 14.80, 16.25, 10.65, 11.50, 13.70),  # S cross gable of the N house (n 27, max 13.70)
    ("M_Chimney_N_rear", 17.60, 18.33, 15.10, 15.80, 14.60),   # at the N rear gable, S of the ridge (max 14.60)
]

# Review fix 6: above its short brick base, the rear-apex stack is a slender metal flue (only 4 returns spread over
#   1.1 m in height, 16.46 / 15.75 / 15.63 / 15.37; Google 3D from the E shows a thin light vertical element).
FLUES = [("M_Flue_S_rear", 18.10, 18.40, 5.18, 5.48, 14.60, 16.40)]   # name, u0, u1, v0, v1, base, top

# Rear wings (map.py 0.5 m p50 / p90; edges.py E edge max u 22.95-23.32 -> 23.20):
#   S wing u 18.55..23.20, v 0..8.85 (max v 8.71-8.90 at h 7.4-8.3), flat membrane roof h = 7.089 + 0.0353 u + 0.0025 v (lstsq over 506 returns,
#     median |res| 0.02 m): 7.76 at the house, 7.92 at the rear wall.
#   Rear link (one storey) u 18.55..21.60, v 8.85..10.50, h 4.45 (p50 4.3-4.5); u 21.6..23.2 of that strip is open
#     (the OSM notch).
#   N wing u 18.35..23.20, v 10.50..19.35: kitchen addition, roof h 5.80 (p90 5.6-6.0) with a taller two-storey
#     block at the house (h 7.75) and roof units.
E_WING = 23.20
WING_N_TOP = 5.80
BOXES = [
    # name, u0, u1, v0, v1, top, material
    ("M_LinkRear", 18.53, 21.60, 8.83, 10.52, 4.45, "MAT_RoofMembrane"),
    ("M_WingN", E_N - 0.02, E_WING, 10.50, N_, WING_N_TOP, "MAT_RoofMembrane"),
    ("M_WingN_hi", E_N - 0.02, 20.00, 10.50, 15.00, 7.75, "MAT_RoofMembrane"),  # p90 7.7-7.8
    ("M_WingN_hi2", 20.00, 20.60, 12.50, 14.60, 7.60, "MAT_RoofMembrane"),      # p90 7.4-7.7
    ("M_Unit_N1", 19.60, 21.00, 15.90, 18.50, 7.30, "MAT_WhiteMetal"),          # p90 7.1-7.3
    ("M_Unit_N2", 19.60, 22.50, 17.50, 19.10, 6.90, "MAT_WhiteMetal"),          # p90 6.8-6.9
    ("M_Flue_N3", 22.75, 23.35, 16.95, 18.05, 8.20, "MAT_WhiteMetal"),          # stainless flue / hood box (max 8.22)
    ("M_Unit_N4", 21.50, E_WING - 0.02, 10.90, 11.60, 7.25, "MAT_WhiteMetal"),  # p90 7.2-7.3
    ("M_Unit_S", 20.15, 21.30, 0.20, 1.20, 8.80, "MAT_WhiteMetal"),             # S wing roof unit (max 8.92)
]

# Not modelled (NOTES.md): the blue awning-enclosed patio of the former Lucca restaurant in front of the N house
#   (u -0.5..4.5, v 10..19.5, h 3.4-4.8 in the spring-2024 lidar; Street View 2019-Nov 2024 shows it, Sep 2026 shows
#   it removed, leaving the brick-walled terrace), the S house's shop awning (u 3.7-4.4, h 4.1-4.4: facade pass),
#   the terrace planters (h 2-2.6), the S Craig St street tree and anything at v > 20 (Filmore St).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


OUTLINE = [(W_, S_), (E_WING, S_), (E_WING, N_), (W_, N_)]   # CCW


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the outline.
_g = ring_ground(OUTLINE)
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0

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
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),       # walls, chimneys: red brick (Street View Sep 2026)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),          # roof planes: grey slate (Google 3D, Street View)
    "MAT_SlateDark": ((0.09, 0.09, 0.10, 1), 0.7, 0.0),      # front / rear gable faces: black slate (Street View)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),   # flat roofs of the link and rear wings
    "MAT_WhiteMetal": ((0.82, 0.83, 0.83, 1), 0.5, 0.3),     # roof units, kitchen flue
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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, axis, a0, a1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: profile prof [(c, h), ...] in the plane across `axis`, extruded along axis from a0 to a1.
    axis 'u': c = v; axis 'v': c = u."""
    def P(a, c, h):
        return (*G(a, c), Z(h)) if axis == "u" else (*G(c, a), Z(h))
    bm = bmesh.new()
    a = [bm.verts.new(P(a0, c, h)) for c, h in prof]
    b = [bm.verts.new(P(a1, c, h)) for c, h in prof]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    return prism(name, "u", u0, u1, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], mats,
                 cap_mat=side_mat, mat_of_edge=lambda i: top_mat if i == 2 else side_mat)


def plane_box(name, u0, u1, v0, v1, h0, top, mats):
    """Box with a sloped top h = top(u, v)."""
    bm = bmesh.new()
    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    lo = [bm.verts.new((*G(u, v), Z(h0))) for u, v in q]
    hi = [bm.verts.new((*G(u, v), Z(top(u, v)))) for u, v in q]
    f = bm.faces.new(lo[::-1]); f.material_index = 0
    f = bm.faces.new(hi); f.material_index = 1
    for k in range(4):
        f = bm.faces.new([lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]])
        f.material_index = 0
    return finish(name, bm, mats)


BR, SL, SD, RM, WM = "MAT_BrickRed", "MAT_Slate", "MAT_SlateDark", "MAT_RoofMembrane", "MAT_WhiteMetal"

# ---- the two houses: brick wall boxes to the cornice, E-W gable (slate planes, black-slate gable ends) ----
box("M_House_S", W_, E_, S_, VS_N, hb, EAVE_TOP, [BR])
box("M_House_N", W_, E_N, VN_S, N_, hb, EAVE_TOP, [BR])
prism("M_Gable_S", "u", RAKE_W, RAKE_E, GABLE_S, [SL, SD], cap_mat=1)
prism("M_Gable_N", "u", RAKE_W, RAKE_E_N, GABLE_N, [SL, SD], cap_mat=1)

# ---- south cross gables (gambrel along u; the S ends are gable walls in brick) ----
prism("M_Cross_S", "v", -0.30, 5.45, CROSS, [SL, BR], cap_mat=1)
prism("M_Cross_N", "v", 10.35, 16.05, CROSS_N, [SL, BR], cap_mat=1)

# ---- N wall dormer of the N house (face flush with the Filmore St wall + 0.15 m rake) ----
prism("M_Dormer_N", "v", 17.00, 19.60, DORMER, [SL, BR], cap_mat=1,
      mat_of_edge=lambda i: 1 if i in (0, 1, 4) else 0)   # brick cheeks (match the F_N_skin returns)

# ---- glazed link between the houses (front recessed to u 6.0), flat roof stepping down at u 12 ----
box("M_Link", 6.00, 12.00, VS_N - 0.02, VN_S + 0.02, hb, 7.85, [BR, RM], top_mat=1)
box("M_Link_e", 12.00, E_N, VS_N - 0.02, VN_S + 0.02, hb, 7.35, [BR, RM], top_mat=1)

# ---- rear wings (start 0.02 inside the houses' rear walls) ----
plane_box("M_WingS", E_ - 0.02, E_WING, S_, 8.85, hb, lambda u, v: 7.089 + 0.0353 * u + 0.0025 * v, [BR, RM])
for nm, u0, u1, v0, v1, top, mat in BOXES:
    base = hb if nm.startswith(("M_LinkRear", "M_WingN")) else (WING_N_TOP - 0.15 if v0 > 10 else 7.70)
    if mat == RM:
        box(nm, u0, u1, v0, v1, base, top, [BR, RM], top_mat=1)
    else:
        box(nm, u0, u1, v0, v1, base, top, [WM])

# ---- chimneys (bottoms buried in the roof at h 7.97) ----
for nm, u0, u1, v0, v1, top in CHIMNEYS:
    box(nm, u0, u1, v0, v1, 7.97, top, [BR])        # 3 cm under the gable floors (no coplanar bottoms)
for nm, u0, u1, v0, v1, base, top in FLUES:
    box(nm, u0, u1, v0, v1, base, top, [WM])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
