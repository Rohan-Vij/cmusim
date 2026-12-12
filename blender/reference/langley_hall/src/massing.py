# Langley Hall (University of Pittsburgh, 1959-61, International Style; rebuilt after the 1977 explosion, reopened
# 1982; rooftop greenhouse on the bridge to Clapp Hall 2011) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds LANGLEY_HALL > LANGLEY_HALL_MASSING and saves the .blend:
#   blender -b blender/langley_hall.blend --python blender/reference/langley_hall/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/langley_hall/ref.json
# (src/fit_edges.py, src/lidar_probe.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +42.9 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs NE (across the bar, toward Ruskin Ave), v runs NW (along the bar, Clapp -> Crawford).
#       At 42.9 deg the NE roof edge holds u -361.6..-362.4 and the W parapet -380.4..-380.8 over 60 m.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "langley_hall", "LANGLEY_HALL", "LANGLEY_HALL_MASSING"

TH = 42.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Main bar (6 storeys on Ruskin Ave incl. the roof level): NE wall at the outer edge of the 32.7 roof band
# (p98 of band points -361.6..-362.4 along the whole length), W parapet outer face (p2 -380.4..-380.8, first
# returns -381.0). South face v 577.3 (OSM; the bridge to Clapp leaves it), north end v 646.3 (Crawford Hall's
# outline starts there; the 35.4 connector block straddles the line, v 644.5..655).
B_W, B_E, B_S, B_N = -380.85, -361.90, 577.30, 646.30
Z_DECK = 30.75        # main roof deck (raw points 30.70-30.85 between the rooftop structures)
Z_WPAR = 31.75        # W parapet / coping (31.57-31.84)
Z_BAND = 32.70        # NE roof band: raised mechanical walkway / duct chase along Ruskin Ave (32.6-32.75)
BAND_W = -365.30      # its inner edge (u-profile: 32.6 points from -365.25)

# Bridge to Clapp Hall (the "Langley Hall bridge", 3 office floors over the Ruskin Ave service drive, 2011 greenhouse
# on top): u -375.9..-366.0 (edge points -375.86 / -366.00 over v 562-574), v from Clapp's NW face (v 559.8, where
# the Clapp hero's massing stops) to the bar. Soffit 15.0: the lowest of the lidar returns off its NE glazing bands
# (15.0-15.5, 18.5, 22.0, 25.5, 27.5 = floors at ~3.5 m). Greenhouse eaves 34.1, ridge 36.3 along v at u -371.0.
BR_W, BR_E, BR_S, BR_N = -375.90, -366.00, 559.80, 577.90
BR_SOFFIT, BR_EAVE, BR_RIDGE, BR_RIDGE_U = 15.00, 34.10, 36.28, -371.00

# SW wing (low wing toward Tennyson Ave): block A (deck 22.72, parapet 23.1) on a slightly skewed plan: its W wall
# runs u -408.97 at v 597.3 to -406.57 at v 634.0 (lidar first returns at v 600/604/620/626/632), E wall -389.6,
# N wall v 634.0, S wall on the Life Science Annex (v 597.3). A one-bay bump on the W wall, u -411.8, v 607.9..614.9.
def a_west(v):
    return -408.80 + (v - 600.0) * (2.10 / 32.0)


A_E, A_S, A_N = -389.60, 597.30, 634.00
X_W, X_S, X_N = -411.80, 607.90, 614.90
Z_A, Z_APAR, APAR_W = 22.75, 23.10, 0.40
# Block B between A and the bar (lower; roof 19.78), u -389.6..B_W, v 597.3..638.9 with a barrel-vault and a
# mono-pitch roof at its north end and a 1-storey link (16.85) along the bar.
B2_E, B2_N = B_W, 638.90

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


def add_profile(name, axis, a0, a1, prof, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembraneDark",
                foot=None):
    """Extrude a roof profile. axis 'v': prof = [(u, z), ...] across the bar (W->E), extruded from v=a0 to v=a1.
    axis 'u': prof = [(v, z), ...] (S->N), extruded from u=a0 to u=a1. Closed prism down to base."""
    V.append(dict(kind="profile", name=name, axis=axis, a0=a0, a1=a1, prof=prof, base=base, mat=mat,
                  roofmat=roofmat, foot=foot))


ROOFKIT = dict(mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# ---- main bar ----
# facade pass: the NE wall plane is u -363.0 (lidar wall returns -362.9..-363.25 at z 14-29 along the whole face);
# the roof band / fascia (29.8-32.7) and six aluminium-clad shafts stand ~1.0 m proud of it to u -361.9.
B_WALL_E, Z_FASCIA = -363.00, 29.80
SHAFTS = [579.5, 593.0, 606.0, 616.2, 629.8, 643.2]   # shaft centres (v-profile of returns at u -361.95..-361.2)
SHAFT_W = 1.60
add("M_Bar", rectG(B_W, B_WALL_E, B_S, B_N), Z_DECK)
add("M_Bar_Fascia", rectG(B_WALL_E, B_E, B_S - 0.10, B_N), Z_DECK, base=Z_FASCIA, mat="MAT_MetalPanelDark",
    roofmat="MAT_MetalPanelDark")
# export pass (review defect 2, Street View 165 Ruskin Ave): the shafts stand on the louvre band (base 14.85, the band
# and plinth run unbroken beneath) and rise through the fascia, their tops flush with the band coping, faces 0.04 m
# proud of the fascia skin
SHAFT_U1, SHAFT_Z0, SHAFT_TOP = B_E + 0.06, 14.85, Z_BAND + 0.06
for i, vc in enumerate(SHAFTS):
    add(f"M_Shaft_{i + 1}", rectG(B_WALL_E, SHAFT_U1, vc - SHAFT_W / 2, vc + SHAFT_W / 2), SHAFT_TOP, base=SHAFT_Z0,
        mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_Bar_ParapetW", rectG(B_W, B_W + 0.45, B_S, 644.50), Z_WPAR, base=Z_DECK, roofmat="MAT_Limestone")
add("M_Bar_RoofBand", rectG(BAND_W, B_E, B_S - 0.10, B_N), Z_BAND, base=Z_DECK, roofmat="MAT_Limestone")
# north connector block toward Crawford (35.4, raw 35.36-35.41 from v 644.5; continues into Crawford's outline)
add("M_NorthLink", rectG(B_W, BAND_W, 644.50, B_N), 35.40, base=Z_DECK)

# ---- penthouse level (6th floor) ----
# P1: flat service penthouse + greenhouse headhouse, L-shaped, 33.8 (raw 33.75-33.85)
P1 = [(-378.80, 577.90), (BAND_W, 577.90), (BAND_W, 588.30), (-369.30, 588.30), (-369.30, 591.30), (-378.80, 591.30)]
add("M_Penthouse_S", [G(u, v) for u, v in P1], 33.80, base=Z_DECK)
add("M_Penthouse_S_Upper", rectG(-377.30, -372.80, 581.00, 585.60), 36.80, base=33.80)   # elevator / AHU box, 36.7-36.9
# P2 / P3: north penthouse (35.3 / 36.45) with a lower step on its south end (34.6)
add("M_Penthouse_N", rectG(-374.60, -368.00, 627.80, 640.40), 35.30, base=Z_DECK)
add("M_Penthouse_N_Upper", rectG(-374.80, -369.50, 635.40, 640.40), 36.45, base=Z_DECK)
add("M_Penthouse_N_Step", rectG(-372.30, -368.00, 625.60, 627.80), 34.60, base=Z_DECK)
# west rooftop row (between the W parapet and the penthouses)
add("M_RoofW_1", rectG(-379.50, -376.60, 624.40, 628.20), 33.07, base=Z_DECK)
add("M_RoofW_2", rectG(-379.50, -376.60, 628.20, 632.40), 33.62, base=Z_DECK)
add("M_RoofW_3", rectG(-379.50, -376.60, 632.40, 634.90), 32.27, base=Z_DECK)
add("M_RoofW_4", rectG(-380.20, -376.30, 634.90, 637.40), 35.30, base=Z_DECK)
add("M_RoofW_5", rectG(-380.00, -376.30, 637.40, 640.00), 32.13, base=Z_DECK)
add("M_RoofN_1", rectG(-375.00, -370.80, 641.00, 644.50), 34.00, base=Z_DECK)
add("M_RoofN_2", rectG(-369.50, BAND_W, 640.50, 644.50), 32.10, base=Z_DECK)
add("M_RoofN_3", rectG(-367.30, BAND_W, 637.40, 640.50), 32.40, base=Z_DECK)

# ---- exhaust row along the inner edge of the NE band: 12 m module of [plinth 32.3][fan box 35.4][unit 33.45] ----
for i, (v0, v1) in enumerate([(585.0, 587.4), (598.2, 600.4), (610.0, 612.1), (621.6, 624.0)]):
    add(f"M_ExhaustFan_{i + 1}", rectG(-367.30, BAND_W, v0, v1), 35.40, base=Z_DECK, **ROOFKIT)
for i, (v0, v1) in enumerate([(601.0, 606.0), (613.4, 617.6), (628.4, 632.4)]):
    add(f"M_ExhaustUnit_{i + 1}", rectG(-368.90, BAND_W, v0, v1), 33.45, base=Z_DECK, **ROOFKIT)
for i, (v0, v1, z) in enumerate([(595.2, 598.2, 32.33), (608.0, 610.0, 32.30), (619.4, 621.6, 32.30), (625.0, 628.4, 32.65)]):
    add(f"M_ExhaustPlinth_{i + 1}", rectG(-367.00, BAND_W, v0, v1), z, base=Z_DECK, **ROOFKIT)

# ---- original research greenhouse (6th floor, "four bays"): gable along v, walls u -378.7 / -370.0,
# eaves ~33.2, ridge 35.3 at u -374.35 (1 m cell p90s 33.45 / 35.3 / 33.45, slope ~0.47), v 591.3..622.6 ----
add_profile("M_Greenhouse", "v", 591.30, 622.60,
            [(-378.70, 33.20), (-374.35, 35.30), (-370.00, 33.20)], base=Z_DECK,
            mat="MAT_GreenhouseGlass", roofmat="MAT_GreenhouseGlass")

# ---- bridge to Clapp + 2011 greenhouse: profile across u, extruded along v, floating on its soffit ----
add_profile("M_Bridge", "v", BR_S, BR_N,
            [(BR_W, BR_EAVE), (BR_RIDGE_U, BR_RIDGE), (BR_E, BR_EAVE)], base=BR_SOFFIT,
            mat="MAT_Limestone", roofmat="MAT_GreenhouseGlass")

# ---- SW wing, block A ----
A = [(a_west(A_S), A_S), (A_E, A_S), (A_E, A_N), (a_west(A_N), A_N), (a_west(X_N), X_N), (X_W, X_N), (X_W, X_S),
     (a_west(X_S), X_S)]
add("M_WingA", [G(u, v) for u, v in A], Z_A)
# parapet ring (W, N, E; the S side is the Life Science Annex wall)
add("M_WingA_ParapetE", rectG(A_E - APAR_W, A_E, A_S, A_N), Z_APAR, base=Z_A, roofmat="MAT_Limestone")
add("M_WingA_ParapetN", [G(a_west(A_N), A_N - APAR_W), G(A_E - APAR_W, A_N - APAR_W), G(A_E - APAR_W, A_N),
                         G(a_west(A_N), A_N)], Z_APAR, base=Z_A, roofmat="MAT_Limestone")
# rooftop mechanical on A (the rust-coloured AHUs in the obliques)
# (u-profiles of the raised points: AHU_1 -403.4..-395.4, AHU_2 -404.2..-392.4 (26.2) + -407.0..-404.2 (25.5),
#  AHU_3 -402.2..-396.0 with stacks to 27.2)
add("M_WingA_AHU_1", rectG(-403.40, -395.40, 609.00, 611.00), 25.40, base=Z_A, **ROOFKIT)
add("M_WingA_AHU_2", rectG(-404.20, -392.40, 613.00, 615.90), 26.20, base=Z_A, **ROOFKIT)
add("M_WingA_AHU_2W", rectG(-407.00, -404.20, 613.80, 616.00), 25.50, base=Z_A, **ROOFKIT)
add("M_WingA_AHU_3", rectG(-402.20, -396.00, 616.00, 619.30), 24.80, base=Z_A, **ROOFKIT)

# ---- SW wing, block B ----
add("M_WingB", rectG(A_E, B2_E, A_S, 627.00), 19.78)
add("M_WingB_Strip", rectG(-383.30, B2_E, 612.00, 624.00), 20.85, base=19.78)
add("M_WingB_Box", rectG(-389.70, -383.60, 613.30, 623.80), 24.15, base=19.78)
# barrel vault (teal metal roof in the obliques): crest 21.65 at v 631, profile from the 0.5 m v-run at u -388..-384
add_profile("M_WingB_Vault", "u", -391.00, B2_E,
            [(627.00, 19.85), (628.00, 20.67), (629.00, 21.25), (630.00, 21.56), (631.00, 21.65), (632.00, 21.58),
             (632.80, 21.45), (633.40, 21.30)], mat="MAT_Limestone", roofmat="MAT_MetalRoof")
# mono-pitch roof north of the vault (19.7 at v 633.4 rising to 20.75 at the N wall)
# facade pass: this is the open entrance canopy of the court entrance (teal metal roof on white columns, Google 3D),
# not an enclosed room: a roof slab with a 19.35 soffit; the columns are in facades.py
# export pass (review defect 4): curved roof. The lidar (vrun u -389..-384) rises 19.66 (v 633.5) -> 20.12 (635.5) ->
# 20.46 (637.5), flat across u and slightly convex, with no crest mid-span, so the curve is a convex 6-segment arc from
# the 19.70 eave at the vault to 20.75 at the N edge (bulge ~0.12 m over the chord)
_CN = [(633.40 + (B2_N - 633.40) * k / 6, 19.70 + 1.05 * (k / 6) + 0.48 * (k / 6) * (1 - k / 6)) for k in range(7)]
add_profile("M_WingB_North", "u", A_E, -383.30, _CN, base=19.35, mat="MAT_WhitePanel", roofmat="MAT_MetalRoof")
# one-storey link along the bar's W wall (16.7-16.98)
add("M_WingB_Link", rectG(-383.30, B2_E, 633.40, B2_N), 16.85)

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
    "MAT_Limestone": ((0.72, 0.66, 0.55, 1), 0.85, 0.0),         # Indiana limestone cladding (shared name; Clapp hero)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),  # dark membrane roofs (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # rooftop fans, AHUs, exhaust units
    "MAT_MetalRoof": ((0.36, 0.55, 0.52, 1), 0.5, 0.5),          # teal standing-seam vault roofs on wing B
    "MAT_GreenhouseGlass": ((0.80, 0.83, 0.82, 1), 0.2, 0.0),    # greenhouse glazing (shared name; Phipps hero)
    "MAT_MetalPanelDark": ((0.30, 0.31, 0.32, 1), 0.5, 0.3),     # dark grey roof fascia along Ruskin Ave (Street View)
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.6, 0.0),         # white canopy soffit / columns (court entrance)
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


def finish(name, bm, mats, ztop_faces, meta):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    for k, val in meta.items():
        ob[k] = val
    coll.objects.link(ob)
    return ob


built = []
for vol in V:
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    rid = mats.index(vol["roofmat"])
    bm = bmesh.new()
    if vol["kind"] == "prism":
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
        poly2 = ring
    else:
        prof = vol["prof"]
        if vol["axis"] == "v":   # prof (u, z), extrude along v
            def P(t, a):
                return G(t, a)
            foot = [G(prof[0][0], vol["a0"]), G(prof[-1][0], vol["a0"]), G(prof[-1][0], vol["a1"]), G(prof[0][0], vol["a1"])]
        else:                    # prof (v, z), extrude along u
            def P(t, a):
                return G(a, t)
            foot = [G(vol["a0"], prof[0][0]), G(vol["a1"], prof[0][0]), G(vol["a1"], prof[-1][0]), G(vol["a0"], prof[-1][0])]
        z0 = (ground_min(foot) - 1.0) if vol["base"] == "ground" else float(vol["base"])
        z1 = max(z for _, z in prof)
        sec = [(prof[0][0], z0)] + list(prof) + [(prof[-1][0], z0)]     # closed section, bottom-left -> top -> bottom-right
        ra = [bm.verts.new((*P(t, vol["a0"]), z)) for t, z in sec]
        rb = [bm.verts.new((*P(t, vol["a1"]), z)) for t, z in sec]
        bm.faces.new(ra)
        bm.faces.new(rb[::-1])
        n = len(sec)
        for i in range(n):
            f = bm.faces.new((ra[i], ra[(i + 1) % n], rb[(i + 1) % n], rb[i]))
            if 1 <= i < n - 2:          # roof segments between profile points
                f.material_index = rid
        poly2 = foot
    built.append((vol["name"], round(z0, 2), round(z1, 2), [(round(p[0], 2), round(p[1], 2)) for p in poly2]))
    finish(vol["name"], bm, mats, None, {"z_base": round(z0, 2), "z_top": round(z1, 2)})

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b[:3])
print("TRIS", tris, "objects", len(coll.objects))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
