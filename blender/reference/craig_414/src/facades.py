# S Craig St storefront: 414 Rose Tea Cafe + 412 "1942 Tacos y Tequila" (OSM way/324870282, building=yes, NOT CMU):
# facades and roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_414.blend \
#       --python blender/reference/craig_414/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_414_MASSING, no verify / save), then
#    - rebuilds M_Main with its front wall at u 20.90 (the storefront plane) instead of 21.20: the storefronts sit
#      ~0.3 m back under the grey siding sign band, which overhangs them (Street View: the brick piers' side faces and
#      the band's soffit show in every oblique);
#    - rebuilds M_Fascia (the siding band, u 20.55..21.18) down to its real bottom edge at Z 8.75, so it overhangs the
#      recessed storefronts. The lidar footprint and roof heights are unchanged (the band still ends at u 21.18);
#    - repaints the massing walls MAT_PaintedMasonry (rear block, party walls, notch); MAT_Brick is now only the red
#      brick piers of the front.
# 2. rebuilds every other child collection of CRAIG_414 (FACADE_E, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026 from the east kerb of
# S Craig St: the 411 S Craig pano (frontal, heading 262, pitch 0, fov 50: heights from a linear fit on the sidewalk
# 4.97 and the band top 10.42 at the middle pier, 63.5 px/m), the 416 S Craig pano (heading 305: the piers' stepped
# sides, the recess, the ROSE TEA CAFE sign), and the pano north of 411 (heading 230: the 412 sign through the tree).
#   EAST (S Craig St front), south to north:
#   - red brick pier v -0.25..-0.02 (our half of the Subway / Rose Tea pier), stepped: 0.40 m proud to the band
#     bottom (8.75), 0.34 m above it;
#   - 414 Rose Tea Cafe v -0.02..4.68: dark kick base to 5.41, two shop windows (mullion v 1.69) with a menu board in
#     the south one, glass door v 3.38..4.28 with a "414" transom, glass sidelight to 4.66, dark header 7.65..7.93,
#     the lit pale-green clerestory 7.93..8.70;
#   - red brick pier v 4.68..5.16;
#   - 412 v 5.16..9.50 (vacant): one big pane papered over, glass door v 7.88..8.64 ("412" on the glass, papered),
#     a sidelight boarded with plywood, dark header 7.62..7.90, dark transom glass 7.90..8.70;
#   - red brick pier v 9.50..10.00 (a small black box on it);
#   - the siding band (grey horizontal lap siding) Z 8.75..10.42 across the whole front with a light cap; signs
#     ROSE TEA / CAFE + "Taiwanese Style Cuisine" over 414 and the black "1942 TACOS Y TEQUILA" banner over 412.
#   SOUTH / NORTH: party walls (Subway's roof continues ours; Caliban's roof is ~1 m lower): massing faces.
#   WEST (rear, car park) and the NW notch: plain painted block, no openings seen: massing faces (no proud skin, as at
#   craig_410, so the verify's model-only count stays 0), with a metal roof-edge flashing.
#   ROOF: dark membrane, light coping on the band and the N parapet, RTU louvres / fan grilles, vent rain caps.
# Frames: G = building grid (massing.py): u east (toward S Craig St), v north, TH 4.7 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_414", "CRAIG_414"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
W_, E_, S_, N_ = MS["W_"], MS["E_"], MS["S_"], MS["N_"]
NU, NV = MS["NOTCH_U"], MS["NOTCH_V"]
Z_BASE, hb = MS["Z_BASE"], MS["hb"]
roof, dem_at = MS["roof"], MS["dem_at"]
FASCIA_U0, FASCIA_TOP = MS["FASCIA_U0"], MS["FASCIA_TOP"]
Z_BAND_TOP = Z(FASCIA_TOP)                          # 10.42


def rz(u, v):
    """world Z of the roof membrane at grid (u, v)"""
    return Z(roof(u, v))


OFF, GW = 0.12, 0.02                   # skin / glass plane (w, metres outward of the massing wall)
UF = 20.90                             # storefront plane (new M_Main front)
Z_BAND0 = 8.75                         # siding band bottom (soffit)
W_BAND = (E_ - 0.02) - UF              # band face, w = 0.28
W_PIER_LO, W_PIER_HI = 0.40, 0.34      # pier faces below / above the band bottom

BRICK, MASON, SIDING, MEMB, METAL = "MAT_Brick", "MAT_PaintedMasonry", "MAT_SidingGrey", "MAT_RoofMembraneDark", \
    "MAT_MetalGrey"
GLASS, GREEN, DARK, COPING = "MAT_GlassDark", "MAT_GlassLitGreen", "MAT_MullionDark", "MAT_MetalCoping"
SIGND, SIGNW, PAPER, PLY = "MAT_SignDark", "MAT_SignWhite", "MAT_PaperKraft", "MAT_Plywood"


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


mat(BRICK, (0.47, 0.20, 0.14), 0.85)                      # red-orange brick piers (Street View)
mat(MASON, (0.30, 0.29, 0.28), 0.85)                      # dark painted block: rear and party walls (Google 3D)
mat(SIDING, (0.70, 0.70, 0.68), 0.75)                     # light grey lap siding of the sign band
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark shop glazing (shared)
mat(GREEN, (0.62, 0.66, 0.30), 0.15, 0.0, cull=False)     # Rose Tea clerestory: glass over the lit pale-green wall
mat(DARK, (0.13, 0.13, 0.14), 0.45, 0.5)                  # dark bronze storefront frames, header (shared)
mat(COPING, (0.78, 0.78, 0.76), 0.5, 0.5)                 # light metal coping (shared)
mat(SIGND, (0.07, 0.07, 0.08), 0.5)                       # black sign panel (shared)
mat(SIGNW, (0.90, 0.91, 0.91), 0.5)                       # white sign strip / menu board (shared)
mat(PAPER, (0.66, 0.57, 0.42), 0.9)                       # kraft paper taped in the vacant 412's windows
mat(PLY, (0.60, 0.46, 0.30), 0.85)                        # plywood board in the 412 sidelight
for n in (MEMB, METAL):
    assert n in bpy.data.materials, n                     # from massing.py

# ------------------------------------------------------------------ 1. massing edits
mcoll = bpy.data.collections[TOP + "_MASSING"]


def drop(name):
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)


drop("M_Main")
POLY2 = [(W_(S_), S_), (UF, S_), (UF, N_), (NU, N_), (NU, NV), (W_(NV), NV)]
MS["prism"]("M_Main", POLY2, hb, roof, [MASON, MEMB], side_mat=0, top_mat=1)
drop("M_Fascia")
MS["prism"]("M_Fascia", MS["rect"](FASCIA_U0, E_ - 0.02, S_ + 0.02, N_ - 0.02), Z_BAND0 - H0, FASCIA_TOP, [SIDING])
for o in mcoll.objects:                                   # walls of the wedge / parapet: painted block
    for i, m in enumerate(o.data.materials):
        if m and m.name == "MAT_Brick":
            o.data.materials[i] = bpy.data.materials[MASON]

# ------------------------------------------------------------------ 2. clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
        s.m.append(s._mi(m))

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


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


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)


def frame(W, a, b, za, zt, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=(), m=DARK):
    """window / door frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def glass_opening(W, a, b, za, zt, m_frame=DARK, fw=0.06, bars_z=(), bars_s=(), gm=GLASS):
    """fixed shop glazing a..b, za..zt: glass at GW, frame on it (the piers / header / kick form the reveals)"""
    W.rect_w(W.mb, a, b, za, zt, GW, gm)
    frame(W, a, b, za, zt, fw=fw, bars_z=bars_z, bars_s=bars_s, m=m_frame)


def threshold(W, a, b, zs):
    W.box(W.mb, a, b, 0.0, 0.10, zs - 0.06, zs + 0.01, DARK, "FTLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m, w0, d):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNESW"):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    if "T" in sides:
        mb.face(t, (0, 0, 1), m)
    if "D" in sides:
        mb.face(b[::-1], (0, 0, -1), m)
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


# ------------------------------------------------------------------ the S Craig St sidewalk (DEM 0.8 m out of the piers)
def walk(v):
    return dem_at(*G(UF + W_PIER_LO + 0.8, v))


_TER = bpy.data.objects.get("REF_terrain")         # the sim's ground surface (REF, never exported)
_TBVH = None
if _TER is not None:
    from mathutils.bvhtree import BVHTree
    _TBVH = BVHTree.FromObject(_TER, bpy.context.evaluated_depsgraph_get())


def ground_z(u, v):
    """REF_terrain height at grid (u, v) (falls back to the 1 m lidar DEM)"""
    if _TBVH is not None:
        M = _TER.matrix_world
        Mi = M.inverted()
        hit = _TBVH.ray_cast(Mi @ Vector((*G(u, v), 100.0)), (Mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if hit[0] is not None:
            return (M @ hit[0]).z
    return dem_at(*G(u, v))


def sill(a, b):
    """door sill: the highest ground at the glass line (u UF+0.05..UF+0.40) across the doorway + 0.01
    (review: sampling the DEM 1.2 m out buried the thresholds 3-5 cm, the sidewalk falls toward the kerb)"""
    return round(max(ground_z(UF + du, v) for du in (0.05, 0.40) for v in (a, (a + b) / 2, b)) + 0.01, 3)


# ================================================================== EAST: the S Craig St front
E = Wall("E", (UF, S_), (UF, N_), "E")
se = lambda v: v - S_


def pier(v0, v1, inset_l, inset_r):
    """red brick pier, stepped: full width / 0.40 proud to the band bottom, inset / 0.34 proud above (through the band)"""
    a, b = se(v0), se(v1)
    E.box(E.mb, a, b, 0.0, W_PIER_LO, Z_BASE, Z_BAND0, BRICK, "FTLR")
    E.box(E.mb, a + inset_l, b - inset_r, W_BAND, W_PIER_HI, Z_BAND0, Z_BAND_TOP, BRICK, "FLR")


pier(S_, -0.02, 0.0, 0.04)
pier(4.68, 5.16, 0.04, 0.04)
pier(9.50, N_, 0.04, 0.0)
# small black box (light / camera housing) on the north pier
E.box(E.db, se(9.62), se(9.82), W_PIER_LO, W_PIER_LO + 0.12, 6.35, 6.62, DARK, "FTDLR")

# band soffit trim: the dark line along the siding's bottom edge
E.box(E.db, se(S_), se(N_), W_BAND - 0.01, W_BAND + 0.015, Z_BAND0 - 0.04, Z_BAND0 + 0.03, DARK, "FTD")
# lap siding: shadow lines across the band face between the piers (exposure 0.17 m)
for v0, v1 in ((-0.02 + 0.04, 4.68 - 0.04), (5.16 + 0.04, 9.50 - 0.04)):
    z = Z_BAND0 + 0.17
    while z < Z_BAND_TOP - 0.10:
        E.box(E.db, se(v0), se(v1), W_BAND, W_BAND + 0.012, z - 0.02, z, SIDING, "FD")
        z += 0.17
# light cap over the band and the piers (the coping in Street View)
E.box(E.mb, se(S_), se(N_), (FASCIA_U0 - 0.02) - UF, W_PIER_HI + 0.03, Z_BAND_TOP, Z_BAND_TOP + 0.06, COPING, "FBTD")

# ---- 414 Rose Tea Cafe, v -0.02..4.68
R0, R1 = -0.02, 4.68
Z_RK, Z_RH0, Z_RH1, Z_RT1 = 5.41, 7.65, 7.93, 8.70      # kick top, header bottom / top, clerestory head
solid_kick = lambda a, b, zt: E.box(E.mb, a, b, 0.0, 0.06, Z_BASE, zt, DARK, "FTLR")
solid_kick(se(R0), se(3.32), Z_RK)
glass_opening(E, se(R0), se(3.32), Z_RK, Z_RH0, fw=0.06, bars_s=[se(1.69)])
# menu board inside the south window (the big printed board, read as a white panel)
E.box(E.db, se(0.08), se(1.60), GW + 0.004, GW + 0.012, Z_RK + 0.06, Z_RH0 - 0.12, SIGNW, "F")
# door + sidelight
RD = (3.38, 4.28)
zs = sill(*RD)
a, b = se(RD[0]), se(RD[1])
E.box(E.mb, se(3.32), a, 0.0, 0.08, Z_BASE, Z_RH0, DARK, "FTLR")                    # jamb post
E.box(E.mb, b, se(4.32), 0.0, 0.08, Z_BASE, Z_RH0, DARK, "FTLR")
E.rect_w(E.mb, a, b, zs, 7.40, 0.03, GLASS)
frame(E, a, b, zs, 7.40, fw=0.09, w=0.03, m=DARK)
E.box(E.db, a + 0.09, b - 0.09, 0.03, 0.07, zs + 0.06, zs + 0.24, DARK, "FTD")     # bottom rail
E.box(E.db, b - 0.17, b - 0.14, 0.08, 0.14, zs + 0.85, zs + 1.25, DARK, "FTDLR")   # pull
glass_opening(E, a, b, 7.40, Z_RH0, fw=0.05)                                        # transom ("414")
threshold(E, a, b, zs)
E.box(E.mb, a, b, 0.0, 0.06, Z_BASE, zs - 0.06, DARK, "F")                          # under the threshold
solid_kick(se(4.32), se(R1), 5.05)
glass_opening(E, se(4.32), se(R1), 5.05, Z_RH0, fw=0.05)                            # sidelight
# header + clerestory (the lit pale-green wall shows through it)
E.box(E.mb, se(R0), se(R1), 0.0, 0.10, Z_RH0, Z_RH1, DARK, "FTD")
glass_opening(E, se(R0), se(R1), Z_RH1, Z_RT1, fw=0.05, gm=GREEN)
E.box(E.mb, se(R0), se(R1), 0.0, 0.05, Z_RT1, Z_BAND0, DARK, "FD")

# ---- 412 (vacant, "1942 Tacos y Tequila"), v 5.16..9.50
T0, T1 = 5.16, 9.50
Z_TK, Z_TH0, Z_TH1, Z_TT1 = 5.32, 7.62, 7.90, 8.70
solid_kick(se(T0), se(7.83), Z_TK)
glass_opening(E, se(T0), se(7.83), Z_TK, Z_TH0, fw=0.06)
# kraft paper taped inside the big pane (three sheets) and the door
for v0, v1, z0, z1 in ((5.25, 6.01, 6.23, 7.43), (6.09, 6.81, 6.01, 7.40), (6.97, 7.71, 5.98, 7.33),
                       (7.95, 8.57, 6.42, 7.24)):
    w0 = GW + 0.006 if v0 < 7.88 else 0.040          # the door sheet sits on the door glass (w 0.03): 10 mm clear
    E.box(E.db, se(v0), se(v1), w0, w0 + 0.006, z0, z1, PAPER, "F")
TD = (7.88, 8.64)
zs = sill(*TD)
a, b = se(TD[0]), se(TD[1])
E.box(E.mb, se(7.83), a, 0.0, 0.08, Z_BASE, Z_TH0, DARK, "FTLR")
E.box(E.mb, b, se(8.69), 0.0, 0.08, Z_BASE, Z_TH0, DARK, "FTLR")
E.rect_w(E.mb, a, b, zs, Z_TH0, 0.03, GLASS)
frame(E, a, b, zs, Z_TH0, fw=0.09, w=0.03, m=DARK)
E.box(E.db, a + 0.09, b - 0.09, 0.03, 0.07, zs + 0.06, zs + 0.24, DARK, "FTD")
E.box(E.db, b - 0.17, b - 0.14, 0.08, 0.14, zs + 0.85, zs + 1.25, DARK, "FTDLR")
threshold(E, a, b, zs)
E.box(E.mb, a, b, 0.0, 0.06, Z_BASE, zs - 0.06, DARK, "F")
solid_kick(se(8.69), se(T1), Z_TK)
glass_opening(E, se(8.69), se(T1), Z_TK, Z_TH0, fw=0.06)                            # sidelight ...
E.box(E.db, se(8.74), se(9.45), GW + 0.006, GW + 0.014, Z_TK + 0.08, Z_TH0 - 0.08, PLY, "F")   # ... boarded
E.box(E.mb, se(T0), se(T1), 0.0, 0.10, Z_TH0, Z_TH1, DARK, "FTD")
glass_opening(E, se(T0), se(T1), Z_TH1, Z_TT1, fw=0.05)
E.box(E.mb, se(T0), se(T1), 0.0, 0.05, Z_TT1, Z_BAND0, DARK, "FD")

# ---- signs (wording read in Street View, Sep 2026)
sign(E, "SIGN_1", se(0.95), se(3.70), 9.25, 10.12, "ROSE TEA\nCAFE", SIDING, W_BAND, 0.02)
sign(E, "SIGN_2", se(1.27), se(3.29), 8.95, 9.20, "Taiwanese Style Cuisine", SIGNW, W_BAND, 0.04)
sign(E, "SIGN_3", se(6.12), se(8.46), 9.21, 10.23, "1942\n^TACOS Y TEQUILA", SIGND, W_BAND, 0.08)
sign(E, "SIGN_4", se(3.55), se(4.11), 7.45, 7.61, "414", DARK, 0.075, 0.01)
sign(E, "SIGN_5", se(8.08), se(8.44), 7.30, 7.46, "412", DARK, 0.045, 0.008)
emit_wall(E)


# ================================================================== ROOFS
RM = MB()
# light coping on the N parapet (the band's cap is part of the facade)
PU0, PU1 = NU + 0.02, FASCIA_U0 - 0.01
PV0, PV1 = N_ - MS["NPARA_W"], N_ - 0.02
pz = lambda u, v: rz(u, v) + MS["NPARA_UP"]          # the parapet top (massing.py: roof(u, v) + NPARA_UP, planar)


def sloped_box(mb, u0, u1, v0, v1, zf, d0, d1, m):
    """closed box over grid rect u0..u1 x v0..v1 whose bottom / top follow zf(u, v) + d0 / d1 per corner (planar)"""
    C = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    b = [Vector((*G(u, v), zf(u, v) + d0)) for u, v in C]
    t = [Vector((*G(u, v), zf(u, v) + d1)) for u, v in C]
    mb.face(t, (0, 0, 1), m)
    mb.face(b[::-1], (0, 0, -1), m)
    ctr = sum(b, Vector((0, 0, 0))) / 4
    for i in range(4):
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - ctr
        mb.face([b[i], b[j], t[j], t[i]], Vector((c.x, c.y, 0)), m)


# one sloped coping solid sitting on the sloped parapet top (review: 4 flat segments left 0.11 m daylight slits)
sloped_box(RM, PU0 - 0.015, PU1 + 0.005, PV0 - 0.03, PV1 + 0.005, pz, -0.03, 0.03, COPING)   # ends lapped
emit(RM, "F_Roofs", "ROOFS")

RD_ = MB()
# metal roof-edge flashing on the rear wall (flush; no proud skin on the rear, see header)
Ww = Wall("W", (W_(NV), NV), (W_(S_), S_), "W")
WV1 = MS["WEDGE_V1"]
s_of = lambda v: Ww.L * (NV - v) / (NV - S_)            # wall station of grid v (the rear wall is straight)
z_rear = lambda v, wedge: Z(MS["wedge"](W_(v), v)) if wedge else rz(W_(v), v)


def flash(sa, sb, za, zb):
    """sloped flashing strip s sa..sb whose top runs from za to zb (+0.02), 0.20 deep, 15 mm proud"""
    Ww.quad(RD_, [(sa, 0.015, za - 0.18), (sb, 0.015, zb - 0.18), (sb, 0.015, zb + 0.02), (sa, 0.015, za + 0.02)],
            (0, 1, 0), METAL)
    Ww.quad(RD_, [(sa, 0.0, za + 0.02), (sb, 0.0, zb + 0.02), (sb, 0.015, zb + 0.02), (sa, 0.015, za + 0.02)],
            (0, 0, 1), METAL)


# split at the wedge's N end (review: one segment straddled v 3.35 and hung 0.7 m below the wedge top). Both the main
# roof and the wedge top are linear along the straight rear wall, so one sloped strip each is exact.
flash(s_of(NV), s_of(WV1), z_rear(NV, False), z_rear(WV1, False))
flash(s_of(WV1), s_of(S_), z_rear(WV1, True), z_rear(S_, True))
# vertical flashing up the wedge's N end on the rear face (main roof edge to the wedge top)
zlo, zhi = z_rear(WV1, False), z_rear(WV1, True)
Ww.box(RD_, s_of(WV1) - 0.04, s_of(WV1) + 0.04, 0.0, 0.022, zlo - 0.16, zhi + 0.03, METAL, "FTLR")
UN = {nm: (a0, a1, b0, b1, t) for nm, a0, a1, b0, b1, t in MS["UNITS"]}
for nm in ("M_RTU_1", "M_RTU_2", "M_RTU_3"):
    u0, u1, v0, v1, t = UN[nm]
    v0 = max(v0, S_ + 0.02)
    zt = Z(t)
    zb = rz(u0, v0) + 0.15
    P0, P1 = Vector((*G(u0 + 0.12, v1 + 0.012), 0)), Vector((*G(u1 - 0.12, v1 + 0.012), 0))   # louvre on the N face
    RD_.face([P0 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zt - 0.2)),
              P0 + Vector((0, 0, zt - 0.2))], Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0)), DARK)
    r = min(0.4, min(u1 - u0, v1 - v0) * 0.33)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    gbox(RD_, fu - r, fu + r, fv - r, fv + r, zt, zt + 0.02, DARK, "T")                    # fan grille
for nm in ("M_Vent_1", "M_Vent_2", "M_Vent_3"):
    u0, u1, v0, v1, t = UN[nm]
    v0 = max(v0, S_ + 0.08)
    gbox(RD_, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, Z(t), Z(t) + 0.05, METAL, "TDNESW")  # rain cap
emit(RD_, "F_Roof_detail", DETAIL, collide=False)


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

# ------------------------------------------------------------------ report, verify, save
print("SILLS", {k: sill(*d) for k, d in (("414", RD), ("412", TD))},
      "WALK", [round(walk(v), 2) for v in (-0.2, 1, 2, 3, 3.8, 5, 6, 7, 8, 8.3, 9, 9.9)])
print("DOORS", {k: [round(c, 2) for c in G(UF, (d[0] + d[1]) / 2)] for k, d in (("414", RD), ("412", TD))})
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
