# 300 S. Craig St. (OSM way/34262288, CMU map code 3SC; 4551 Filmore St is its south block): facades + roofs for
# CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_300.blend \
#       --python blender/reference/craig_300/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_300_MASSING, no verify / save) and opens the west arcade: M_North is split at
#    the arcade top into M_North_Base (notched 3 m deep behind the arches) and M_North;
# 2. rebuilds every other child collection of CRAIG_300 (FACADE_E/N/W/S, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every brick wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (Street View Sep 2026 on S Craig St, Nov 2024 on Winthrop St and Filmore St; reference only, nothing saved
# or traced; NOTES.md "Facades"). Positions were measured by projecting the lidar corners into each pano (heading,
# vertical fov) and inverting the window columns onto the wall line; heights from level / 10-degree-up views scaled
# on the door sills (grade) and the lidar eave (h 13.65) or canopy.
#   - Both blocks: THREE brick storeys (not four): a tall ground floor, then window rows with sills 5.2 / 10.1 m over the
#     S Craig St sidewalk (heads 7.5 / 12.55), a corbelled brick cornice under a projecting metal gutter at the eave,
#     and the standing-seam mansard storey above.
#   - North block, S Craig St: 2 bays south of the east tower (v 1.9 / 5.1) and 5 north (11.9 .. 23.8); round-arched
#     dormers over 1.9 / 5.1 and 14.6 / 17.6 / 20.7. Ground: four round-arched doors under the south canopy, a
#     black-framed shop window (Wushiland Boba, round logo), a double door under the north canopy (yellow
#     WUSHILAND BOBA sign), an arched door at the NE corner. The tower: a dark glazed slot with a round top, "300" in
#     stacked numerals by its south edge at about 2.8 m.
#   - North block, Winthrop St (north): 11 bays at 3.2 m (u 10.8 .. -21.2), segmental-arched ground windows with brick
#     soldier arches, louvres over two of them, a service door at u -12.6; 8 arched dormers (none behind the NW tower).
#   - North block, west (parking-lot side): an open ground-floor ARCADE of 8 round arches at 3.2 m (v 19.3 .. -3.1)
#     under the two window rows and 8 dormers; blank brick with a louvre at the NW end. Red brick in Nov 2024
#     Street View (NOTES.md's "painted, blue arched windows" from a user photo was not seen; recorded there).
#   - South block, S Craig St: 4 window pairs (2.1 m centres) at 4.0 / 9.1 / 14.2 / 19.3 m from the Filmore corner and a
#     single window at 22.7, cast-stone lintels with keystones, cast-stone diamond panels between the rows, a cast-stone
#     plinth; ground: GG's Cafe storefront in the corner bay, short windows (sill 1.7 m) in the other bays.
#   - South block, Filmore St (rebuilt after review): the CMU Police entrance at the west end (two solid doors,
#     lanterns, badge plaque note SIGN_5, blind lintel bays above), a narrow single, a close group of three, evenly
#     spaced singles, a blind lintel bay at the Craig corner, dark conduits; ground: a corner storefront return, a
#     poster display window, a service door, short windows.
#   - NW stair tower (after review): a brick shaft from grade on the Winthrop wall line with a tall glazed slot over
#     the service door, breaking the mansard; blank upper rows west of it.
#   - South block, west: two pairs (v -10.1 / -15.1) on three rows, blank brick to the south; brick parapet.
#   - West annex: enclosed brick lean-to (answers the massing question) with a roll-up door and a small hooded door.
# Frames: G = building grid (massing.py): u east (S Craig St), v north (Winthrop St), TH 5.55 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_300", "CRAIG_300"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
NB_W, NB_N, NB_E, NB_S, STRIP_S = MS["NB_W"], MS["NB_N"], MS["NB_E"], MS["NB_S"], MS["STRIP_S"]
SB_W, SB_E, SB_S, SB_N = MS["SB_W"], MS["SB_E"], MS["SB_S"], MS["SB_N"]
NB_EAVE, NB_STEEP, NB_RIDGE = MS["NB_EAVE"], MS["NB_STEEP"], MS["NB_RIDGE"]
SB_RIDGE = MS["SB_RIDGE"]
Z_BASE = MS["Z_BASE"]
hb = MS["hb"]
TU0, TU1, TV0, TV1 = MS["TOWER_E"]
au0, au1, av0, av1, alo, ahi = MS["ANNEX"]
sb_roof = MS["sb_roof"]

# ---- levels (world Z) ----
Z_EAVE = Z(NB_EAVE)                    # 20.05 top of the brick walls (both blocks)
Z_SB_PARA = Z(SB_RIDGE)                # 22.35 south block brick parapet (W, N)
W2 = (11.35, 13.65)                    # 2nd-floor windows (sill 5.2 m, head 7.5 m over the 6.15 Craig sidewalk)
W3 = (16.25, 18.70)                    # 3rd-floor windows (10.1 / 12.55 m)
GD = 6.25                              # ground-floor door sills on S Craig St
Z_DOOR_ARCH = 9.20                     # round-arched doors: crown (3.0 m over the sidewalk)
SBG = (7.85, 9.45)                     # south block short ground windows (sill 1.7 m)
NG = (7.45, 9.50)                      # north (Winthrop) segmental-arched ground windows
ARC_TOP_H = 3.60                       # west arcade: notch top h = the arch crowns (Z 10.0)
ARC_DEPTH = 3.0
ARC_PIER = 0.60                        # pier / spandrel wall depth (the arcade behind is one open space)
ARC_V0, ARC_V1 = -4.45, 20.65

OFF, GW = 0.10, 0.02                   # brick skin / glass plane (w, metres outward of the massing wall)

BRICK, STONE, GLASS, DARK = "MAT_BrickRed", "MAT_CastStone", "MAT_GlassDark", "MAT_MullionDark"
METAL, PANEL, MEMB, GREY, VOID = "MAT_MetalRoof", "MAT_MetalPanel", "MAT_RoofMembraneDark", "MAT_MetalGrey", "MAT_Void"

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------ 1. open the west arcade (massing split)
old = bpy.data.objects.get("M_North")
if old is not None:
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
NB_POLY = MS["NB_POLY"]
NOTCH_POLY = NB_POLY + [(NB_W, ARC_V1), (NB_W + ARC_DEPTH, ARC_V1), (NB_W + ARC_DEPTH, ARC_V0), (NB_W, ARC_V0)]
MS["loft"]("M_North_Base", NOTCH_POLY, [(hb, [0.0] * 10), (ARC_TOP_H, [0.0] * 10)],
           ["MAT_BrickRed", "MAT_MetalRoof", "MAT_RoofMembraneDark"], MS["wall_or_metal"], 0)
nb_edges = [MS["PARA_STRIP_S"], MS["PARA_STRIP_E"], MS["PARA_S"], MS["MANS"], MS["MANS"], MS["MANS"]]
rings = [(ARC_TOP_H, [0.0] * 6)] + [(h, [e[i] for e in nb_edges]) for i, h in
                                    enumerate((NB_EAVE, NB_STEEP, NB_RIDGE, MS["NB_ROOF"]))]
MS["loft"]("M_North", NB_POLY, rings, ["MAT_BrickRed", "MAT_MetalRoof", "MAT_RoofMembraneDark"],
           MS["wall_or_metal"], 2)

# ------------------------------------------------------------------ 2. clean the previous facade pass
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


mat(STONE, (0.80, 0.77, 0.69), 0.85)                     # lintels, keystones, sills, plinth, diamonds (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark office / shop glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black window frames, storefronts, doors (shared)
mat(VOID, (0.035, 0.035, 0.04), 0.9)                     # arcade / doorway interiors (shared)
for n in (BRICK, METAL, PANEL, MEMB, GREY):
    assert n in bpy.data.materials, n                    # from massing.py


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
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def s_u(s, u):
        return (u - s.a[0]) / (s.b[0] - s.a[0]) * s.L

    def s_v(s, v):
        return (v - s.a[1]) / (s.b[1] - s.a[1]) * s.L

    # --- primitives in wall coordinates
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


def arch_pts(a, b, zs, zc, n=6):
    """points of a segmental / round arch from (a, zs) over the crown (mid, zc) to (b, zs)"""
    half, rise = (b - a) / 2, zc - zs
    if rise <= 1e-4:
        return [(a, zs), (b, zs)]
    R = (half * half + rise * rise) / (2 * rise)
    cz = zc - R
    th = math.asin(min(1.0, half / R))
    out = []
    for i in range(n + 1):
        t = -th + 2 * th * i / n
        out.append(((a + b) / 2 + R * math.sin(t), cz + R * math.cos(t)))
    out[0], out[-1] = (a, zs), (b, zs)
    return out


# ------------------------------------------------------------------ skin with rectangular and arched holes
def skin(W, z0, z1, m=BRICK, s0=None, s1=None, w_out=OFF, w_in=0.0, extra_holes=(), sign=1, reveals=True):
    """Flat skin at w_out from s0..s1 (default -OFF..L+OFF), z0..z1, cut by W.holes:
    (a, b, za, zt, rise, nobot, w_in) — rise > 0 = arched top (spring zt - rise); reveals go back to the hole's w_in."""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    H = []
    for h in list(W.holes) + list(extra_holes):
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt) + tuple(h[4:]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m, sign)
    for h in H:
        a, b, za, zt, rise, nobot, wi = h[0], h[1], h[2], h[3], h[4], h[5], h[6]
        zsp = zt - rise
        if rise > 1e-4:
            pts = arch_pts(a, b, zsp, zt)
            mid = len(pts) // 2
            for i in range(mid):                                   # spandrel fills (fan from the top corners)
                W.quad(W.mb, [(a, w_out, zt), (pts[i][0], w_out, pts[i][1]), (pts[i + 1][0], w_out, pts[i + 1][1])],
                       (0, sign, 0), m)
            for i in range(mid, len(pts) - 1):
                W.quad(W.mb, [(b, w_out, zt), (pts[i][0], w_out, pts[i][1]), (pts[i + 1][0], w_out, pts[i + 1][1])],
                       (0, sign, 0), m)
            if not reveals:
                continue
            for i in range(len(pts) - 1):                          # arch soffit
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                nx, nz = -(y1 - y0), (x1 - x0)
                W.quad(W.mb, [(x0, wi, y0), (x1, wi, y1), (x1, w_out, y1), (x0, w_out, y0)], (-nx, 0, -nz), m)
        elif reveals:
            W.rect_z(W.mb, a, b, wi, w_out, zt, -1, m)
        if not reveals:
            continue
        W.rect_s(W.mb, a, wi, w_out, za, zsp, 1, m)
        W.rect_s(W.mb, b, wi, w_out, za, zsp, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, wi, w_out, za, 1, m)


def hole(W, a, b, za, zt, rise=0.0, nobot=False, w_in=0.0):
    W.holes.append((a, b, za, zt, rise, nobot, w_in))


def glass_pane(W, a, b, za, zt, rise=0.0, w=GW, m=GLASS):
    if rise > 1e-4:
        pts = arch_pts(a, b, zt - rise, zt)
        W.quad(W.mb, [(a, w, za), (b, w, za)] + [(x, w, z) for x, z in pts[::-1]], (0, 1, 0), m)
    else:
        W.rect_w(W.mb, a, b, za, zt, w, m)


def frame(W, a, b, za, zt, rise=0.0, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """dark window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    zsp = zt - rise
    W.box(W.db, a, b, w, w + d, za, za + fw, DARK, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zsp, DARK, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zsp, DARK, "FL")
    if rise > 1e-4:
        pts = arch_pts(a, b, zsp, zt, 6)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):                # arched head band, front face only
            W.quad(W.db, [(x0, w + d, y0), (x1, w + d, y1), (x1, w + d, y1 - fw), (x0, w + d, y0 - fw)],
                   (0, 1, 0), DARK)
    else:
        W.box(W.db, a, b, w, w + d, zt - fw, zt, DARK, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, DARK, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, (zsp if rise > 1e-4 else zt - fw), DARK, "FLR")


def window(W, sc, width, za, zt, rise=0.0, transom=0.62, sill=None, lintel=None, mullion=False):
    """punched window centred at s = sc: hole through the skin, dark glass at GW, black frame, optional cast-stone
    sill and lintel ('key' = lintel with keystone)"""
    a, b = sc - width / 2, sc + width / 2
    hole(W, a, b, za, zt, rise)
    glass_pane(W, a, b, za, zt, rise)
    bz = [za + (zt - rise - za) * transom] if transom else []
    frame(W, a, b, za, zt, rise, bars_z=bz, bars_s=[sc] if mullion else [])
    dress(W, sc, a, b, za, zt, sill, lintel)


def dress(W, sc, a, b, za, zt, sill=None, lintel=None):
    """cast-stone sill / lintel (with keystone when lintel == 'key') around an opening a..b, za..zt"""
    if sill == "stone":
        W.box(W.db, a - 0.08, b + 0.08, OFF - 0.02, OFF + 0.06, za - 0.10, za + 0.005, STONE, "FTDLR")
    if lintel:
        W.box(W.db, a - 0.15, b + 0.15, OFF, OFF + 0.03, zt, zt + 0.32, STONE, "FTDLR")
        if lintel == "key":
            W.box(W.db, sc - 0.13, sc + 0.13, OFF + 0.03, OFF + 0.06, zt - 0.03, zt + 0.40, STONE, "FTLR")


def blind(W, sc, width, za, zt, sill="stone", lintel="key", depth=0.05):
    """blind bay: the opening is bricked up, a brick panel set back `depth`, keeping the cast-stone sill and lintel"""
    a, b = sc - width / 2, sc + width / 2
    hole(W, a, b, za, zt, w_in=OFF - depth)
    W.rect_w(W.mb, a, b, za, zt, OFF - depth, BRICK)
    dress(W, sc, a, b, za, zt, sill, lintel)


def door(W, sc, width, zs, zt, rise=0.0, leaf=DARK, glazed=True, double=False, threshold=True):
    """entrance: opening with no bottom reveal, dark glazed door (glass + frame) or a solid leaf"""
    a, b = sc - width / 2, sc + width / 2
    hole(W, a, b, zs, zt, rise, nobot=True)
    if glazed:
        glass_pane(W, a, b, zs, zt, rise, w=GW + 0.01)
        bars = [zs + 2.15] if zt - rise - zs > 2.5 else []
        frame(W, a, b, zs, zt, rise, fw=0.08, w=GW + 0.01, bars_z=bars, bars_s=[sc] if double else [])
        W.box(W.db, a + 0.12, b - 0.12, GW + 0.06, GW + 0.10, zs + 0.95, zs + 1.0, DARK, "FTD")   # push bar
    else:
        glass_pane(W, a, b, zs, zt, rise, w=GW + 0.01, m=leaf)
    if threshold:
        W.box(W.mb, a, b, 0.0, OFF + 0.03, zs - 0.10, zs + 0.01, STONE, "FTLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


# ------------------------------------------------------------------ common bands
def cornice(W, s0=None, s1=None, z_top=Z_EAVE, x0=1.0, x1=1.0):
    """corbelled brick cornice band under a projecting metal gutter (both blocks); x0 / x1 = 0 stops an end flush
    (where it dies into a tower)"""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    W.box(W.mb, s0 - 0.06 * x0, s1 + 0.06 * x1, OFF, OFF + 0.06, z_top - 0.62, z_top - 0.30, BRICK, "FTDLR")
    W.box(W.mb, s0 - 0.12 * x0, s1 + 0.12 * x1, OFF, OFF + 0.12, z_top - 0.30, z_top - 0.02, BRICK, "FTDLR")
    W.box(W.mb, s0 - 0.22 * x0, s1 + 0.22 * x1, -0.05, OFF + 0.24, z_top - 0.02, z_top + 0.16, METAL, "FTDLR")


def plinth(W, z_top=6.75, s0=None, s1=None):
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    W.box(W.mb, s0 - 0.03, s1 + 0.03, OFF, OFF + 0.03, Z_BASE + 0.2, z_top, STONE, "FTLR")


def diamond(W, sc, zc, r=0.20):
    W.quad(W.db, [(sc - r, OFF + 0.015, zc), (sc, OFF + 0.015, zc - r), (sc + r, OFF + 0.015, zc),
                  (sc, OFF + 0.015, zc + r)], (0, 1, 0), STONE)
    for ds, dz in ((-0.5, 0), (0.5, 0), (0, -0.45), (0, 0.45)):    # rhombus of 4 dots around it
        W.box(W.db, sc + ds - 0.07, sc + ds + 0.07, OFF, OFF + 0.015, zc + dz - 0.07, zc + dz + 0.07, STONE, "F")


# ================================================================== NORTH BLOCK, S CRAIG ST (E), south of the tower
WS = Wall("NB_E_S", (NB_E, NB_S), (NB_E, TV0), "E")
sv = WS.s_v
for v in (0.95, 2.75, 4.6, 6.4):                                   # four round-arched doors under the south canopy
    door(WS, sv(v), 1.05, GD, Z_DOOR_ARCH, rise=0.52)
for v in (1.9, 5.1):
    window(WS, sv(v), 1.25, *W2)
    window(WS, sv(v), 1.25, *W3)
skin(WS, Z_BASE, Z_EAVE, s0=-0.02)
cornice(WS, s0=-0.02, s1=WS.L)
for v in (1.75, 3.65, 5.5):                                        # wall lanterns between the doors
    WS.box(WS.db, sv(v) - 0.09, sv(v) + 0.09, OFF, OFF + 0.16, GD + 2.15, GD + 2.55, DARK, "FTDLR")
emit_wall(WS)

# ================================================================== NORTH BLOCK, S CRAIG ST (E), north of the tower
WN = Wall("NB_E_N", (NB_E, TV1), (NB_E, NB_N), "E")
sv = WN.s_v
window(WN, sv(11.6), 0.65, *W2)                                     # narrow first column by the tower (review)
window(WN, sv(11.6), 0.65, *W3)
for v in (14.6, 17.6, 20.7, 23.8):
    window(WN, sv(v), 1.25, *W2)
    window(WN, sv(v), 1.25, *W3)
# shop window with the round logo (Wushiland Boba): black frame, 4 x 2 lights over a brick knee wall
a, b = sv(11.75), sv(15.25)
hole(WN, a, b, 7.05, 9.35)
glass_pane(WN, a, b, 7.05, 9.35)
frame(WN, a, b, 7.05, 9.35, fw=0.08, bars_z=[8.2], bars_s=[a + (b - a) * k / 4 for k in (1, 2, 3)])
WN.box(WN.db, a - 0.05, b + 0.05, OFF - 0.02, OFF + 0.05, 6.95, 7.06, STONE, "FTDLR")
door(WN, sv(17.8), 1.8, GD, 9.0, double=True)                       # double door under the north canopy
window(WN, sv(20.7), 1.25, 7.05, 9.35)
door(WN, sv(23.85), 1.0, 6.10, Z_DOOR_ARCH, rise=0.5)                 # NE-corner arched door (sill = DEM 6.07)
skin(WN, Z_BASE, Z_EAVE, s1=WN.L + OFF)
cornice(WN, s0=0.0)
emit_wall(WN)

# ================================================================== EAST TOWER (street face): glazed slot, "300"
WT = Wall("Tower_E", (TU1, TV0), (TU1, TV1), "E")
sc = WT.L / 2
slot = (sc - 0.50, sc + 0.50, 10.25, 22.55)
hole(WT, slot[0], slot[1], slot[2], slot[3], rise=0.5)
glass_pane(WT, *slot, rise=0.5)
frame(WT, *slot, rise=0.5, fw=0.07, bars_z=[11.85, 13.55, 15.25, 16.95, 18.65, 20.35])
WT.box(WT.db, slot[0] - 0.06, slot[1] + 0.06, OFF - 0.02, OFF + 0.06, slot[2] - 0.12, slot[2], STONE, "FTDLR")
skin(WT, Z_BASE, Z(MS["TOWER_E_FACE_H"]) - 0.02, s0=-OFF, s1=WT.L + OFF)
WT.box(WT.mb, -OFF - 0.04, WT.L + OFF + 0.04, -0.02, OFF + 0.05, Z(MS["TOWER_E_FACE_H"]) - 0.25,
       Z(MS["TOWER_E_FACE_H"]) + 0.02, STONE, "FTDLR")                 # cast-stone band where the metal cap begins
emit_wall(WT)
sg = MB()
WT.box(sg, 0.30, 0.62, OFF, OFF + 0.03, GD + 2.15, GD + 3.50, BRICK, "FTDLR")
ob = emit(sg, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "3\n0\n0"
sg = MB()
WT.box(sg, 0.25, 0.95, OFF, OFF + 0.03, GD + 1.80, GD + 2.05, DARK, "FTDLR")
ob = emit(sg, "SIGN_2", "SIGN_DETAIL", collide=False)
ob["text"] = "300 S. Craig St."                                    # white on the dark plaque (Sep 2026 pano)
sg = MB()
WT.box(sg, 0.30, 0.90, OFF, OFF + 0.03, GD + 1.15, GD + 1.55, STONE, "FTDLR")
ob = emit(sg, "SIGN_6", "SIGN_DETAIL", collide=False)
ob["text"] = "(cast-stone datestone under the address plaque; reads like 1977, not certain)"
# tower side faces (the 1.55 m projection): plain skins so the corners stay solid brick
for nm, a_, b_ in (("Tower_S", (NB_E, TV0), (TU1, TV0)), ("Tower_N", (TU1, TV1), (NB_E, TV1))):
    W = Wall(nm, a_, b_, "E")
    skin(W, Z_BASE, Z(MS["TOWER_E_FACE_H"]) - 0.02, s0=0.0, s1=W.L + OFF)
    emit_wall(W)

# ================================================================== SOUTH BLOCK, S CRAIG ST (E)
W = Wall("SB_E", (SB_E, SB_S), (SB_E, SB_N), "E")
PAIRS_E = (4.0, 9.1, 14.2, 19.3)
for c in PAIRS_E:
    for x in (c - 1.05, c + 1.05):
        window(W, x, 1.3, *W2, sill="stone", lintel="key")
        window(W, x, 1.3, *W3, sill="stone", lintel="key")
    diamond(W, c, 15.0)
window(W, 22.7, 1.3, *W2, sill="stone", lintel="key")
window(W, 22.7, 1.3, *W3, sill="stone", lintel="key")
# GG's Cafe storefront in the Filmore corner bay: black frame, transom, double door
a, b = 0.35, 6.10
hole(W, a, b, 6.30, 10.05, nobot=True)
glass_pane(W, a, b, 6.30, 10.05)
frame(W, a, b, 6.30, 10.05, fw=0.09, bars_z=[9.05], bars_s=[1.55, 3.35, 4.6])
W.box(W.db, a, b, GW, GW + 0.10, 6.30, 6.75, DARK, "FTLR")          # kick plates
W.box(W.mb, 1.65, 3.25, 0.0, OFF + 0.03, 6.20, 6.31, STONE, "FTLR")
for c in PAIRS_E[1:]:
    for x in (c - 1.05, c + 1.05):
        window(W, x, 1.2, *SBG, transom=0, sill="stone")
window(W, 22.7, 1.2, *SBG, transom=0, sill="stone")
skin(W, Z_BASE, Z_EAVE)
plinth(W)
cornice(W, s0=-OFF, s1=W.L)
for c in (6.55, 11.65, 16.75, 21.5):                                 # shallow brick pilasters between the bays
    W.box(W.db, c - 0.22, c + 0.22, OFF, OFF + 0.05, 6.75, Z_EAVE - 0.62, BRICK, "FLR")
emit_wall(W)
# ---- south block, N face on the entrance court (u 15.6 .. 22.65): plain brick, parapet to 15.95
W = Wall("SB_N_court", (SB_E, SB_N), (NB_E, SB_N), "E")
skin(W, Z_BASE, Z_SB_PARA, s0=-OFF, s1=W.L)
plinth(W, s1=W.L)
W.box(W.mb, -OFF - 0.04, W.L, -0.05, OFF + 0.06, Z_SB_PARA, Z_SB_PARA + 0.08, STONE, "FTDLR")
emit_wall(W)

# ================================================================== SOUTH BLOCK, FILMORE ST (S)
W = Wall("SB_S", (SB_W, SB_S), (SB_E, SB_S), "S")
su = W.s_u
# Review defects 2 / 3 (Nov 2024 pano on Filmore, Sep 2026 corner pano): the west end bay is the CMU Police entrance
#   (4551 Filmore): two solid doors with lanterns and the round badge plaque, blind lintel panels on both upper rows.
#   Then a narrow single column, a dark conduit, a close group of three, a conduit, evenly spaced singles across the
#   middle, and a blind lintel bay at the Craig corner. Column positions are fitted to the review's description
#   (spacing ratios in the pano), +-0.5 m.
COLS_S = ([(-16.05, "blind", 1.3), (-13.95, "blind", 1.3), (-12.0, "win", 0.9)]
          + [(u, "win", 1.2) for u in (-9.4, -7.8, -6.2)]
          + [(-2.5 + 2.9 * k, "win", 1.3) for k in range(8)]           # -2.5 .. 17.8
          + [(21.0, "blind", 1.3)])
for u, kind, wd in COLS_S:
    for za, zt in (W2, W3):
        if kind == "win":
            window(W, su(u), wd, za, zt, sill="stone", lintel="key")
        else:
            blind(W, su(u), wd, za, zt)
    if kind == "win" and u < 10.0:                                    # short ground windows (west of the service door)
        window(W, su(u), wd - 0.1, 8.0, 9.45, transom=0, sill="stone")
for u in (-15.55, -14.45):                                            # CMU Police doors (sill = DEM 6.92)
    door(W, su(u), 0.95, 6.95, 9.30, glazed=False)
for u in (-16.35, -13.65):                                            # lanterns
    W.box(W.db, su(u) - 0.09, su(u) + 0.09, OFF, OFF + 0.16, 6.95 + 2.15, 6.95 + 2.55, DARK, "FTDLR")
sg = MB()
W.box(sg, su(-17.25), su(-16.65), OFF, OFF + 0.03, 7.55, 8.15, DARK, "FTDLR")
ob = emit(sg, "SIGN_5", "SIGN_DETAIL", collide=False)
ob["text"] = "(CMU Police badge plaque beside the 4551 Filmore St doors; not legible in Street View)"
door(W, su(12.6), 1.0, 6.45, 8.75, glazed=False)                     # service door
window(W, su(16.6), 2.2, 7.35, 9.45, transom=0, mullion=True)        # poster display window
a, b = su(20.3), su(22.35)                                           # corner storefront return
hole(W, a, b, 6.35, 10.05, nobot=True)
glass_pane(W, a, b, 6.35, 10.05)
frame(W, a, b, 6.35, 10.05, fw=0.09, bars_z=[9.05])
W.box(W.db, a, b, GW, GW + 0.10, 6.35, 6.85, DARK, "FTLR")
skin(W, Z_BASE, Z_EAVE)
plinth(W)
cornice(W)
for x in (-11.0, -4.6, 13.75):                                        # dark conduits between the groups
    W.box(W.db, su(x) - 0.05, su(x) + 0.05, OFF, OFF + 0.10, Z_BASE + 0.4, Z_EAVE - 0.2, DARK, "FLRT")
emit_wall(W)

# ================================================================== SOUTH BLOCK, WEST (parking lot), parapet
W = Wall("SB_W", (SB_W, STRIP_S), (SB_W, SB_S), "W")
sv = W.s_v
for c in (-10.45, -15.1):                                            # measured pairs -9.05/-11.15, -14.26/-15.97
    for x in (c + 0.9, c - 0.9):                                     # (kept clear of the annex, v > -8.95)
        window(W, sv(x), 1.05, *W2, sill="stone", lintel="key")
        window(W, sv(x), 1.05, *W3, sill="stone", lintel="key")
        window(W, sv(x), 1.0, 8.0, 9.45, transom=0, sill="stone")


def annex_roof_z(v):
    return Z(alo + (ahi - alo) * (v - av0) / (av1 - av0))


# the annex lean-to covers the wall below its roof (v -8.95 .. -5.25): skin from the roof line up only
s_a1 = sv(av0)
skin(W, Z(ahi) - 0.02, Z_SB_PARA, s0=-0.02, s1=s_a1)
skin(W, Z_BASE, Z(ahi) - 0.02, s0=s_a1, s1=W.L + OFF)
# fill the triangle above the sloping annex roof
W.quad(W.mb, [(-0.02, OFF, annex_roof_z(STRIP_S) - 0.02), (s_a1, OFF, annex_roof_z(av0) - 0.02),
              (s_a1, OFF, Z(ahi) - 0.02)], (0, 1, 0), BRICK)
W.box(W.mb, -0.02, W.L + OFF + 0.04, -0.05, OFF + 0.06, Z_SB_PARA, Z_SB_PARA + 0.08, STONE, "FTDLR")
emit_wall(W)

# ================================================================== WEST ANNEX (lean-to, enclosed): roll-up + door
W = Wall("Annex_S", (au0, av0), (au1, av0), "W")
su = W.s_u
a, b = su(-20.95), su(-18.05)
W.holes.append((a, b, 6.30, 9.55, 0.0, True, 0.0))
W.rect_w(W.mb, a, b, 6.30, 9.55, 0.03, GREY)
for k in range(1, 12):                                                # roll-up door slats
    z = 6.30 + k * 0.27
    W.box(W.db, a, b, 0.03, 0.05, z - 0.015, z + 0.015, GREY, "FTD")
door(W, su(-22.45), 0.95, 6.35, 8.55, glazed=False)
skin(W, Z_BASE, Z(alo) - 0.05, s0=-OFF, s1=W.L)
W.box(W.mb, su(-22.95), su(-21.95), 0.0, 0.75, 8.75, 8.85, GREY, "FTDLR")      # door hood
emit_wall(W)
W = Wall("Annex_W", (au0, STRIP_S), (au0, av0), "W")
sv = W.s_v
W.quad(W.mb, [(-0.02, OFF, Z_BASE), (W.L + OFF, OFF, Z_BASE), (W.L + OFF, OFF, Z(alo) - 0.05),
              (-0.02, OFF, Z(ahi) - 0.05)], (0, 1, 0), BRICK)
emit_wall(W)

# ================================================================== NORTH BLOCK, WEST: open ground-floor arcade
W = Wall("NB_W", (NB_W, NB_N), (NB_W, STRIP_S), "W")
sv = W.s_v
BAYS_W = [19.3 - 3.2 * k for k in range(8)]
for v in BAYS_W:
    a, b = sv(v) - 1.2, sv(v) + 1.2
    hole(W, a, b, Z_BASE, 10.0, rise=1.2, nobot=True, w_in=-ARC_PIER)
    window(W, sv(v), 1.25, *W2)
    window(W, sv(v), 1.25, *W3)
W.box(W.db, sv(23.3) - 0.8, sv(23.3) + 0.8, OFF, OFF + 0.03, 7.6, 8.25, GREY, "FTDLR")   # louvre (NW end)
for k in range(1, 6):
    z = 7.6 + k * 0.108
    W.box(W.db, sv(23.3) - 0.78, sv(23.3) + 0.78, OFF + 0.03, OFF + 0.06, z - 0.02, z + 0.02, GREY, "FTD")
skin(W, Z_BASE, Z_EAVE)
cornice(W)
# arcade interior: inner face of the pier / spandrel wall, dark back wall + soffit (keeps the notch in shade)
skin(W, Z_BASE, Z(ARC_TOP_H), s0=sv(ARC_V1), s1=sv(ARC_V0), w_out=-ARC_PIER, sign=-1, reveals=False)
W.rect_w(W.mb, sv(ARC_V1), sv(ARC_V0), Z_BASE, Z(ARC_TOP_H) - 0.02, -ARC_DEPTH + 0.02, VOID)
W.rect_z(W.mb, sv(ARC_V1), sv(ARC_V0), -ARC_DEPTH, 0.0, Z(ARC_TOP_H) - 0.02, -1, VOID)
emit_wall(W)

# ---- west strip S face above the annex (u -24.05 .. -17.45, v -5.25): blank brick
W = Wall("Strip_S", (NB_W, STRIP_S), (SB_W, STRIP_S), "W")
skin(W, Z(ahi) - 0.05, Z(NB_STEEP), s0=-OFF, s1=W.L)
emit_wall(W)

# ================================================================== NORTH BLOCK, WINTHROP ST (N)
W = Wall("NB_N", (NB_E, NB_N), (NB_W, NB_N), "N")
su = W.s_u
BAYS_N = [10.8 - 3.2 * k for k in range(11)]
# NW stair tower (review defect 1; Apr 2024 Winthrop panos, Google 3D from the NW): a brick shaft from the sidewalk on
#   the wall line (u -17.9 .. -10.4) breaking the mansard, a tall dark glazed slot over the service door, a louvre west
#   of the door; the bays it covers (u -11.6 / -14.8 / -18.0) have no windows, and the upper rows west of it are blank.
NW0, NW1, ZNW = MS["TOWER_NW"][0], MS["TOWER_NW"][1], Z(MS["TOWER_NW"][4])
TOWER_BAYS = (-11.6, -14.8, -18.0)
for u in BAYS_N:
    if any(abs(u - t) < 0.1 for t in TOWER_BAYS):
        continue
    if u > NW0:
        window(W, su(u), 1.25, *W2)
        window(W, su(u), 1.25, *W3)
    a, b = su(u) - 0.65, su(u) + 0.65
    window(W, su(u), 1.3, NG[0], NG[1], rise=0.28)
    W.box(W.db, a - 0.08, b + 0.08, OFF, OFF + 0.03, NG[1], NG[1] + 0.12, BRICK, "FTLR")   # soldier arch band
door(W, su(-11.6), 0.95, 6.68, 8.85, glazed=False)                     # service door at the shaft's base (DEM 6.66)
for u in (10.8, 4.4):                                                 # louvres over two ground windows
    a, b = su(u) - 0.7, su(u) + 0.7
    W.box(W.db, a, b, OFF, OFF + 0.03, 9.75, 10.35, DARK, "FTDLR")
a, b = su(-14.8) - 0.6, su(-14.8) + 0.6                               # louvre west of the door
W.box(W.db, a, b, OFF, OFF + 0.03, 7.6, 8.6, GREY, "FTDLR")
for k in range(1, 8):
    z = 7.6 + k * 0.125
    W.box(W.db, a + 0.02, b - 0.02, OFF + 0.03, OFF + 0.06, z - 0.02, z + 0.02, GREY, "FTD")
slot = (su(-11.6) - 0.5, su(-11.6) + 0.5, W2[0], Z_EAVE + 1.0)
hole(W, *slot, rise=0.5)
glass_pane(W, *slot, rise=0.5)
frame(W, *slot, rise=0.5, fw=0.07, bars_z=[13.05, 14.75, 16.45, 18.15, 19.85])
W.box(W.db, slot[0] - 0.06, slot[1] + 0.06, OFF - 0.02, OFF + 0.06, slot[2] - 0.12, slot[2], STONE, "FTDLR")
sT0, sT1 = su(NW1), su(NW0)                                           # s along the wall: tower east / west edge
skin(W, Z_BASE, Z_EAVE, s1=sT0)
skin(W, Z_BASE, Z_EAVE, s0=sT1)
skin(W, Z_BASE, ZNW - 0.05, s0=sT0, s1=sT1)                           # the shaft's face, one piece to the top
W.rect_s(W.mb, sT0, 0.0, OFF, Z_EAVE - 0.62, ZNW - 0.05, -1, BRICK)   # 0.1 m returns where it clears the mansard
W.rect_s(W.mb, sT1, 0.0, OFF, Z_EAVE - 0.62, ZNW - 0.05, 1, BRICK)
W.box(W.mb, sT0 - 0.04, sT1 + 0.04, -0.02, OFF + 0.05, ZNW - 1.30, ZNW - 1.05, STONE, "FTDLR")   # cast-stone band
cornice(W, s1=sT0, x1=0.0)
cornice(W, s0=sT1, x0=0.0)
emit_wall(W)

# ================================================================== MANSARDS: dormers + standing seams (ROOFS / DETAIL)
RM = MB()        # roofs (collide)
RD = MB()        # seams (detail)


class Mansard:
    """steep mansard face over a wall line: outer face at w 0 (h0) receding to w -d at h1"""

    def __init__(s, W, h0, h1, d):
        s.W, s.z0, s.z1, s.d = W, Z(h0), Z(h1), d

    def wm(s, z):
        return -s.d * (z - s.z0) / (s.z1 - s.z0)


def dormer(M, sc, width=1.5, zb=20.22, zc=22.40, rise=0.55, wf=0.03):
    W = M.W
    a, b = sc - width / 2, sc + width / 2
    zsp = zc - rise
    pts = arch_pts(a, b, zsp, zc, 6)
    # front face with the window opening (frame band 0.16)
    ia, ib = a + 0.16, b - 0.16
    izb, izc = zb + 0.18, zc - 0.14
    ipts = arch_pts(ia, ib, izc - (rise - 0.04), izc, 6)
    W.quad(RM, [(a, wf, zb), (b, wf, zb), (b, wf, izb), (a, wf, izb)], (0, 1, 0), METAL)
    W.quad(RM, [(a, wf, izb), (ia, wf, izb), (ia, wf, ipts[0][1]), (a, wf, zsp)], (0, 1, 0), METAL)
    W.quad(RM, [(ib, wf, izb), (b, wf, izb), (b, wf, zsp), (ib, wf, ipts[-1][1])], (0, 1, 0), METAL)
    for (o0, o1), (i0, i1) in zip(zip(pts, pts[1:]), zip(ipts, ipts[1:])):
        W.quad(RM, [(o0[0], wf, o0[1]), (o1[0], wf, o1[1]), (i1[0], wf, i1[1]), (i0[0], wf, i0[1])], (0, 1, 0),
               METAL)
    # window: glass recessed 0.08, frame + transom
    W.quad(RM, [(ia, wf - 0.08, izb), (ib, wf - 0.08, izb)] + [(x, wf - 0.08, z) for x, z in ipts[::-1]],
           (0, 1, 0), GLASS)
    for x in (ia, ib):
        W.rect_s(RM, x, wf - 0.08, wf, izb, ipts[0][1], 1 if x == ia else -1, METAL)
    W.rect_z(RM, ia, ib, wf - 0.08, wf, izb, 1, METAL)
    W.box(RD, ia, ib, wf - 0.08, wf - 0.04, izb + 1.0, izb + 1.06, DARK, "FTD")
    W.box(RD, (ia + ib) / 2 - 0.03, (ia + ib) / 2 + 0.03, wf - 0.08, wf - 0.04, izb, izb + 1.0, DARK, "FLR")
    # barrel roof back to the mansard plane, cheeks
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        W.quad(RM, [(x0, wf, z0), (x1, wf, z1), (x1, M.wm(z1), z1), (x0, M.wm(z0), z0)],
               (-(z1 - z0), 0, (x1 - x0)), METAL)
    for x, sg in ((a, -1), (b, 1)):
        W.quad(RM, [(x, wf, zb), (x, wf, zsp), (x, M.wm(zsp), zsp), (x, M.wm(zb), zb)], (sg, 0, 0), METAL)


def seams(M, s0, s1, hip0, hip1, skip=(), step=0.48):
    """standing seams on the steep face from s0..s1; hip0/1: the face narrows at that end (hipped corner)"""
    W = M.W
    n = int((s1 - s0) / step)
    for k in range(1, n):
        s = s0 + k * step
        if any(a - 0.05 < s < b + 0.05 for a, b in skip):
            continue
        zt = M.z1
        for hip, dist in ((hip0, s - s0), (hip1, s1 - s)):
            if hip:
                zt = min(zt, M.z0 + (M.z1 - M.z0) * dist / M.d)
        if zt - M.z0 < 0.15:
            continue
        z0 = M.z0 + 0.17
        if zt <= z0:
            continue
        p = [(s - 0.012, M.wm(z0), z0), (s + 0.012, M.wm(z0), z0), (s + 0.012, M.wm(zt), zt),
             (s - 0.012, M.wm(zt), zt)]
        h = 0.035
        q = [(x, w + h, z) for x, w, z in p]
        W.quad(RD, [p[0], p[3], q[3], q[0]], (-1, 0, 0), METAL)
        W.quad(RD, [p[1], q[1], q[2], p[2]], (1, 0, 0), METAL)
        W.quad(RD, q, (0, 1, 0.3), METAL)


MD = MS["MANS"][1]                                                   # 0.95
# north block E (Craig): S end flush with the S parapet, N end hipped; tower interrupts
M = Mansard(Wall("Mans_NB_E", (NB_E, NB_S), (NB_E, NB_N), "E"), NB_EAVE, NB_STEEP, MD)
sv = M.W.s_v
dE = [1.9, 5.1, 14.6, 17.6, 20.7]
for v in dE:
    dormer(M, sv(v))
seams(M, 0.0, M.W.L, False, True, skip=[(sv(TV0) - 0.1, sv(TV1) + 0.1)] + [(sv(v) - 0.75, sv(v) + 0.75) for v in dE])
# north block N (Winthrop): both ends hipped; no dormers in front of the NW tower (u -17.9 .. -10.4)
M = Mansard(Wall("Mans_NB_N", (NB_E, NB_N), (NB_W, NB_N), "N"), NB_EAVE, NB_STEEP, MD)
su = M.W.s_u
dN = BAYS_N[:7] + [BAYS_N[10]]
for u in dN:
    dormer(M, su(u))
seams(M, 0.0, M.W.L, True, True, skip=[(su(u) - 0.75, su(u) + 0.75) for u in dN] + [(su(NW1), su(NW0))])
# north block W: N end hipped, S end at the strip's S face (flush)
M = Mansard(Wall("Mans_NB_W", (NB_W, NB_N), (NB_W, STRIP_S), "W"), NB_EAVE, NB_STEEP, MD)
sv = M.W.s_v
for v in BAYS_W:
    dormer(M, sv(v))
seams(M, 0.0, M.W.L, True, False, skip=[(sv(v) - 0.75, sv(v) + 0.75) for v in BAYS_W])
# south block S + E short mansards (13.65 -> 15.95 over 0.6 m): seams only
SD = MS["SB_MANS"][1]
M = Mansard(Wall("Mans_SB_S", (SB_W, SB_S), (SB_E, SB_S), "S"), NB_EAVE, SB_RIDGE, SD)
seams(M, 0.0, M.W.L, False, True)
M = Mansard(Wall("Mans_SB_E", (SB_E, SB_S), (SB_E, SB_N), "E"), NB_EAVE, SB_RIDGE, SD)
seams(M, 0.0, M.W.L, True, False)


# ---- roofs: copings, penthouse trim, roof hatch, gutters on the tower
def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    mb.face(t, (0, 0, 1), m)
    mb.face(b[::-1], (0, 0, -1), m)
    for i in range(4):
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


# north block S wall coping (straight brick wall to 17.65 above the south block roof)
# (ends where the E mansard's ridge meets the wall, u NB_E - 2.45; review defect 4: it used to float over the mansard)
gbox(RM, SB_W - 0.05, NB_E - MS["MANS"][2], NB_S - 0.08, NB_S + 0.75, Z(NB_RIDGE) - 0.02, Z(NB_RIDGE) + 0.10, GREY)
# NW tower: metal rim round the flat top (lidar rim h 20.5)
for (a0, a1, b0, b1) in ((NW0 - 0.04, NW1 + 0.04, NB_N - 0.25, NB_N + OFF + 0.04), (NW0 - 0.04, NW1 + 0.04, 21.0 - 0.04, 21.25),
                         (NW0 - 0.04, NW0 + 0.25, 21.25, NB_N - 0.25), (NW1 - 0.25, NW1 + 0.04, 21.25, NB_N - 0.25)):
    gbox(RM, a0, a1, b0, b1, ZNW - 0.05, ZNW + 0.30, METAL)
# penthouse: top coping band + base flashing
pu0, pu1, pv0, pv1, ph = MS["PH"]
for (a0, a1, b0, b1) in ((pu0 - 0.06, pu1 + 0.06, pv0 - 0.06, pv0 + 0.25), (pu0 - 0.06, pu1 + 0.06, pv1 - 0.25, pv1 + 0.06),
                         (pu0 - 0.06, pu0 + 0.25, pv0, pv1), (pu1 - 0.25, pu1 + 0.06, pv0, pv1)):
    gbox(RM, a0, a1, b0, b1, Z(ph) - 0.30, Z(ph) + 0.18, GREY)
# roof hatch on the south block (DSM +0.9 m at u -8.4, v -3.2; massing NOTES)
gbox(RM, -9.40, -7.40, -4.20, -2.20, Z(sb_roof(-8.4, 0)) - 0.1, Z(sb_roof(-8.4, 0)) + 0.60, GREY)
# east tower flat top rim
tz = Z(MS["TOWER_E_TOP"])
for (a0, a1, b0, b1) in ((TU0, MS["TOWER_E_CAP_IN"], TV0, TV0 + 0.25), (TU0, MS["TOWER_E_CAP_IN"], TV1 - 0.25, TV1),
                         (TU0, TU0 + 0.25, TV0, TV1)):
    gbox(RM, a0, a1, b0, b1, tz - 0.05, tz + 0.2, METAL)
emit(RM, "F_Roofs", "ROOFS")
emit(RD, "F_Mansard_detail", DETAIL, collide=False)

# corrugation on the penthouse: vertical ribs (detail)
PD = MB()
for (a_, b_, side) in (((pu0, pv0), (pu1, pv0), "S"), ((pu1, pv0), (pu1, pv1), "E"), ((pu1, pv1), (pu0, pv1), "N"),
                       ((pu0, pv1), (pu0, pv0), "W")):
    W = Wall("PH_" + side, a_, b_, side)
    n = int(W.L / 0.6)
    for k in range(1, n):
        s = k * W.L / n
        zr0 = Z(NB_RIDGE) + 0.12 if side == "S" else Z(MS["NB_ROOF"]) + 0.1
        W.box(PD, s - 0.03, s + 0.03, 0.0, 0.03, zr0, Z(ph) - 0.30, PANEL, "FLR")
emit(PD, "F_Penthouse_ribs", DETAIL, collide=False)

# ---- Wushiland Boba sign on the north canopy fascia (S Craig St)
cu0, cu1, cv0, cv1, ch0, ch1 = MS["CAN_N"]
W = Wall("CanN", (cu1, cv0), (cu1, cv1), "E")
sg = MB()
W.box(sg, W.L / 2 - 1.3, W.L / 2 + 1.3, 0.0, 0.04, Z(ch0) - 0.05, Z(ch1) + 0.02, DARK, "FTDLR")
ob = emit(sg, "SIGN_4", "SIGN_DETAIL", collide=False)
ob["text"] = "(Wushiland Boba: the fascia looks plain grey in Sep 2026 Street View; the shop shows a round logo in the window)"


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
