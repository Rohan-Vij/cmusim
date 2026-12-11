# 4615 Filmore St. (CMU-owned Second Empire brick row house, 1886; OSM way/543159691): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/filmore_4615.blend \
#       --python blender/reference/filmore_4615/src/facades.py
# 1. re-execs massing.py (rebuilds FILMORE_4615_MASSING; no verify / save) and swaps the two solid cornice blocks for
#    closed prisms with the real moulded profile (same extents, so the shadow / lidar fit is unchanged),
# 2. rebuilds every other child collection of FILMORE_4615 (FACADE_S / N / E / W, ENTRY, ROOFS, TRIM_DETAIL), 3. box UVs,
# 4. lidar check, save. Every wall gets a brick skin OFF m proud of its massing face with the openings recessed back to
# the glass, so the massing stays the shadow / collider source. Sashes, lintels, sills, brackets, dentils, grilles,
# rails, downspouts and copings are cm_collide = 0 detail.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Nov 2024, pano ughDNDSw87NZxkqbi_GlZA (Filmore St, G ~(3, -9)), heading 355: the front head-on. Scale on the
#     7.63 m wall (~42 px/m) and the cornice top h 8.55 / sidewalk: first-floor sills h ~2.05, heads ~4.27, hooded
#     lintels to ~4.62; second-floor sills ~5.60, heads ~7.49, lintels to ~7.80; door 1.35..3.65 with a transom to
#     4.27; water table h ~1.25; left dormer single (u ~1.7-2.0), right dormer a pair (u ~5.3-5.6, ~1.9 m wide).
#     1-over-1 sashes in olive frames, cream lintels with a low peaked top, cream sills, black grilles on the lower
#     halves of the three first-floor windows, coach lamp + mailbox E of the door, solid stoop with a picket rail and
#     steps down to the W, a grilled basement window under bay 1 and a louvred vent under bay 4, dentil cornice.
#   SV Nov 2024, panos rVrjoAWd299EgFw05n6SGg (4616, heading 320) and 69YXJX7xixN7ChyVyBbOCg (4620, heading 300): the
#     E wall: blank brick on its front two thirds, brick rising past the cornice to the roof with a coping, a dark
#     downspout at the SE corner; the evergreen hides the rear third (one window per floor ASSUMED there).
#   Google Maps 3D from the N (heading ~185): the rear: two paired-window dormers in the rear mansard (E wider), a
#     door + window onto the deck at the second floor and a window W of the deck, the deck rail on three sides.
#   Not seen (ASSUMED, marked below): the W wall (2.9 m gap; blind), the rear ground floor, the deck stair.
# Frame: G = building grid (massing.py): u east along Filmore St, v north; the street front faces -v; h = Z - 4.45.
#   Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "filmore_4615", "FILMORE_4615"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
WW, WE, WS, WN = MS["WALL_W"], MS["WALL_E"], MS["WALL_S"], MS["WALL_N"]      # -0.38 / 7.25 / -1.62 / 8.20
HC_T, HC_B = MS["H_CORNICE_TOP"], MS["H_CORNICE_BOT"]                       # 8.55 / 7.95
MS_TOP, MN_TOP, RIDGE_V = MS["MANS_S_TOP"], MS["MANS_N_TOP"], MS["RIDGE_V"]  # -1.38 / 7.95 / 3.26
roof_s, roof_n = MS["roof_s"], MS["roof_n"]
CHIMNEYS = MS["CHIMNEYS"]
DU0, DU1, DV1, DTOP = MS["DECK_U0"], MS["DECK_U1"], MS["DECK_V1"], MS["DECK_TOP"]
HB = MS["hb"]
BS, BN, BE = MS["BODY_S"], MS["BODY_N"], MS["BODY_E"]   # body walls (export pass): skins land on the lidar lines
CAP_UP = MS["CAP_UP"]                                     # chimney caps stand this far above the brick shafts
DEM = MS["dem"]

OFF, GW = 0.09, 0.012           # brick skin / glass plane (w, m outward of the massing wall): ~0.08 m reveal + sash

# Levels (h), from the head-on pano (see the header)
F1 = 1.35                        # first floor = stoop landing / door sill
WT = 1.25                        # top of the dressed water table over the rough stone basement
W1 = (2.05, 4.27)                # first-floor window sill / head
W2 = (5.60, 7.49)                # second-floor window sill / head (floor ~4.8 = the rear deck, lidar 4.76)
LINT = 0.31                      # hooded lintel height (+ a 0.07 peak)
FRIEZE = (7.80, HC_B)            # frieze board under the cornice
WIN_W = 0.86                     # sash opening width (brief ~0.85)
BAYS = (1.06, 2.98, 4.70, 6.23)  # bay centres (u), bay 2 = door (NOTES.md, +-0.15)

BRICK, SLATE, MEMB, OLIVE, WOOD = "MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneGrey", "MAT_TrimOlive", "MAT_WoodDeck"
GLASS, CAST, STEEL = "MAT_Glass", "MAT_CastStone", "MAT_RailSteel"
PAINT = "MAT_PaintRed"           # the red-painted front door (both SV panos); 9th material (REVIEW.md)


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gh(u, v):
    """grade (h) at grid point u, v"""
    return dem_at(*G(u, v)) - H0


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


# ------------------------------------------------------------------ materials (8 in all; 5 from massing.py)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # cream lintels, sills, water table, rough-stone base, stoop
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # black iron grilles, rails, downspouts, lamp (shared)
mat(PAINT, (0.55, 0.10, 0.08), 0.6)                       # bright red painted front door (SV Nov 2024)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, MEMB, OLIVE, WOOD))       # massing.py


# ------------------------------------------------------------------ cornices: the real profile (same extents)
def reprofile(name, prof):
    ob = bpy.data.objects[name]
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    MS["prism_u"](name, WW - OFF - 0.04, WE + 0.04, prof, [OLIVE])   # returns 0.04 past the W (-0.47) / E (7.25) skins


# front (Filmore St): frieze stop, bed mould with the dentil course, soffit, corona, crown; lidar top 8.55 to v -2.00
reprofile("M_Cornice_S", [(BS + 0.02, HC_B), (-1.70, HC_B), (-1.70, 8.06), (-1.76, 8.10), (-1.76, 8.25),
                          (-1.95, 8.28), (-1.95, 8.43), (-2.00, 8.48), (-2.00, HC_T), (BS + 0.02, HC_T)][::-1])
# rear: the same profile, deeper (lidar band out to v 8.75)
reprofile("M_Cornice_N", [(BN - 0.02, HC_B), (8.32, HC_B), (8.32, 8.10), (8.38, 8.14), (8.38, 8.27),
                          (8.70, 8.30), (8.70, 8.45), (8.75, 8.50), (8.75, HC_T), (BN - 0.02, HC_T)])


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(s, w, z):
    return Vector((s, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m):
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

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(u1, w0, w1, z0, z1, 1, m)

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
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b, off=OFF):
        s.name = name
        s.off = off
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []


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


DETAIL = "TRIM_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes (z = world Z)
def skin(W, s0, s1, z0, z1, m, top=None, w_out=None, w_in=GW):
    """skin face at w_out over s0..s1, z0..z1 with the wall's holes (a, b, za, zb[, kind]) cut out and revealed back
    to w_in (kind "stepped" = a door: no bottom reveal). `top`: extra polygon (s, z) at w_out above z1."""
    w_out = W.off if w_out is None else w_out
    H = []
    for h in W.holes:
        a, b, za, zb = h[:4]
        kind = h[4] if len(h) > 4 else ""
        if b <= s0 + 1e-4 or a >= s1 - 1e-4 or zb <= z0 + 1e-4 or za >= z1 - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, z1),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or kind == "stepped", zb > z1 - 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H})
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                W.mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        if z1 - z > 1e-4:
            W.mb.rect_w(sa, sb, z, z1, w_out, 1, m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            W.mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            W.mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            W.mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            W.mb.rect_z(a, b, w_in, w_out, zb, -1, m)
    if top:
        W.mb.face([(s, w_out, z) for s, z in top], (0, 1, 0), m)


# ------------------------------------------------------------------ openings (heights h)
def sash(W, a, b, za, zh, rails=(), splits=(), fw=0.06, d0=GW, dep=0.05, m=OLIVE):
    """olive-painted sash / door frame with horizontal rails at heights (z) and vertical splits at fractions"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for z in rails:
        W.db.box(a + fw, b - fw, d0, d1 + 0.015, z - 0.035, z + 0.035, m, "FTD")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.035, x + 0.035, d0, d1, za + fw, zh - fw, m, "FLR")


def lintel(W, a, b, zh, hooded=True, ext=0.14):
    """cream cast-stone lintel over the head: a hood block with a low peaked top (pano), or a plain flat lintel"""
    # starts AT the skin face (w0 = off): its bottom no longer overlaps the brick head soffit of the opening (review:
    # z-fighting at every window head); the hooded block leaves its bottom to the wider fillet below
    s0, s1, w0, w1 = a - ext, b + ext, W.off, W.off + (0.07 if hooded else 0.025)
    zt = zh + (LINT if hooded else 0.22)
    W.db.box(s0, s1, w0, w1, zh, zt, CAST, "FTLR" if hooded else "FTDLR")
    if hooded:
        pk, sm = zt + 0.07, (s0 + s1) / 2
        W.db.face([(s0, w1, zt), (s1, w1, zt), (sm, w1, pk)], (0, 1, 0), CAST)
        W.db.face([(s0, w0, zt), (sm, w0, pk), (sm, w1, pk), (s0, w1, zt)], (-0.07, 0, 1), CAST)
        W.db.face([(s1, w0, zt), (s1, w1, zt), (sm, w1, pk), (sm, w0, pk)], (0.07, 0, 1), CAST)
        W.db.box(s0 - 0.02, s1 + 0.02, w0, w1 + 0.015, zh - 0.0, zh + 0.05, CAST, "FDLR")       # bottom fillet


def stone_sill(W, a, b, za):
    W.db.box(a - 0.08, b + 0.08, W.off, W.off + 0.07, za - 0.10, za + 0.005, CAST, "FTDLR")


def window(W, sc, za_h, zh_h, width=WIN_W, hooded=True, grille=False, splits=()):
    """1-over-1 double-hung sash in an olive frame, recessed back to the glass, stone sill and lintel"""
    a, b = sc - width / 2, sc + width / 2
    za, zh = Z(za_h), Z(zh_h)
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash(W, a, b, za, zh, ((za + zh) / 2 + 0.05,), splits)
    stone_sill(W, a, b, za)
    lintel(W, a, b, zh, hooded)
    if grille:                                   # black iron security grille over the lower sash (pano)
        zt = (za + zh) / 2 + 0.05
        n = max(2, round((b - a) / 0.11))
        for k in range(1, n):
            x = a + (b - a) * k / n
            W.db.box(x - 0.012, x + 0.012, W.off + 0.02, W.off + 0.045, za, zt + 0.06, STEEL, "FLR")
        for z in (za + 0.08, (za + zt) / 2, zt):
            W.db.box(a - 0.02, b + 0.02, W.off + 0.02, W.off + 0.05, z - 0.02, z + 0.02, STEEL, "FTDLR")


def door(W, sc, sill_h, head_h, top_h, width=0.95, panels=True, leaf=PAINT):
    """panelled door (front: red-painted, ~0.95 x 2.3 m) with a glazed transom, olive frame"""
    a, b = sc - width / 2, sc + width / 2
    za, zh, zt = Z(sill_h), Z(head_h), Z(top_h)
    W.holes.append((a, b, za, zt, "stepped"))
    W.mb.rect_w(a, b, za, zh, GW, 1, leaf)                                   # leaf (front: red paint)
    if panels:                                                                # four raised panels + two upper
        for (p0, p1) in ((0.12, 0.47), (0.53, 0.88)):
            for (q0, q1) in ((0.08, 0.40), (0.48, 0.92)):
                W.db.box(a + (b - a) * p0, a + (b - a) * p1, GW, GW + 0.018, za + (zh - za) * q0,
                         za + (zh - za) * q1, leaf, "FTDLR")
    W.mb.rect_w(a, b, zh, zt, GW, 1, GLASS)                                  # transom
    sash(W, a, b, za, zt, (zh,), (), fw=0.08)
    W.db.box(a - 0.06, b + 0.06, GW, W.off + 0.02, za - 0.02, za + 0.01, CAST, "FTLR")   # stone threshold


def louvre(W, sc, za_h, zh_h, width):
    a, b = sc - width / 2, sc + width / 2
    za, zh = Z(za_h), Z(zh_h)
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, STEEL)
    n = max(2, round((zh - za) / 0.08))
    for k in range(1, n):
        z = za + (zh - za) * k / n
        W.db.face([(a, GW, z - 0.035), (b, GW, z - 0.035), (b, GW + 0.04, z), (a, GW + 0.04, z)], (0, 1, -0.6), STEEL)


def downspout(W, sc, z0, z1, m=STEEL):
    W.db.box(sc - 0.045, sc + 0.045, W.off + 0.02, W.off + 0.11, z0, z1, m, "FTLR")


# ================================================================== S (Filmore St) elevation: s = u - WW
def front():
    w = Wall("S", (WW, BS), (BE, BS))                                        # skin face v -1.62 (lidar)
    S = lambda u: u - WW                                                     # noqa: E731
    for i, u in enumerate(BAYS):
        if i == 1:
            door(w, S(u), F1, 3.65, W1[1], 0.95)
            lintel(w, S(u) - 0.475, S(u) + 0.475, Z(W1[1]))
        else:
            window(w, S(u), *W1, grille=True)
        window(w, S(u), *W2)
    # basement: a grilled window in the areaway under bay 1 and a louvred vent under bay 4 (pano)
    g1 = gh(BAYS[0], WS - 0.5)
    window(w, S(BAYS[0]), g1 + 0.12, WT - 0.18, 0.80, hooded=False, grille=True)
    louvre(w, S(BAYS[3]), gh(BAYS[3], WS - 0.5) + 0.15, WT - 0.20, 0.80)
    # brick above the water table, rough stone below
    skin(w, -OFF, w.L + OFF, Z(WT), Z(HC_B), BRICK)
    skin(w, -OFF, w.L + OFF, Z(HB), Z(WT), CAST)
    w.db.box(-OFF - 0.02, w.L + OFF + 0.02, OFF - 0.01, OFF + 0.06, Z(WT - 0.14), Z(WT), CAST, "FTDLR")  # water table
    w.db.box(-OFF, w.L + OFF, OFF - 0.01, OFF + 0.015, Z(FRIEZE[0]), Z(FRIEZE[1]), OLIVE, "FDLR")     # frieze board
    # lamp + mailbox E of the door (pano)
    sl = S(BAYS[1]) + 0.70
    w.db.box(sl - 0.08, sl + 0.08, OFF, OFF + 0.16, Z(2.85), Z(3.20), STEEL, "FBTDLR")
    w.db.box(sl + 0.25, sl + 0.55, OFF, OFF + 0.10, Z(2.40), Z(2.70), STEEL, "FBTDLR")
    downspout(w, w.L - 0.05, Z(gh(WE, WS - 0.3)), Z(HC_B))                     # SE corner (SE panos)
    emit(w, "S")


front()


# ================================================================== rear (N, yard) elevation: s = WE - u
def rear():
    w = Wall("N", (BE, BN), (WW, BN))                                        # skin face v 8.20 (lidar)
    S = lambda u: BE - u                                                     # noqa: E731
    # second floor (deck level, lidar 4.76; Google 3D): door onto the deck, a window on the deck, a window W of it
    door(w, S(4.30), DTOP + 0.02, DTOP + 2.10, DTOP + 2.50, 0.90, panels=False, leaf=OLIVE)
    lintel(w, S(4.30) - 0.45, S(4.30) + 0.45, Z(DTOP + 2.50), hooded=False)
    window(w, S(6.00), *W2, hooded=False)
    window(w, S(1.15), *W2, hooded=False)
    # first floor (ASSUMED: the yard side is not seen): two windows and a back door under the deck
    window(w, S(6.00), *W1, hooded=False)
    window(w, S(1.15), *W1, hooded=False)
    gy = gh(3.40, WN + 0.5)                       # basement-level back door under the deck, at the yard grade
    door(w, S(3.40), gy + 0.05, gy + 2.05, gy + 2.05, 0.90, panels=False, leaf=OLIVE)
    lintel(w, S(3.40) - 0.45, S(3.40) + 0.45, Z(gy + 2.05), hooded=False)
    skin(w, -OFF, w.L + OFF, Z(WT), Z(HC_B), BRICK)
    skin(w, -OFF, w.L + OFF, Z(HB), Z(WT), CAST)
    w.db.box(-OFF - 0.02, w.L + OFF + 0.02, OFF - 0.01, OFF + 0.05, Z(WT - 0.12), Z(WT), CAST, "FTDLR")
    w.db.box(-OFF, w.L + OFF, OFF - 0.01, OFF + 0.015, Z(FRIEZE[0]), Z(FRIEZE[1]), OLIVE, "FDLR")
    downspout(w, S(-0.25), Z(gh(-0.25, WN + 0.3)), Z(HC_B))
    downspout(w, S(7.10), Z(gh(7.10, WN + 0.3)), Z(HC_B))
    emit(w, "N")
    return w


rear()


# ================================================================== side walls: brick up to the roof line
def side_top(S):
    """(s, z) outline of the brick gable end above the cornice top (massing section: mansards + low gable)"""
    return [(S(WS), Z(HC_T)), (S(MS_TOP), Z(roof_s(MS_TOP))), (S(RIDGE_V), Z(roof_s(RIDGE_V))),
            (S(MN_TOP), Z(roof_n(MN_TOP))), (S(WN), Z(HC_T))]


def side_e():
    """E wall (lawn side): blank brick on its front two thirds (SE panos); one window per floor in the rear third,
    behind the evergreen (ASSUMED)"""
    w = Wall("E", (BE, WS), (BE, WN))                                        # s = v - WS; skin face u 7.25 (lidar)
    S = lambda v: v - WS                                                     # noqa: E731
    window(w, S(7.25), *W1, width=0.76, hooded=False)
    window(w, S(7.25), *W2, width=0.76, hooded=False)
    # brick to the cornice top; above it the M_Mansard end cap (u 7.25, the same plane) is the brick gable end
    skin(w, 0.0, w.L, Z(WT), Z(HC_T), BRICK)
    skin(w, 0.0, w.L, Z(HB), Z(WT), CAST)
    w.db.box(0.0, w.L, OFF - 0.01, OFF + 0.05, Z(WT - 0.12), Z(WT), CAST, "FTDLR")
    emit(w, "E")


def side_w():
    """W wall facing the 2.9 m gap to 311 S. Craig St: blind brick (not visible from the street; ASSUMED)"""
    w = Wall("W", (WW, WN), (WW, WS))                                        # s = WN - v
    S = lambda v: WN - v                                                     # noqa: E731
    skin(w, 0.0, w.L, Z(WT), Z(HC_T), BRICK, top=side_top(S))
    skin(w, 0.0, w.L, Z(HB), Z(WT), CAST)
    emit(w, "W")


side_e()
side_w()


# ================================================================== world-space builders (grid G, z = world Z)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def fxyz(mb, P, N, m):
    o = W3((0, 0, 0))
    mb.face_xyz([W3(p) for p in P], tuple(W3(N) - o), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


def uprism(mb, u0, u1, vz, m):
    """closed prism along u from u0 to u1 with the (v, z) section vz (convex, any winding)"""
    cv = sum(p[0] for p in vz) / len(vz)
    cz = sum(p[1] for p in vz) / len(vz)
    fxyz(mb, [(u0, v, z) for v, z in vz], (-1, 0, 0), m)
    fxyz(mb, [(u1, v, z) for v, z in vz], (1, 0, 0), m)
    for (v0, z0), (v1, z1) in zip(vz, vz[1:] + vz[:1]):
        n = (0, z1 - z0, -(v1 - v0))
        if n[1] * ((v0 + v1) / 2 - cv) + n[2] * ((z0 + z1) / 2 - cz) < 0:
            n = (0, -n[1], -n[2])
        fxyz(mb, [(u0, v0, z0), (u0, v1, z1), (u1, v1, z1), (u1, v0, z0)], n, m)


def cyl(mb, uc, vc, z0, z1, r, m, n=8):
    P = [(uc + r * math.cos(2 * math.pi * k / n), vc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(n):
        k2 = (k + 1) % n
        a = 2 * math.pi * (k + 0.5) / n
        fxyz(mb, [(*P[k], z0), (*P[k2], z0), (*P[k2], z1), (*P[k], z1)], (math.cos(a), math.sin(a), 0), m)
    fxyz(mb, [(*p, z1) for p in P], (0, 0, 1), m)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()

# ================================================================== CORNICE detail: paired brackets + dentil course
BRK_U = (WW + 0.12, 2.02, 3.84, 5.47, WE - 0.12)        # pairs at the ends and between the bays (pano)


def brackets(vs, sign):
    """paired scroll brackets under the soffit (convex side profile), sign -1 = front (faces -v), +1 = rear"""
    v0 = vs
    prof = [(v0, 8.26), (v0 + sign * 0.25, 8.26), (v0 + sign * 0.23, 8.14), (v0 + sign * 0.06, 7.88),
            (v0, 7.80)]
    for u in BRK_U:
        for du in (-0.12, 0.12):
            uc = min(max(u + du, WW - 0.02), WE + 0.02)
            uprism(rd, uc - 0.045, uc + 0.045, [(v, Z(h)) for v, h in prof], OLIVE)


def dentils(v_face, sign):
    u = WW - 0.02
    while u < WE + 0.02 - 0.07:
        if all(abs(u + 0.035 - b) > 0.22 for b in BRK_U):
            va, vb = sorted((v_face, v_face + sign * 0.07))
            gbox(rd, u, u + 0.07, va, vb, Z(8.12), Z(8.24), OLIVE, "SNEWD")
        u += 0.15


brackets(BS - OFF, -1)
dentils(-1.76, -1)
brackets(BN + OFF, 1)
dentils(8.38, 1)


# ================================================================== DORMERS in the front + rear mansards
def mans_v(face, h):
    """v of the mansard face at height h"""
    if face == "S":
        return WS + (MS_TOP - WS) * (h - HC_T) / (roof_s(MS_TOP) - HC_T)
    return WN + (MN_TOP - WN) * (h - HC_T) / (roof_n(MN_TOP) - HC_T)


def dormer(face, uc, width, n_win, sill=9.05, head=10.30, cap=10.62, top=10.80):
    """window dormer standing on the cornice: olive-trimmed front with n_win 1-over-1 sashes, slate cheeks back into
    the mansard, a flat cornice cap (pano: both heads stay below the mansard top edge)"""
    sg = -1 if face == "S" else 1
    vb = mans_v(face, top) - sg * 0.15          # back plane, inside the mansard
    vf = (WS - 0.10) if face == "S" else (WN + 0.10)    # front plane (over the cornice top)
    u0, u1 = uc - width / 2, uc + width / 2
    a, b = (u0, vf), (u1, vf)
    w = Wall(f"Dormer_{face}_{uc:.1f}", a if face == "S" else b, b if face == "S" else a, off=0.0)
    S = (lambda u: u - u0) if face == "S" else (lambda u: u1 - u)          # noqa: E731
    pane = (width - 0.30 - 0.12 * (n_win - 1)) / n_win
    for k in range(n_win):
        sc = S(u0 + 0.15 + pane / 2 + k * (pane + 0.12))
        a_, b_ = sc - pane / 2, sc + pane / 2
        w.holes.append((a_, b_, Z(sill), Z(head)))
        w.mb.rect_w(a_, b_, Z(sill), Z(head), -0.06, 1, GLASS)
        sash(w, a_, b_, Z(sill), Z(head), ((Z(sill) + Z(head)) / 2 + 0.04,), (), d0=-0.06, dep=0.045)
    skin(w, 0.0, w.L, Z(HC_T), Z(cap), OLIVE, w_out=0.0, w_in=-0.06)
    w.db.box(0.04, w.L - 0.04, 0.0, 0.05, Z(sill - 0.10), Z(sill), OLIVE, "FTDLR")          # sill
    w.db.box(0.0, w.L, 0.0, 0.035, Z(head + 0.02), Z(head + 0.14), OLIVE, "FTDLR")         # head trim
    emit(w, face)
    # cheeks (slate) and the flat cap (olive, projecting)
    va, vb_ = sorted((vf, vb))
    for u in (u0, u1):
        fxyz(rf, [(u, vf, Z(HC_T)), (u, vb, Z(HC_T)), (u, vb, Z(cap)), (u, vf, Z(cap))], (1 if u == u1 else -1, 0, 0),
             SLATE)
    gbox(rf, u0 - 0.08, u1 + 0.08, min(vf + sg * 0.10, vb), max(vf + sg * 0.10, vb), Z(cap), Z(top), OLIVE)
    gbox(rd, u0 - 0.05, u1 + 0.05, min(vf + sg * 0.06, vf), max(vf + sg * 0.06, vf), Z(cap - 0.10), Z(cap), OLIVE,
         "SNEWD")                                                            # bed moulding under the cap


dormer("S", 1.85, 1.05, 1)                       # left: single window (pano)
dormer("S", 5.45, 1.95, 2)                       # right: the paired-window dormer (pano)
dormer("N", 1.45, 1.50, 2)                       # rear W (Google 3D from the N; pane count ASSUMED)
dormer("N", 5.00, 1.90, 2)                       # rear E, the wider one

# ================================================================== ROOFS: mansard top curbs, side copings, chimney caps
for face, vt in (("S", MS_TOP), ("N", MN_TOP)):
    ht = roof_s(vt) if face == "S" else roof_n(vt)
    sg = -1 if face == "S" else 1
    uprism(rd, WW - 0.06, WE + 0.06, [(vt - sg * 0.06, Z(ht - 0.02)), (vt + sg * 0.05, Z(ht - 0.08)),
                                      (vt + sg * 0.05, Z(ht + 0.03)), (vt - sg * 0.06, Z(ht + 0.03))], MEMB)
# side copings along the roof line (lidar: the roof edges sit 0.12-0.2 m outside both side walls)
for u0, u1 in ((WW - OFF - 0.10, WW + 0.12), (WE - 0.12, WE + OFF + 0.10)):
    for (va, ha), (vb, hb) in (((MS_TOP, roof_s(MS_TOP)), (RIDGE_V, roof_s(RIDGE_V))),
                               ((RIDGE_V, roof_n(RIDGE_V)), (MN_TOP, roof_n(MN_TOP)))):
        uprism(rd, u0, u1, [(va, Z(ha) - 0.04), (vb, Z(hb) - 0.04), (vb, Z(hb) + 0.07), (va, Z(ha) + 0.07)], MEMB)
    # down the near-vertical mansard edges to the cornice (outward of the slate face)
    uprism(rd, u0, u1, [(WS, Z(HC_T)), (MS_TOP, Z(roof_s(MS_TOP))), (MS_TOP - 0.08, Z(roof_s(MS_TOP)) + 0.03),
                        (WS - 0.08, Z(HC_T))], MEMB)
    uprism(rd, u0, u1, [(WN, Z(HC_T)), (MN_TOP, Z(roof_n(MN_TOP))), (MN_TOP + 0.08, Z(roof_n(MN_TOP)) + 0.03),
                        (WN + 0.08, Z(HC_T))], MEMB)
for nm, u0, u1, v0, v1, ht in CHIMNEYS:                    # cast caps + a band of corbelled brick
    gbox(rd, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, Z(ht - 0.08), Z(ht + CAP_UP), CAST)   # top above the shaft
    gbox(rd, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, Z(ht - 0.30), Z(ht - 0.20), BRICK, "SNEWTD")
for (u, v) in ((2.6, 5.4), (4.2, 0.9)):                    # plumbing vents (small, roof)
    hh = roof_s(v) if v < RIDGE_V else roof_n(v)
    cyl(rd, u, v, Z(hh - 0.05), Z(hh + 0.40), 0.05, STEEL, n=6)

# ================================================================== ENTRY: stoop, steps, rails
gd = gh(BAYS[1], WS - 0.6)
L0, L1, LV = BAYS[1] - 0.70, BAYS[1] + 0.75, BS - OFF - 1.15            # landing u 2.28..3.73, out to v -2.77
gbox(ent, L0, L1, LV, BS - OFF, Z(gd - 0.30), Z(F1 - 0.02), CAST, "SEWT")
# steps down to the W along the wall (pano), 0.85 m wide, clear of the wall by the bay-1 areaway
SV0, SV1 = LV, LV + 0.85
g_end = gh(0.8, SV0)
n = max(2, round((F1 - 0.02 - g_end) / 0.18))
rise = (F1 - 0.02 - g_end) / n
for k in range(1, n):
    u1 = L0 - 0.28 * (k - 1)
    gbox(ent, u1 - 0.28, u1, SV0, SV1, Z(g_end - 0.30), Z(F1 - 0.02 - rise * k), CAST, "SNEWT")
u_bot = L0 - 0.28 * (n - 1)
# black iron rails: picket rail on the landing front + E side, handrail down the outer side of the steps
zr = Z(F1 + 0.90)
bar(ent_d, (L0, LV + 0.04, zr), (L1 - 0.04, LV + 0.04, zr), 0.022, STEEL)
bar(ent_d, (L1 - 0.04, LV + 0.04, zr), (L1 - 0.04, BS - OFF, zr), 0.022, STEEL)
u = L0 + 0.05
while u < L1 - 0.02:
    bar(ent_d, (u, LV + 0.04, Z(F1 - 0.02)), (u, LV + 0.04, zr), 0.010, STEEL)
    u += 0.12
v = LV + 0.16
while v < BS - OFF - 0.02:
    bar(ent_d, (L1 - 0.04, v, Z(F1 - 0.02)), (L1 - 0.04, v, zr), 0.010, STEEL)
    v += 0.12
bar(ent_d, (u_bot + 0.05, LV + 0.04, Z(g_end + 0.90)), (L0, LV + 0.04, zr), 0.022, STEEL)
for uu in (u_bot + 0.05, (u_bot + L0) / 2):
    hh = g_end + (F1 - g_end) * (uu - u_bot) / (L0 - u_bot)
    bar(ent_d, (uu, LV + 0.04, Z(hh - 0.05)), (uu, LV + 0.04, Z(hh + 0.90)), 0.018, STEEL)

# ================================================================== REAR DECK: posts to grade, picket rail, joist band
RT = DTOP + 0.88                                                           # rail tops (lidar 5.5-5.7)
for (u, v) in ((DU0 + 0.07, DV1 - 0.07), ((DU0 + DU1) / 2, DV1 - 0.07), (DU1 - 0.07, DV1 - 0.07)):
    g = gh(u, v)
    gbox(ent, u - 0.07, u + 0.07, v - 0.07, v + 0.07, Z(g - 0.2), Z(RT), WOOD, "SNEWT")
for (u, v) in ((DU0 + 0.07, BN + OFF + 0.08), (DU1 - 0.07, BN + OFF + 0.08)):   # posts at the wall (rail ends)
    gbox(ent_d, u - 0.05, u + 0.05, v - 0.05, v + 0.05, Z(DTOP), Z(RT), WOOD, "SNEWT")
gbox(ent_d, DU0, DU1, DV1 - 0.02, DV1 + 0.03, Z(DTOP - 0.30), Z(DTOP), WOOD, "SNEWD")  # rim joist
runs = (((DU0 + 0.07, DV1 - 0.07), (DU1 - 0.07, DV1 - 0.07)),
        ((DU0 + 0.07, BN + OFF + 0.08), (DU0 + 0.07, DV1 - 0.07)),
        ((DU1 - 0.07, BN + OFF + 0.08), (DU1 - 0.07, DV1 - 0.07)))
for (a, b) in runs:
    bar(ent_d, (*a, Z(RT)), (*b, Z(RT)), 0.035, WOOD)
    bar(ent_d, (*a, Z(DTOP + 0.10)), (*b, Z(DTOP + 0.10)), 0.025, WOOD)
    A, B = Vector(a), Vector(b)
    k = max(2, round((B - A).length / 0.13))
    for i in range(1, k):
        p = A + (B - A) * (i / k)
        bar(ent_d, (p.x, p.y, Z(DTOP + 0.10)), (p.x, p.y, Z(RT)), 0.018, WOOD)
# The deck stair is NOT modelled: Google 3D shows one, but the lidar has only sparse wall returns W of the deck
# (u -0.4..2.2, v 7.9..8.4, h 3.2-7.1) and nothing over the yard, so its run is unresolved (NOTES.md).

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0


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
tris, total, mats = {}, 0, set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        mats |= {s.material.name for s in o.material_slots if s.material}
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), sorted(mats))
print("STOOP grade", round(gd, 2), "steps", n, "rise", round(rise, 3), "bottom u", round(u_bot, 2), "grade", round(g_end, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
for k in ("worst_cells", "lidar_only_sample_xy", "model_only_sample_xy"):
    r.pop(k, None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
