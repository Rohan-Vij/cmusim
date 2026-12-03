# Tartans Pavilion (OSM way/1000419332, amenity=food_court) massing for CMU Sim.
# Re-runnable; rebuilds TARTANS_PAVILION > TARTANS_PAVILION_MASSING, runs the lidar check (ref_masked.json) and saves:
#   blender -b blender/tartans_pavilion.blend --python blender/reference/tartans_pavilion/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar in blender/reference/tartans_pavilion/ref.json with
# src/probe.py (uvgrid / vprof / uprof) and the fits noted below; see NOTES.md.
#
# The pavilion is the one-storey glazed dining room in the courtyard on Resnik House's stadium (north) side: Resnik's
# bar wall to the south (v -132.6), its west pavilion to the west (u 496.0 south of v -126.6) and its north wing to the
# east (u 532.3). The north face looks over the grass bank down to Gesling Stadium's track.
#
# Frame R = Resnik House's grid (TH = -15.9 deg, the bar's bearing):
#   u = x cos + y sin  (ESE, along the bar),  v = -x sin + y cos  (NNE, toward the stadium)
#   x = u cos - v sin,  y = u sin + v cos
#
# What is here (closed, opaque volumes; this collection is also the shadow-proxy source):
#   M_Vault_W / M_Vault_E   the room under the curved standing-seam roof: walls from the ground to the vault, vault
#                           top z = 21.75 - (v + 122.24)^2 / 44.4 (circular-ish arc, R 22.2 m, crest at v -122.24;
#                           least-squares fit to 5,555 roof returns, rms 0.03 m, constant along u). Glass line at the
#                           roof edge - 0.6 m (assumed overhang, see NOTES.md).
#   M_Eave_W / M_Eave_E     the roof overhang beyond the glass line (0.35 m thick roof edge). West half: roof edge
#                           v -120.05; east half: curved edge v -118.1 (u 512) .. -119.05 (u 530.6).
#   M_Sunshade_W            louvred sunshade on steel outriggers beyond the west-half eave (v -120.05..-119.0, top 21.25)
#   M_Gutter_S              flat strip between the vault's south edge (v -131.3) and Resnik's bar wall: 19.6
#   M_EastLink              low flat-roofed link to Resnik's north wing, u 530.6-532.4, v -132.7..-121.65, roof 19.93
#   M_RTU                   rooftop unit at the west end (top 23.1)
#   M_Duct                  duct from the RTU to the bar wall (top 22.55)
# Not here: Resnik House (its own hero), Gesling's light masts S3 / S4 (stadium hero), the grass bank (landscape).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "tartans_pavilion", "TARTANS_PAVILION", "TARTANS_PAVILION_MASSING"

TH = math.radians(-15.9)
CR, SR = math.cos(TH), math.sin(TH)


def W(u, v):
    """frame R -> world (x, y)"""
    return (u * CR - v * SR, u * SR + v * CR)


# ---------------- measured lines (frame R) ----------------
BASE = 16.3                 # DEM 16.8-17.1 under the outline (16.8 at the north edge); sunk ~0.5 m
ARC_Z, ARC_V, ARC_K = 21.75, -122.24, 44.4      # z = ARC_Z - (v - ARC_V)^2 / ARC_K  (2R = 44.4)


def arc(v):
    return ARC_Z - (v - ARC_V) ** 2 / ARC_K


U_W = 495.6                 # west roof edge: lidar 495.2-495.5 at v -120.5..-122, 496.0 at v -125, 496.5 at v -129
                            # (OSM is ~0.5 m further west). Resnik's west pavilion face is u 496.0 south of v -126.6,
                            # so the body runs 0.4 m into it there.
U_MID = 511.3               # step in the north edge (OSM jog at u 511.6; lidar edge jumps between u 511 and 512)
U_E = 530.6                 # east end of the vault (returns on the arc stop at u 530.5-530.9)
U_LINK = 532.4              # Resnik north wing west face (its massing u 532.3; OSM 532.43)
V_BAR = -132.7              # into Resnik's bar (N face v -132.6) by 0.1 m
V_VAULT_S = -131.3          # south edge of the vault (last arc returns v -131.2..-131.0)
Z_GUTTER = 19.6             # strip at the bar wall: returns 19.53-19.62 at u 521-532 (none west of u 516: probably
                            # a glazed strip, see NOTES.md)
V_EDGE_W = -120.05          # west-half roof edge (arc returns end at v -119.95..-120.2 for u 495-511)
V_SHADE_W = -119.0          # west-half sunshade outer edge (returns 0.33 m below the arc, z50 21.22, to v -118.9..-119.3)
Z_SHADE = 21.25
OVERHANG = 0.6              # assumed glass-line set-back under the roof edge (not seen by the lidar)

# east-half roof edge (lidar last arc returns per 1 m of u; OSM's curved edge is ~0.3 m further north)
EDGE_E = [(511.3, -118.10), (514.0, -118.05), (517.0, -118.10), (520.0, -118.22), (522.5, -118.32),
          (524.5, -118.52), (526.5, -118.65), (528.5, -118.85), (530.6, -119.05)]
V_GLASS_W = V_EDGE_W + (-OVERHANG)          # -120.65
V_GLASS_E = -119.3                          # straight glass line in the east half (overhang 0.8 at u 512 .. 0.25 at u 530.6)
# Facade pass: the storefront is a shallow zig-zag (framed units on the glass line, plain glass panels angled back,
# Street View Jul 2015), so the massing wall is the back of the zig-zag, INSET behind the glass line; the eave volumes
# start there. The roof surface (all the lidar sees) is unchanged.
INSET = 0.4
V_WALL_W, V_WALL_E = V_GLASS_W - INSET, V_GLASS_E - INSET

V_LINK_N = -121.65          # OSM notch (530.65..532.43, v -121.64); no returns north of it at u 530.6-532.4
Z_LINK = 19.93              # returns 19.89-19.95 at u 531-532

RTU = dict(u0=497.15, u1=499.15, v0=-128.85, v1=-125.45, top=23.1)      # 121 returns, z p10-p90 22.99-23.11
DUCT = dict(u0=497.4, u1=498.2, v0=V_BAR, v1=-128.85, top=22.55)        # thin line of returns z50 22.53


def edge_e(u):
    for (u0, v0), (u1, v1) in zip(EDGE_E, EDGE_E[1:]):
        if u0 <= u <= u1:
            return v0 + (v1 - v0) * (u - u0) / (u1 - u0)
    return EDGE_E[-1][1]


V = []      # volume specs


def arc_slab(name, us, vlo, vhi, bot, nv, mat, topmat, side0=None, botmat=None):
    """closed solid over u samples `us`, v from vlo(u) to vhi(u) (nv steps), top = arc(v), bottom = bot(u, v).
    Walls (north side strip, end caps) take `mat`; the south (v0) side strip takes `side0` (default: the top material,
    so the vault's south face above the bar-wall strip reads as roof metal, not glass); the bottom takes `botmat`
    (default `mat`)."""
    V.append(dict(kind="slab", name=name, us=list(us), vlo=vlo, vhi=vhi, bot=bot, nv=nv, mat=mat, topmat=topmat,
                  side0=side0 or topmat, botmat=botmat or mat))


def box(name, u0, u1, v0, v1, top, base, mat, topmat=None):
    V.append(dict(kind="box", name=name, ring=[W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)], top=top, base=base,
                  mat=mat, topmat=topmat or mat))


# ---- the room under the vault (walls + vault top) ----
# West entrance (review defect 1, Street View Jul 2015 h140 / h175): the doors and the red-brown pier stand UF_IN, 1.3 m
# behind the west roof edge, under a deep cedar-board soffit; the NW corner is a full-height glass box out at the roof
# edge (its south side glazed too). South of the pier (v < V_PIER, against Resnik's west pavilion) the body stays full.
UF_IN = U_W + 1.3           # recessed entrance plane (doors, pier)
V_DOOR1 = -122.85           # north jamb of the doors = south side of the NW glass box
V_PIER = -126.6             # Resnik's west pavilion north face (pier's south end)
Z_ENTRY_SOFFIT = 20.6       # cedar soffit over the recessed doors (door fascia top 20.65 runs into it)
arc_slab("M_Vault_W", [UF_IN, U_MID], lambda u: V_VAULT_S, lambda u: V_WALL_W, lambda u, v: BASE, 14,
         "MAT_Glass", "MAT_MetalRoof")
arc_slab("M_Vault_SW", [U_W, UF_IN], lambda u: V_VAULT_S, lambda u: V_PIER, lambda u, v: BASE, 4,
         "MAT_BuffBrick", "MAT_MetalRoof")        # against Resnik: only its 0.9 m north face shows in the recess
arc_slab("M_Corner_NW", [U_W, UF_IN], lambda u: V_DOOR1, lambda u: V_WALL_W, lambda u, v: BASE, 4,
         "MAT_Glass", "MAT_MetalRoof", side0="MAT_Glass")
arc_slab("M_Eave_Entry", [U_W, UF_IN], lambda u: V_PIER, lambda u: V_DOOR1, lambda u, v: Z_ENTRY_SOFFIT, 6,
         "MAT_WoodCladding", "MAT_MetalRoof", side0="MAT_WoodCladding")
arc_slab("M_Vault_E", [U_MID, U_E], lambda u: V_VAULT_S, lambda u: V_WALL_E, lambda u, v: BASE, 14,
         "MAT_Glass", "MAT_MetalRoof")
# ---- roof overhangs beyond the glass line (0.35 m roof edge) ----
EAVE_T = 0.35
arc_slab("M_Eave_W", [U_W, U_MID], lambda u: V_WALL_W, lambda u: V_EDGE_W, lambda u, v: arc(v) - EAVE_T, 2,
         "MAT_WoodCladding", "MAT_MetalRoof")          # cedar-tone board soffit (Street View 2015)
_us = [U_MID] + [u for u, _ in EDGE_E[1:]]
arc_slab("M_Eave_E", _us, lambda u: V_WALL_E, edge_e, lambda u, v: arc(v) - EAVE_T, 2,
         "MAT_WoodCladding", "MAT_MetalRoof")
# ---- sunshade beyond the west-half eave ----
box("M_Sunshade_W", U_W + 0.4, U_MID, V_EDGE_W, V_SHADE_W, Z_SHADE, Z_SHADE - 0.1, "MAT_Louvre")   # louvre grid top;
# the facade pass hangs the blades and the steel outriggers under it
# ---- strip along Resnik's bar wall ----
# East of u 513.85 (OSM jog) it is an opaque flat roof (returns 19.53-19.62). West of it the lidar has no returns at
# all over v -131.5..-132.4 and the contractor DSM has a ground-level cell at (448, -265): a glazed skylight strip
# (or an open slot) between the vault and the bar wall. Kept as a closed volume at the same height for the shadow
# proxy; the facade pass decides (MAT_SkylightGlass if Street View / obliques confirm glass).
U_JOG = 513.85
box("M_Skylight_W", U_W, U_JOG, V_BAR, V_VAULT_S, Z_GUTTER, BASE, "MAT_BuffBrick", "MAT_SkylightGlass")   # facade pass:
# dark glazed strip in the Google 3D top-down, no lidar returns -> skylight glass
box("M_Gutter_S", U_JOG, U_E, V_BAR, V_VAULT_S, Z_GUTTER, BASE, "MAT_BuffBrick", "MAT_MetalRoof")
# ---- low link to Resnik's north wing ----
box("M_EastLink", U_E, U_LINK, V_BAR, V_LINK_N, Z_LINK, BASE, "MAT_BuffBrick", "MAT_MetalRoof")
# ---- rooftop unit + duct ----
box("M_RTU", RTU["u0"], RTU["u1"], RTU["v0"], RTU["v1"], RTU["top"], 21.0, "MAT_MetalPanel")
box("M_Duct", DUCT["u0"], DUCT["u1"], DUCT["v0"], DUCT["v1"], DUCT["top"], 19.5, "MAT_MetalPanel")

# =====================================================================================================
# Build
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
    "MAT_MetalRoof": ((0.55, 0.57, 0.58, 1), 0.45, 0.6),      # grey standing-seam vault (same as Gesling's press-box roof)
    "MAT_Glass": ((0.11, 0.14, 0.15, 1), 0.08, 0.2),          # storefront glazing (Resnik's value)
    "MAT_SteelGalv": ((0.66, 0.67, 0.68, 1), 0.45, 0.8),      # outriggers / sunshade (same as Gesling's masts)
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),      # buff brick, same name + value as Resnik House / Gesling
    "MAT_WoodCladding": ((0.55, 0.37, 0.20, 1), 0.7, 0.0),    # cedar-tone soffit boards (shared name + value)
    "MAT_Louvre": ((0.30, 0.31, 0.31, 1), 0.6, 0.3),          # sunshade louvre grid (shared value)
    "MAT_SkylightGlass": ((0.78, 0.82, 0.85, 1), 0.1, 0.1),   # skylight strip along the bar wall (shared value)
    "MAT_MetalPanel": ((0.60, 0.62, 0.63, 1), 0.5, 0.5),      # rooftop unit, duct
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


def finish(name, bm, mats):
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
    return ob


built = []
for vol in V:
    bm = bmesh.new()
    if vol["kind"] == "box":
        ring = vol["ring"]
        mats = [vol["mat"]] + ([vol["topmat"]] if vol["topmat"] != vol["mat"] else [])
        bot = [bm.verts.new((x, y, vol["base"])) for x, y in ring]
        top = [bm.verts.new((x, y, vol["top"])) for x, y in ring]
        bm.faces.new(bot[::-1])
        bm.faces.new(top).material_index = mats.index(vol["topmat"])
        for i in range(4):
            bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    else:
        us, nv = vol["us"], vol["nv"]
        mats = []
        for m in (vol["mat"], vol["topmat"], vol["side0"], vol["botmat"]):
            if m not in mats:
                mats.append(m)
        mi_top, mi_s0, mi_bot = mats.index(vol["topmat"]), mats.index(vol["side0"]), mats.index(vol["botmat"])
        T, B = [], []
        for u in us:
            v0, v1 = vol["vlo"](u), vol["vhi"](u)
            vs = [v0 + (v1 - v0) * k / nv for k in range(nv + 1)]
            T.append([bm.verts.new((*W(u, v), arc(v))) for v in vs])
            B.append([bm.verts.new((*W(u, v), vol["bot"](u, v))) for v in vs])
        nu = len(us)
        for i in range(nu - 1):
            for k in range(nv):
                bm.faces.new((T[i][k], T[i + 1][k], T[i + 1][k + 1], T[i][k + 1])).material_index = mi_top
                bm.faces.new((B[i][k], B[i][k + 1], B[i + 1][k + 1], B[i + 1][k])).material_index = mi_bot
            # side strips along v0 (south) and v1 (north)
            bm.faces.new((B[i][0], B[i + 1][0], T[i + 1][0], T[i][0])).material_index = mi_s0
            bm.faces.new((B[i][nv], T[i][nv], T[i + 1][nv], B[i + 1][nv]))
        # end caps at the first and last u sample
        for i in (0, nu - 1):
            bm.faces.new([B[i][k] for k in range(nv + 1)] + [T[i][k] for k in range(nv, -1, -1)])
    ob = finish(vol["name"], bm, mats)
    built.append((vol["name"], ob["z_base"], ob["z_top"]))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for bl in built:
    print("built", bl)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
