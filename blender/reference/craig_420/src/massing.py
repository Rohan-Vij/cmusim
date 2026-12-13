# 420 South Craig Street, Chase Bank (OSM way/853372508, building=yes, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds CRAIG_420 > CRAIG_420_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_420.blend \
#       --python blender/reference/craig_420/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_420/ref.json
# (src/prof.py -> _pts.npy in grid G, src/profH.py -> _ptsH.npy in grid H plus a 0.5 m height map, src/scan.py and
#  src/scanH.py strip scans, src/rtu.py rooftop-object clusters; NOTES.md has the tables).
#
# Frames (both share the origin O = (-294.912, -36.072), the OSM NW node = craig_418's SW corner):
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = craig_418's grid, rotated 1.1 deg: u = east (toward S Craig St), v = north (toward Subway). S Craig St runs
#       ~4.3 deg east of south here, so the street faces are skewed lines u = c - k v in G.
#   H = rotated 18.5 deg, square to Forbes Ave: a = along Forbes (+a ~ ENE, toward S Craig St), b = perpendicular
#       (+b ~ NNW, toward Subway). The old mansard building and the Forbes-Craig Apartments next door are square to it.
#   Heights h = Z - 4.67 (the median bare-earth level of ref.json); Z = 4.67 + h.
#
# The building is three parts (Google 3D obliques at 8 headings + Street View Sep 2026):
#   1. The old brick house, square to Forbes (grid H): two tall brick storeys to a cornice at h ~9.5, then a steep
#      slate mansard (third storey, arched dormers) to a low-hipped deck at h 12.55-13.05, with a raised hipped pavilion
#      at the SW corner (h 14.75), a red brick chimney on the Craig face (S end) and one on the N edge.
#   2. The corner block at Forbes / S Craig: two storeys, pale grey painted (the CHASE signs), flat roof h 9.3-9.7 with
#      a parapet; its E face follows S Craig St.
#   3. The one-storey white-panelled front addition that fills the wedge between the old house and S Craig St (the
#      "420" door), flat roof h 4.6-5.1 behind a white fascia band (top h 5.42).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_420", "CRAIG_420", "CRAIG_420_MASSING"

OX, OY, H0 = -294.912, -36.072, 4.67
_cg, _sg = math.cos(math.radians(1.1)), math.sin(math.radians(1.1))
_ch, _sh = math.cos(math.radians(18.5)), math.sin(math.radians(18.5))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _cg - v * _sg, OY + u * _sg + v * _cg)


def H(a, b):
    """grid H -> world xy"""
    return (OX + a * _ch - b * _sh, OY + a * _sh + b * _ch)


def to_H(x, y):
    dx, dy = x - OX, y - OY
    return (dx * _ch + dy * _sh, -dx * _sh + dy * _ch)


def to_G(x, y):
    dx, dy = x - OX, y - OY
    return (dx * _cg + dy * _sg, -dx * _sg + dy * _cg)


def Z(h):
    return H0 + h


def isect(p0, p1, q0, q1):
    """intersection of the world lines p0-p1 and q0-q1"""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p0, p1, q0, q1
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
    return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))


# ---------------- measured lines ----------------
# Old house, grid H. W wall -0.30: the cornice returns (h 9.3) sit at a -0.55..-0.25 and the deck starts at a 0.0; the
#   Forbes-Craig Apartments wall is at a -1.0 (0.6-0.7 m gap with no returns). E wall 9.55: deck to a 9.0, cornice
#   returns h 9.5-10.4 at a 9.25-9.85, the addition roof from a 9.9. N wall -0.35: cornice line h 9.5-9.6 straight at
#   b -0.5..0.0 from a -0.5 to 9.8 (it overhangs the Subway roof, h 4.6-5.1), deck edge at b -1.0. S wall -17.0: deck
#   to b -16.3, cornice h 9.9-10.2 at b -17.25..-16.75, corner-block roof from b -17.25.
MW, ME, MN, MS = -0.30, 9.55, -0.35, -17.00
CORN_OUT, CORN_BOT, CORN_TOP = 0.25, 9.20, 9.50          # cornice slab (outer edge 0.25 m proud of the walls)
# Mansard: from the wall line at the cornice top up to the deck rectangle (h 12.55), then a low hip to a ridge along b
#   (h 13.05 at a 4.5, b -5.5..-11.9; deck returns 12.55-12.65 at the edges, 12.95-13.1 in the middle).
DW, DE, DN, DS, D_EDGE, D_RIDGE = 0.00, 9.00, -1.00, -16.40, 12.55, 13.05
# SW pavilion (cluster: 154 returns, a 0.38..3.09, b -16.34..-13.85, h p50 14.34 / p90 14.64 / max 14.78); its S face
#   comes down the mansard to b ~-16.6 (returns h 12.0-14.3 at b -16.75..-16.5).
PAV = (0.35, 3.10, -16.60, -13.85, 14.30, 14.75)        # a0 a1 b0 b1, eave h, apex h (low pyramid)
# Chimneys (clusters): E chimney on the Craig face, S end (21 returns, a 8.38..8.99, b -14.98..-13.16, p90 13.45; the
#   red chimney in Street View); N chimney (two flues, a 6.13..7.31, b -1.48..-1.02, p90 13.47).
CHIMNEYS = [("M_Chimney_E", 8.35, 9.05, -15.00, -13.15, 13.45),
            ("M_Chimney_N", 6.10, 7.35, -1.50, -0.95, 13.47)]

# Corner block, grid H for W / N / S, S Craig St for E. W -0.30 (continues the old house wall; the gap to the
#   Apartments stays open). N -17.00 (= the old house S wall: in G its NE corner falls at v -12.9, where the h > 8
#   returns stop). S (Forbes) -23.35: parapet returns h 9.8-9.95 at b -23.25..-23.0 with the wall face at -23.3..-23.4
#   in every clear strip (OSM is ~1.8 m further N; the Craig face is ~1.4 m further E than OSM, the same shift).
#   E face along S Craig St, G u = 15.05 - 0.065 v (max-u returns h 9-10.3: 15.9-16.0 at v -13..-17, 16.1-16.4 at
#   v -18..-19.5).
CN, CS = MS, -23.35


def CB_FACE(v):
    return 15.05 - 0.065 * v


# Roof (median of the strips): h 9.33 over a < 6.5, b > -19.6; 9.58 over a < 6.5, b < -19.6; 9.72 over a > 6.5.
#   Parapet along Forbes (top 9.90) and along S Craig (top 9.88), 0.30 m thick.
CB_LOW, CB_MID, CB_EAST, CB_STEP_A, CB_STEP_B = 9.33, 9.58, 9.72, 6.50, -19.60
CB_PARA_T, CB_PARA_F, CB_PARA_C = 0.30, 9.90, 9.88
CB_UNIT = ("M_RTU_1", 5.94, 7.89, -21.58, -19.99, 10.80)  # 52 returns, p50 10.70 p90 10.80

# Front addition: between the old house E wall (H a = 9.55), the Subway party line (G v = 0, craig_418's S wall),
#   the corner block (H b = -17.0) and the S Craig St fascia face, G u = 14.30 - 0.075 v (max-u parapet returns
#   15.0-15.2 at v -8..-12, 14.6-14.9 at v -2..-6; the fascia band h 5.42 runs 0.2..0.9 m behind 14.45 - 0.075 v and
#   the h ~3.66 returns in front of it are a canopy / sign band, left for the facade pass).


def ADD_FACE(v):
    return 14.30 - 0.075 * v


# Roof plane (lstsq over 236 interior returns, median |res| 0.036 m): h = 6.683 - 0.1523 a + 0.0346 b (H), falling
#   from 4.9-5.1 at the old house to ~4.6 behind the fascia.
def add_roof_h(x, y):
    a, b = to_H(x, y)
    return 6.683 - 0.1523 * a + 0.0346 * b


ADD_FASCIA_D, ADD_FASCIA_TOP = 0.80, 5.42

# Not modelled: the S Craig / Forbes street trees and the tree in front of the Apartments (h 7-10 at b -24..-26.5),
#   the canopy at h ~3.66 along the addition front, dormers (facade pass), the Subway roof N of G v = 0.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


# ---- world outlines (CCW) ----
MAIN = [H(MW, MS), H(ME, MS), H(ME, MN), H(MW, MN)]
_craig_cb = (G(CB_FACE(0), 0), G(CB_FACE(-30), -30))
_craig_add = (G(ADD_FACE(0), 0), G(ADD_FACE(-30), -30))
CB = [H(MW, CS), isect(H(0, CS), H(20, CS), *_craig_cb), isect(H(0, CN), H(20, CN), *_craig_cb), H(MW, CN)]
_sub = (G(0, 0), G(20, 0))                                    # Subway party line, G v = 0
ADD = [H(ME, CN), isect(H(0, CN), H(20, CN), *_craig_add), isect(*_sub, *_craig_add),
       isect(*_sub, H(ME, 0), H(ME, -20))]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(x0 + (x1 - x0) * f + nx * off, y0 + (y1 - y0) * f + ny * off))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the street faces (the S Craig / Forbes sidewalks).
_g = ring_ground(CB) + ring_ground(ADD) + ring_ground(MAIN)
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)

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
    "MAT_Brick": ((0.45, 0.22, 0.16, 1), 0.85, 0.0),             # old house: red brick (Street View)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),              # mansard: grey slate (shared name/value)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),   # flat roofs + mansard deck
    "MAT_StuccoGrey": ((0.70, 0.71, 0.70, 1), 0.85, 0.0),        # corner block: pale grey painted render
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.7, 0.0),         # front addition: white panels (shared name/value)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # rooftop unit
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


def prism(name, poly, zbot, ztop, mats, side_mat=0, top_mat=0, bot_mat=0):
    """Closed solid over a CCW world polygon; zbot / ztop are world Z numbers or f(x, y)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, zbot(x, y) if callable(zbot) else zbot)) for x, y in poly]
    b = [bm.verts.new((x, y, ztop(x, y) if callable(ztop) else ztop)) for x, y in poly]
    f = bm.faces.new(a[::-1])
    f.material_index = bot_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


def rectH(a0, a1, b0, b1):
    return [H(a0, b0), H(a1, b0), H(a1, b1), H(a0, b1)]


# ---- 1. old house ----
prism("M_Main", MAIN, Z_BASE, Z(CORN_BOT + 0.05), ["MAT_Brick"])
prism("M_Cornice", rectH(MW - CORN_OUT, ME + CORN_OUT, MS, MN + CORN_OUT), Z(CORN_BOT), Z(CORN_TOP), ["MAT_Brick"])

# mansard + hipped deck: one closed solid (bottom ring at the cornice top on the wall line, top ring = deck edge,
# ridge along b)
bm = bmesh.new()
z0 = Z(CORN_TOP - 0.05)
lo = [bm.verts.new((*H(a, b), z0)) for a, b in [(MW, MS), (ME, MS), (ME, MN), (MW, MN)]]
hi = [bm.verts.new((*H(a, b), Z(D_EDGE))) for a, b in [(DW, DS), (DE, DS), (DE, DN), (DW, DN)]]
half = (DE - DW) / 2
ra = DW + half
r0 = bm.verts.new((*H(ra, DS + half), Z(D_RIDGE)))           # S end of the ridge
r1 = bm.verts.new((*H(ra, DN - half), Z(D_RIDGE)))           # N end
f = bm.faces.new(lo[::-1]); f.material_index = 0
for i in range(4):
    j = (i + 1) % 4
    f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]]); f.material_index = 0
for vs in ([hi[0], hi[1], r0], [hi[1], hi[2], r1, r0], [hi[2], hi[3], r1], [hi[3], hi[0], r0, r1]):
    f = bm.faces.new(vs); f.material_index = 1
finish("M_Mansard", bm, ["MAT_Slate", "MAT_RoofMembraneDark"])

# SW pavilion: prism (bottom hidden inside the mansard) with a low pyramid top
a0, a1, b0, b1, he, hp = PAV
bm = bmesh.new()
pts = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
lo = [bm.verts.new((*H(a, b), Z(CORN_TOP - 0.1))) for a, b in pts]
up = [bm.verts.new((*H(a, b), Z(he))) for a, b in pts]
ap = bm.verts.new((*H((a0 + a1) / 2, (b0 + b1) / 2), Z(hp)))
f = bm.faces.new(lo[::-1]); f.material_index = 0
for i in range(4):
    j = (i + 1) % 4
    f = bm.faces.new([lo[i], lo[j], up[j], up[i]]); f.material_index = 0
    f = bm.faces.new([up[i], up[j], ap]); f.material_index = 0
finish("M_Pavilion", bm, ["MAT_Slate"])

for nm, a0, a1, b0, b1, t in CHIMNEYS:
    prism(nm, rectH(a0, a1, b0, b1), Z(CORN_TOP - 0.1), Z(t), ["MAT_Brick"])

# ---- 2. corner block ----
prism("M_Corner", CB, Z_BASE, Z(CB_LOW), ["MAT_StuccoGrey", "MAT_RoofMembraneDark"], side_mat=0, top_mat=1)
prism("M_CornerRoof_S", rectH(MW + 0.01, CB_STEP_A, CS + 0.01, CB_STEP_B), Z(CB_LOW - 0.1), Z(CB_MID),
      ["MAT_RoofMembraneDark"])
prism("M_CornerRoof_E", [H(CB_STEP_A, CS + 0.01), isect(H(0, CS + 0.01), H(20, CS + 0.01), *_craig_cb),
                         isect(H(0, CN - 0.01), H(20, CN - 0.01), *_craig_cb), H(CB_STEP_A, CN - 0.01)],
      Z(CB_LOW - 0.1), Z(CB_EAST - 0.005), ["MAT_RoofMembraneDark"])
# parapets: Forbes (S) the full width, S Craig (E) along the skewed face
prism("M_ParapetForbes", [H(MW + 0.02, CS + 0.02), isect(H(0, CS + 0.02), H(20, CS + 0.02), *_craig_cb),
                          isect(H(0, CS + CB_PARA_T), H(20, CS + CB_PARA_T), *_craig_cb), H(MW + 0.02, CS + CB_PARA_T)],
      Z(CB_LOW - 0.1), Z(CB_PARA_F), ["MAT_StuccoGrey"])
_cbl = lambda d: (G(CB_FACE(0) - d, 0), G(CB_FACE(-30) - d, -30))   # the Craig face moved d m inward (G u)
_hb = lambda b: (H(0, b), H(20, b))
prism("M_ParapetCraig", [isect(*_hb(CS + CB_PARA_T), *_cbl(CB_PARA_T + 0.02)), isect(*_hb(CS + CB_PARA_T), *_cbl(0.02)),
                         isect(*_hb(CN - 0.02), *_cbl(0.02)), isect(*_hb(CN - 0.02), *_cbl(CB_PARA_T + 0.02))],
      Z(CB_LOW - 0.1), Z(CB_PARA_C), ["MAT_StuccoGrey"])
nm, a0, a1, b0, b1, t = CB_UNIT
prism(nm, rectH(a0, a1, b0, b1), Z(CB_EAST - 0.15), Z(t), ["MAT_MetalGrey"])

# ---- 3. front addition ----
_addz = lambda x, y: Z(add_roof_h(x, y))
prism("M_Addition", ADD, Z_BASE, _addz, ["MAT_WhitePanel", "MAT_RoofMembraneDark"], side_mat=0, top_mat=1)
# fascia band along S Craig: from the face back ADD_FASCIA_D (front face 0.02 m behind the addition face)
_f = lambda d: (G(ADD_FACE(0) - d, 0), G(ADD_FACE(-30) - d, -30))
FAS = [isect(H(0, CN + 0.02), H(20, CN + 0.02), *_f(ADD_FASCIA_D)), isect(H(0, CN + 0.02), H(20, CN + 0.02), *_f(0.02)),
       isect(G(0, -0.02), G(20, -0.02), *_f(0.02)), isect(G(0, -0.02), G(20, -0.02), *_f(ADD_FASCIA_D))]
prism("M_AddFascia", FAS, lambda x, y: _addz(x, y) - 0.15, Z(ADD_FASCIA_TOP), ["MAT_WhitePanel"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
for nm, poly in (("MAIN", MAIN), ("CB", CB), ("ADD", ADD)):
    print(nm, "W", [tuple(round(c, 2) for c in p) for p in poly], "G", [tuple(round(c, 2) for c in to_G(*p)) for p in poly],
          "H", [tuple(round(c, 2) for c in to_H(*p)) for p in poly])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
