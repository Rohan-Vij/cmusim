# Tartans Pavilion (OSM way/1000419332) facades and roof detail for CMU Sim. Re-runnable:
#   blender -b blender/tartans_pavilion.blend --python blender/reference/tartans_pavilion/src/facades.py
# 1. re-execs massing.py (rebuilds TARTANS_PAVILION_MASSING; no verify / save), 2. rebuilds every other child
# collection of TARTANS_PAVILION, 3. box UVs, 4. lidar check against ref_masked.json, save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View user photosphere Jul 2015 on the south track (40.44278, -79.94031), looking SE / S along the north face:
#     - storefront: tan/beige framed window units (3 lites wide x 5 high, deep beige frames) alternating with plain,
#       nearly frameless glass panels set at an angle (a shallow zig-zag), on a low concrete curb at the top of the bank;
#       a plain glass transom and a grey corrugated metal head band above them, up to the roof soffit;
#     - grey steel I-section outriggers cantilevered at every bay line, tan end caps, carrying the louvred grey
#       sunshade beyond the west half's eave;
#     - NW corner all glass; the main entrance on the west face: a pair of aluminium glass doors under a tan fascia
#       with brown script letters "Tartans", a red-brown horizontal-board wood pier to the south of the doors against
#       Resnik, a cedar-tone board soffit under the roof edge;
#     - on Resnik's west pavilion north face (not this building): red script "Tartans" over grey capitals "PAVILION"
#       on the cast-stone lintel of the white French door (SIGN_1 / SIGN_2 here; the Resnik hero has no sign there).
#   Google 3D (top-down, h172 / h196 obliques): standing seams across the vault (along v) at ~0.5 m, 3-4 light boxes
#     (sunshade bays between outriggers) at the west half's edge, a dark glazed strip along the bar wall (west part),
#     the grey RTU with its duct at the west end.
# Frame R (massing.py): Resnik's grid, u along the bar (ESE), v toward the stadium (NNE).
import json
import math

import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "tartans_pavilion", "TARTANS_PAVILION"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
W, arc, edge_e = MS["W"], MS["arc"], MS["edge_e"]
CR, SR = MS["CR"], MS["SR"]
U_W, U_MID, U_E, U_LINK, U_JOG = MS["U_W"], MS["U_MID"], MS["U_E"], MS["U_LINK"], MS["U_JOG"]
V_BAR, V_VAULT_S, V_EDGE_W, V_SHADE_W, Z_SHADE = MS["V_BAR"], MS["V_VAULT_S"], MS["V_EDGE_W"], MS["V_SHADE_W"], MS["Z_SHADE"]
V_GLASS_W, V_GLASS_E, V_WALL_W, V_WALL_E = MS["V_GLASS_W"], MS["V_GLASS_E"], MS["V_WALL_W"], MS["V_WALL_E"]
V_LINK_N, Z_LINK, Z_GUTTER, EAVE_T, RTU = MS["V_LINK_N"], MS["Z_LINK"], MS["Z_GUTTER"], MS["EAVE_T"], MS["RTU"]
EDGE_E = MS["EDGE_E"]
UF_IN, V_DOOR1, V_PIER, Z_ENTRY_SOFFIT = MS["UF_IN"], MS["V_DOOR1"], MS["V_PIER"], MS["Z_ENTRY_SOFFIT"]
UH = Vector((CR, SR, 0.0))                          # +u in world
VH = Vector((-SR, CR, 0.0))                         # +v in world

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzR(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (shared names / colours)
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


GLASS, ROOFM, GALV, LOUV = "MAT_Glass", "MAT_MetalRoof", "MAT_SteelGalv", "MAT_Louvre"          # from massing.py
WOOD, BRICK, METAL, SKY = "MAT_WoodCladding", "MAT_BuffBrick", "MAT_MetalPanel", "MAT_SkylightGlass"
BEIGE, REDWOOD, CONC, CAST = "MAT_MullionBeige", "MAT_WoodRedBrown", "MAT_Concrete", "MAT_CastStone"
DOOR = "MAT_MetalPanel"                                # link door folded into the RTU / head-band grey (review low 5)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)  # storefront glazing (Resnik's value)
mat(BEIGE, (0.78, 0.70, 0.55), 0.5, 0.2)               # tan/beige storefront frames + fascia over the doors (SV 2015)
mat(REDWOOD, (0.40, 0.20, 0.14), 0.7)                  # red-brown board pier at the west entrance + edging on the curbs (SV 2015)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                     # curb (shared value)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                    # link coping (Resnik's value)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                    # (also SIGN_2: the lintel the word is cut into)
for _old in ("MAT_MetalPanelDark", "MAT_SignPanel"):  # no longer used by this hero
    if _old in bpy.data.materials and bpy.data.materials[_old].users == 0:
        bpy.data.materials.remove(bpy.data.materials[_old])
for n in (GLASS, ROOFM, GALV, LOUV, WOOD, BRICK, METAL, SKY):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ world-space mesh builder (frame R helpers)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def hexa(s, P, m, skip=()):
        """8 corners: bottom ring CCW from above (0-3), top ring above it (4-7); faces: D T 0 1 2 3 (sides)"""
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        faces = {"D": (3, 2, 1, 0), "T": (4, 5, 6, 7), "0": (0, 1, 5, 4), "1": (1, 2, 6, 5), "2": (2, 3, 7, 6),
                 "3": (3, 0, 4, 7)}
        for k, f in faces.items():
            if k not in skip:
                s.f.append(tuple(i + j for j in f))
                s.m.append(s._mi(m))

    def rbox(s, u0, u1, v0, v1, z0, z1, m, skip=()):
        """box in frame R. side faces: 0 = v0 side (south), 1 = u1 side (east), 2 = v1 side (north), 3 = u0 (west)"""
        u0, u1 = min(u0, u1), max(u0, u1)
        v0, v1 = min(v0, v1), max(v0, v1)
        if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
            return
        R = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
        s.hexa([(*p, z0) for p in R] + [(*p, z1) for p in R], m, skip)

    def seg(s, a, b, t, z0, z1, m, skip=()):
        """wall slab of thickness t centred on the frame-R segment a -> b, z0..z1"""
        A, B = Vector((*W(*a), 0)), Vector((*W(*b), 0))
        d = (B - A).normalized()
        n = Vector((-d.y, d.x, 0)) * (t / 2)
        R = [A - n, B - n, B + n, A + n]
        s.hexa([(p.x, p.y, z0) for p in R] + [(p.x, p.y, z1) for p in R], m, skip)

    def prof(s, a, b, t, zbot, ztop, m, n=8):
        """slab along a -> b (frame R) whose bottom / top follow zbot(u, v) / ztop(u, v), n pieces"""
        for k in range(n):
            p = [a[i] + (b[i] - a[i]) * k / n for i in (0, 1)]
            q = [a[i] + (b[i] - a[i]) * (k + 1) / n for i in (0, 1)]
            A, B = Vector((*W(*p), 0)), Vector((*W(*q), 0))
            d = (B - A).normalized()
            o = Vector((-d.y, d.x, 0)) * (t / 2)
            R = [A - o, B - o, B + o, A + o]
            zb = [zbot(*p), zbot(*q), zbot(*q), zbot(*p)]
            zt = [ztop(*p), ztop(*q), ztop(*q), ztop(*p)]
            s.hexa([(r.x, r.y, z) for r, z in zip(R, zb)] + [(r.x, r.y, z) for r, z in zip(R, zt)], m)

    def obj(s, name, cname, collide=True, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        me.validate()
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def curb(mb, u0, u1, v0, v1, zb):
    """concrete curb up to the glass sill with a 0.1 m red-brown edging on top (SV 2015: thin red-brown strip at the
    base of the glass)"""
    mb.rbox(u0, u1, v0, v1, zb, Z_SILL - 0.1, CONC)
    mb.rbox(u0, u1, v0, v1, Z_SILL - 0.1, Z_SILL, REDWOOD, "D")


def soffit(v):
    """underside of the roof edge (eave volumes: arc - EAVE_T)"""
    return arc(v) - EAVE_T


# =====================================================================================================
# NORTH STOREFRONT (stadium side): framed beige units on the glass line, plain glass panels angled back to the
# massing wall (INSET behind), plain transom + grey corrugated head band up to the soffit, concrete curb
# =====================================================================================================
Z_SILL = 17.25            # glass bottom on the curb (SV: curb level with the bank top; DEM 16.8-17.0 at the north edge)
Z_GRID = 20.15            # top of the framed units (SV: a plain glass transom band above them)
Z_HEAD = 20.55            # bottom of the corrugated head band
F_W = 2.3                 # framed unit width (3 lites of ~0.77; SV: plain panels ~half the framed width)
sf = MB()                 # glass, jambs, head band, curb (collide)
sfd = MB()                # frames, mullions, transoms (detail)
bays = []                 # (u0, u1, v_out, v_in) of each framed unit


def framed_unit(u0, u1, vo):
    """beige frame (0.08 face, 0.15 deep) + 3 x 5 grid, glass 0.08 behind the face, transom glass above"""
    gv = vo - 0.08
    sf.rbox(u0, u1, gv - 0.012, gv + 0.012, Z_SILL, Z_HEAD, GLASS)
    fw, d = 0.08, 0.15
    sfd.rbox(u0, u1, vo - d, vo, Z_SILL, Z_SILL + fw, BEIGE, "D")
    sfd.rbox(u0, u1, vo - d, vo, Z_GRID - fw, Z_GRID, BEIGE)
    sfd.rbox(u0, u0 + fw, vo - d, vo, Z_SILL + fw, Z_GRID - fw, BEIGE, "TD")
    sfd.rbox(u1 - fw, u1, vo - d, vo, Z_SILL + fw, Z_GRID - fw, BEIGE, "TD")
    for k in (1, 2):
        x = u0 + (u1 - u0) * k / 3
        sfd.rbox(x - 0.025, x + 0.025, vo - 0.12, vo - 0.02, Z_SILL + fw, Z_GRID - fw, BEIGE, "TD")
    for k in range(1, 5):
        z = Z_SILL + fw + (Z_GRID - Z_SILL - 2 * fw) * k / 5
        sfd.rbox(u0 + fw, u1 - fw, vo - 0.12, vo - 0.02, z - 0.025, z + 0.025, BEIGE, "13")
    bays.append((u0, u1, vo))


def run(u_start, u_end, vo, vi, n_mod, corner=0.0):
    """corner plain panel (flat, width `corner`), then n_mod x [framed unit at vo, jamb back to vi, plain panel angled
    from vi forward to vo]"""
    u = u_start
    if corner:
        sf.rbox(u, u + corner, vo - 0.092, vo - 0.068, Z_SILL, Z_HEAD, GLASS)
        u += corner
    mod = (u_end - u) / n_mod
    for i in range(n_mod):
        u0 = u + i * mod
        framed_unit(u0, u0 + F_W, vo)
        sf.rbox(u0 + F_W - 0.08, u0 + F_W, vi, vo - 0.15, Z_SILL, Z_HEAD, BEIGE, "TD")   # jamb return to the wall
        sf.seg((u0 + F_W, vi + 0.02), (u0 + mod, vo - 0.08), 0.024, Z_SILL, Z_HEAD, GLASS)
        sfd.seg((u0 + mod - 0.01, vo - 0.10), (u0 + mod + 0.01, vo - 0.06), 0.03, Z_SILL, Z_HEAD, BEIGE)  # butt joint
    # head band (corrugated grey metal) on the glass line, from Z_HEAD up into the soffit
    sf.rbox(u_start, u_end, vo - 0.05, vo, Z_HEAD, soffit(vo) + 0.02, METAL)
    for z in (Z_HEAD + 0.18, Z_HEAD + 0.36, Z_HEAD + 0.54):                 # ribs
        if z < soffit(vo) - 0.05:
            sfd.rbox(u_start, u_end, vo, vo + 0.02, z - 0.015, z + 0.015, METAL, "013")
    # concrete curb under the whole zig-zag, 0.15 proud of the glass line
    g = min(gzR(u_start, vo + 0.5), gzR(u_end, vo + 0.5), gzR((u_start + u_end) / 2, vo + 0.5))
    curb(sf, u_start, u_end, vi - 0.02, vo + 0.15, min(g, 16.8) - 0.3)


# west half: NW corner glass (1.4 m) + 4 bays; east half: 5 bays (module 3.86 m). Bay count from the 2015 photosphere
# (8-10 framed units seen along the face) and the 3D oblique; see NOTES.md "Facades".
run(U_W, U_MID, V_GLASS_W, V_WALL_W, 4, corner=1.4)
run(U_MID, U_E, V_GLASS_E, V_WALL_E, 5)
# the step at u 511.3 (east half's glass line 1.35 m north of the west half's): plain glass return + head band
sf.rbox(U_MID - 0.03, U_MID, V_GLASS_W, V_GLASS_E, Z_SILL, Z_HEAD, GLASS)
sf.rbox(U_MID - 0.05, U_MID, V_GLASS_W, V_GLASS_E, Z_HEAD, soffit(V_GLASS_E) + 0.02, METAL)
curb(sf, U_MID - 0.15, U_MID, V_GLASS_W + 0.15, V_GLASS_E + 0.15, 16.5)     # abuts the run curbs (no overlap)

# =====================================================================================================
# OUTRIGGERS + SUNSHADE: grey steel I-section brackets at every bay line (tan end caps); louvre blades under the west
# half's sunshade grid (massing M_Sunshade_W, top 21.25 from the lidar)
# =====================================================================================================
sh = MB()          # outriggers (collide: they are 2 m out at head height... above 20.8, never walked into)
shd = MB()         # blades + end caps (detail)
Z_SH_B = Z_SHADE - 0.1                  # sunshade grid underside (massing)


def outrigger(u, v0, v1, z_top):
    """I-section: flanges 0.14 wide, web 0.02, depth 0.28, from the head band (v0) out to v1, top at z_top"""
    zb = z_top - 0.28
    sh.rbox(u - 0.07, u + 0.07, v0, v1, z_top - 0.025, z_top, GALV)
    sh.rbox(u - 0.07, u + 0.07, v0, v1, zb, zb + 0.025, GALV)
    sh.rbox(u - 0.012, u + 0.012, v0, v1, zb + 0.025, z_top - 0.025, GALV, "TD")
    shd.rbox(u - 0.09, u + 0.09, v1, v1 + 0.04, zb - 0.03, z_top + 0.01, BEIGE)              # tan end plate


west_out = [U_W + 0.5] + [U_W + 1.4 + i * (U_MID - U_W - 1.4) / 4 for i in range(1, 4)] + [U_MID - 0.1]
for u in west_out:
    outrigger(u, V_GLASS_W, V_SHADE_W - 0.05, Z_SH_B)
# blades: 6 per bay, vertical 0.02 x 0.2 fins along u under the grid
for a, b in zip(west_out, west_out[1:]):
    for k in range(6):
        v = V_EDGE_W + 0.08 + (V_SHADE_W - V_EDGE_W - 0.16) * k / 5
        shd.rbox(a + 0.07, b - 0.07, v - 0.012, v + 0.012, Z_SH_B - 0.2, Z_SH_B, LOUV, "13")
    shd.rbox(a + 0.07, b - 0.07, V_EDGE_W, V_EDGE_W + 0.03, Z_SH_B - 0.22, Z_SH_B, GALV)    # inner rail
    shd.rbox(a + 0.07, b - 0.07, V_SHADE_W - 0.03, V_SHADE_W, Z_SH_B - 0.22, Z_SH_B, GALV)  # outer rail
# east half: the roof edge itself runs out over the glass; shorter brackets under the soffit at the bay lines
mod_e = (U_E - U_MID) / 5
for i in range(1, 6):
    u = U_MID + i * mod_e - (0.1 if i == 5 else 0.0)
    outrigger(u, V_GLASS_E, edge_e(u) - 0.1, soffit(edge_e(u)) - 0.02)

# =====================================================================================================
# WEST FACE (review defect 1, SV Jul 2015 h140 / h175): the NW corner is a full-height glass box out at the roof edge
# (u 495.6, v -122.85 .. glass line) with a glass return along its south side; the main entrance (a pair of aluminium
# glass doors under a grey corrugated fascia with the raised "Tartans" script) and the red-brown board pier against
# Resnik stand UF_IN (1.3 m back) under the cedar-board soffit of M_Eave_Entry; grey metal fascia round the roof edge
# =====================================================================================================
wf = MB()
wfd = MB()
UF = U_W                                   # roof edge / NW glass box face
V_DOOR0 = -124.75                          # door opening v -124.75 .. V_DOOR1 (2 leaves of 0.95)
z_door = gzR(UF_IN - 0.5, (V_DOOR0 + V_DOOR1) / 2) + 0.05
Z_DHEAD, Z_FASC0 = 19.75, 19.85
# NW glass box: west face + south return, on a curb (abutting curbs, no coplanar overlap)
wf.rbox(UF - 0.06, UF - 0.035, V_DOOR1, V_GLASS_W, Z_SILL, Z_HEAD, GLASS)
wf.rbox(UF - 0.06, UF_IN, V_DOOR1 - 0.035, V_DOOR1 - 0.01, Z_SILL, Z_HEAD, GLASS)
curb(wf, UF - 0.15, UF, V_DOOR1, V_GLASS_W + 0.15, 16.5)
curb(wf, UF - 0.15, UF_IN, V_DOOR1 - 0.15, V_DOOR1, 16.5)
wfd.rbox(UF - 0.09, UF - 0.03, V_GLASS_W - 0.03, V_GLASS_W + 0.0, Z_SILL, Z_HEAD, BEIGE)      # corner joint posts
wfd.rbox(UF - 0.09, UF - 0.03, V_DOOR1 - 0.06, V_DOOR1, Z_SILL, Z_HEAD, BEIGE)
wfd.rbox(UF_IN - 0.06, UF_IN, V_DOOR1 - 0.06, V_DOOR1, Z_SILL, Z_HEAD, BEIGE)
# head of the glass box: metal band from Z_HEAD up into the eave / entry soffit (west face and south return)
wf.rbox(UF - 0.05, UF, V_DOOR1, V_GLASS_W, Z_HEAD, Z_HEAD + 0.1, METAL)
wf.rbox(UF - 0.05, UF_IN, V_DOOR1 - 0.04, V_DOOR1, Z_HEAD, Z_ENTRY_SOFFIT + 0.02, METAL)
# doors at the recessed plane: aluminium frames, glass leaves, transom, pull handles
DF = UF_IN
wf.rbox(DF - 0.10, DF - 0.08, V_DOOR0, V_DOOR1 - 0.035, z_door, Z_DHEAD, GLASS)
for a, b in ((V_DOOR0, V_DOOR0 + 0.08), (V_DOOR1 - 0.115, V_DOOR1 - 0.035),
             ((V_DOOR0 + V_DOOR1) / 2 - 0.04, (V_DOOR0 + V_DOOR1) / 2 + 0.04)):
    wfd.rbox(DF - 0.14, DF - 0.02, a, b, z_door, Z_DHEAD, BEIGE, "D")
for z in (z_door, z_door + 2.3, Z_DHEAD - 0.08):
    wfd.rbox(DF - 0.14, DF - 0.02, V_DOOR0, V_DOOR1 - 0.035, z, z + 0.08, BEIGE)
for v in ((V_DOOR0 + V_DOOR1) / 2 - 0.15, (V_DOOR0 + V_DOOR1) / 2 + 0.15):
    wfd.rbox(DF - 0.2, DF - 0.14, v - 0.02, v + 0.02, z_door + 0.9, z_door + 1.9, METAL)            # pull handles
wf.rbox(DF - 0.06, DF, V_DOOR0, V_DOOR1 - 0.035, Z_DHEAD, Z_FASC0, METAL)
# grey corrugated fascia over the doors, up into the cedar soffit (review defect 3); the script letters are SIGN_3
wf.rbox(DF - 0.12, DF, V_DOOR0 - 0.05, V_DOOR1 - 0.035, Z_FASC0, Z_ENTRY_SOFFIT + 0.05, METAL)
for z in (Z_FASC0 + 0.05, Z_ENTRY_SOFFIT - 0.05):                                              # ribs above / below the letters
    wfd.rbox(DF - 0.14, DF - 0.12, V_DOOR0 - 0.05, V_DOOR1 - 0.035, z - 0.015, z + 0.015, METAL, "1")
# red-brown board pier at the recessed plane, Resnik's wall to the doors, 0.35 proud, up into the soffit; board
# joints every 0.3 m
PIER_O = UF_IN - 0.35
g_p = gzR(UF_IN - 1.0, -125.6)
wf.rbox(PIER_O, UF_IN, V_PIER, V_DOOR0 - 0.05, g_p - 0.3, Z_ENTRY_SOFFIT + 0.15, REDWOOD)
z = g_p + 0.3
while z < Z_ENTRY_SOFFIT - 0.1:
    wfd.rbox(PIER_O - 0.012, PIER_O, V_PIER + 0.02, V_DOOR0 - 0.07, z - 0.008, z + 0.008, REDWOOD, "1")
    z += 0.3
# cedar soffit boards (joints across the recess every 0.15 m: thin battens under M_Eave_Entry)
v = V_PIER + 0.15
while v < V_DOOR1 - 0.05:
    wfd.rbox(UF + 0.02, DF - 0.12, v - 0.01, v + 0.01, Z_ENTRY_SOFFIT - 0.012, Z_ENTRY_SOFFIT, WOOD, "T")
    v += 0.15
# metal end fascia over the NW glass box: Z_HEAD .. arc, from the box's south side out to the roof edge (eave end too)
wf.prof((UF - 0.04, V_DOOR1), (UF - 0.04, V_EDGE_W), 0.05, lambda u, v: Z_HEAD + 0.1, lambda u, v: arc(v) + 0.03,
        ROOFM, n=4)

# =====================================================================================================
# EAST END (u 530.6): metal skin over the vault end above the link roof, glass end wall into the open alcove, the
# link's north face (steel door, coping)
# =====================================================================================================
ef = MB()
efd = MB()
UE = U_E
ef.prof((UE + 0.025, V_VAULT_S), (UE + 0.025, V_LINK_N), 0.05, lambda u, v: Z_LINK, lambda u, v: arc(v) + 0.03, ROOFM, n=8)
ef.prof((UE + 0.025, V_LINK_N), (UE + 0.025, edge_e(UE)), 0.05, lambda u, v: Z_HEAD,
        lambda u, v: arc(v) + 0.03, ROOFM, n=3)
ef.rbox(UE + 0.03, UE + 0.06, V_LINK_N, V_GLASS_E, Z_SILL, Z_HEAD, GLASS)
curb(ef, UE, UE + 0.15, V_LINK_N, V_GLASS_E + 0.15, 16.5)
for v in (V_LINK_N + 0.02, -120.5, V_GLASS_E - 0.02):
    efd.rbox(UE + 0.03, UE + 0.10, v - 0.03, v + 0.03, Z_SILL, Z_HEAD, BEIGE)
# link north face (v -121.65): steel door, cast-stone coping round the flat roof edge
g_l = gzR(531.5, V_LINK_N + 0.5)
ef.rbox(530.95, 532.05, V_LINK_N, V_LINK_N + 0.04, g_l + 0.02, g_l + 2.2, DOOR)
ef.rbox(530.85, 532.15, V_LINK_N, V_LINK_N + 0.05, g_l + 2.2, g_l + 2.32, CAST)
ef.rbox(UE + 0.06, U_LINK, V_LINK_N - 0.25, V_LINK_N + 0.05, Z_LINK - 0.15, Z_LINK + 0.08, CAST)

# =====================================================================================================
# ROOF: standing seams across the vault (along v, ~0.55 m), grey fascia along the roof edges, skylight mullions,
# louvres on the RTU's north face
# =====================================================================================================
rf = MB()           # fascia (collide)
rd = MB()           # seams, mullions, louvres (detail)


def seam(u, v0, v1, n):
    """rib 0.04 wide x 0.045 high following the arc from v0 to v1 (open strip: top + 2 sides + end caps)"""
    vs = [v0 + (v1 - v0) * k / n for k in range(n + 1)]
    L = [Vector((*W(u - 0.02, v), arc(v))) for v in vs]
    R = [Vector((*W(u + 0.02, v), arc(v))) for v in vs]
    up = Vector((0, 0, 0.045))
    i = len(rd.v)
    for a, b in zip(L, R):
        rd.v += [tuple(a), tuple(b), tuple(a + up), tuple(b + up)]
    mi = rd._mi(ROOFM)
    for k in range(n):
        p, q = i + 4 * k, i + 4 * (k + 1)
        for f in ((p + 2, q + 2, q + 3, p + 3), (p, q, q + 2, p + 2), (p + 1, p + 3, q + 3, q + 1)):
            rd.f.append(f)
            rd.m.append(mi)
    for p, flip in ((i, True), (i + 4 * n, False)):
        f = (p, p + 1, p + 3, p + 2)
        rd.f.append(f[::-1] if not flip else f)
        rd.m.append(mi)


u = U_W + 0.3
while u < U_E - 0.2:
    v_end = V_EDGE_W if u < U_MID else edge_e(u)
    seam(u, V_VAULT_S + 0.05, v_end - 0.03, 12)
    u += 0.55
# roof-edge fascia (grey metal, 0.4 deep, wraps the eave edge) - west half straight, east half along the curved edge
rf.prof((U_W - 0.02, V_EDGE_W + 0.02), (U_MID, V_EDGE_W + 0.02), 0.04, lambda u, v: soffit(V_EDGE_W) - 0.05,
        lambda u, v: arc(V_EDGE_W) + 0.04, ROOFM, n=1)
for (ua, va), (ub, vb) in zip(EDGE_E, EDGE_E[1:]):
    rf.prof((ua, va + 0.02), (ub, vb + 0.02), 0.04, lambda u, v: soffit(v) - 0.05, lambda u, v: arc(v) + 0.04,
            ROOFM, n=1)
# west roof edge over the recessed entrance: grey fascia wrapping the end of M_Eave_Entry (review defect 1)
rf.prof((U_W - 0.02, V_PIER), (U_W - 0.02, V_DOOR1), 0.04, lambda u, v: Z_ENTRY_SOFFIT - 0.05,
        lambda u, v: arc(v) + 0.04, ROOFM, n=4)
# end of the east eave seen over the west half (u 511.3, v -120.05 .. -118.1)
rf.prof((U_MID - 0.02, V_EDGE_W), (U_MID - 0.02, EDGE_E[0][1] + 0.04), 0.04, lambda u, v: soffit(v) - 0.05,
        lambda u, v: arc(v) + 0.04, ROOFM, n=2)
# skylight strip mullions (aluminium) every ~1.2 m across the glazed strip, a frame along its edges
n_sk = int(round((U_JOG - U_W) / 1.2))
for k in range(n_sk + 1):
    x = U_W + 0.05 + (U_JOG - U_W - 0.1) * k / n_sk
    rd.rbox(x - 0.03, x + 0.03, V_BAR + 0.1, V_VAULT_S, Z_GUTTER, Z_GUTTER + 0.06, METAL, "D")
rd.rbox(U_W + 0.05, U_JOG, V_VAULT_S - 0.08, V_VAULT_S, Z_GUTTER, Z_GUTTER + 0.08, METAL, "D")
# RTU: louvre blades on the north face
for k in range(7):
    z = 21.95 + k * 0.14
    rd.rbox(RTU["u0"] + 0.1, RTU["u1"] - 0.1, RTU["v1"], RTU["v1"] + 0.05, z, z + 0.05, LOUV, "D")

# ------------------------------------------------------------------ objects
sf.obj("F_Storefront_N", "FACADE_N")
sfd.obj("F_Storefront_frames_detail", "FRAME_DETAIL", collide=False)
sh.obj("F_Outriggers", "FACADE_N")
shd.obj("F_Sunshade_blades_detail", "SUNSHADE_DETAIL", collide=False)
wf.obj("F_West_entrance", "FACADE_W")
wfd.obj("F_West_entrance_detail", "FRAME_DETAIL", collide=False)
ef.obj("F_East_end", "FACADE_E")
efd.obj("F_East_end_detail", "FRAME_DETAIL", collide=False)
rf.obj("F_Roof_fascia", "ROOFS")
rd.obj("F_Roof_seams_detail", "ROOF_DETAIL", collide=False)


# ------------------------------------------------------------------ signs: flat plates, open on the wall side (so
# the runtime draws the outward face), wording in the custom property `text`; style at integrate (data/signs.json)
def sign(name, corners_lo, corners_hi, text, cname, m):
    """plate between two frame-R rectangles: corners_lo = (u0, u1, v0, v1, z0, z1) and the face to skip; the plate
    takes the material of the surface the letters are on (style background none at integrate)"""
    u0, u1, v0, v1, z0, z1 = corners_lo
    mb = MB()
    mb.rbox(u0, u1, v0, v1, z0, z1, m, skip=corners_hi)
    ob = mb.obj(name, cname, collide=False)
    ob["text"] = text
    return ob


# SIGN_1 / SIGN_2: on Resnik's west pavilion north face (brick face v -126.45; French-door lintel 20.70-20.98, proud to
# v -126.39; Resnik's facades.py PavW_N), over the white French door at u 490.35-492.25. Street View Jul 2015.
# Review defect 2: red script applied straight onto the buff brick (plate = brick, closed on the wall at v -126.45),
# "PAVILION" cut into the cast-stone lintel (plate = cast stone).
sign("SIGN_1", (489.85, 492.75, -126.45, -126.36, 21.00, 21.56), ("0",), "Tartans", "SIGNS", BRICK)
sign("SIGN_2", (490.35, 492.25, -126.385, -126.365, 20.75, 20.93), ("0",), "PAVILION", "SIGNS", CAST)
# SIGN_3 (review defect 3): light wood-tone raised script on the grey corrugated fascia over the recessed west doors
# (fascia face u UF_IN - 0.12)
sign("SIGN_3", (UF_IN - 0.14, UF_IN - 0.12, V_DOOR0 + 0.25, V_DOOR1 - 0.25, 19.98, 20.48), ("1",), "Tartans", "SIGNS",
     METAL)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(top):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3m = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify (masked reference), save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
