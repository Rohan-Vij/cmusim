# 4631-4633 Filmore St. (CMU-owned 1999 frame townhouse pair; OSM way/543159689): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/filmore_4631_4633.blend \
#       --python blender/reference/filmore_4631_4633/src/facades.py
# 1. re-execs massing.py (rebuilds FILMORE_4631_4633_MASSING; no verify / save), 2. rebuilds every other child
# collection of FILMORE_4631_4633 (FACADE_S / N / E / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs,
# 4. lidar check, save. Walls with openings get a lap-siding skin 0.06 m proud of the massing face, with the openings
# recessed back to the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano V3QEyQcFD_hCU5KYyOvvXg (Filmore St centreline, ~u -154.6, heading 355): 4631 head-on.
#     Entry strip (W): one 1-over-1 window per upper floor, the front door (dark red frame, full storm glass) with a
#     glass transom lettered "4631"; bay (E): two 1-over-1 windows per upper floor, three windows behind the porch
#     deck under a tan fabric awning; downspout on the entry / bay corner; white square porch posts; rust-brown metal
#     deck rail with horizontal cables; concrete stairs up from the sidewalk on the W, between planter walls; beige
#     panel garage door with a row of four lights under the deck. Brown (clay) sashes, white casings and sills.
#   Street View Nov 2024, pano L_SlLoxBkqjS1G0Tg78qOg (in front of 4634, heading 345): 4633 head-on from the SW. Same
#     layout (entry window + 2 bay windows per upper floor, door + transom "4633", 3 windows behind the deck, cable
#     rail); the front gable spans the whole bay on BOTH units (massing.py now builds it that way); the garage door
#     sits in a well under the deck; stairs up on the W between block planter walls.
#   Street View Nov 2024, pano CaiFaptIYHx-j4BqcWf-3g (in front of 4636, heading 315): the 4633 E wall: plain pale
#     siding, a column of windows ~1.6 m behind the bay corner and one near the rear (L2, L3).
#   Google Maps 3D, from the N (heading 185): 4631 rear: a dark band of openings under the rear canopy (balcony);
#     4633 rear: two windows per floor; plumbing vents on the rear slopes; one skylight per unit on the front slope.
#   Not seen (ASSUMED, marked below): the 4631 W wall (tree), the 4631 rear decks' levels (from lidar returns only),
#     the lean-to's enclosure, the 4633 rear ground floor.
# Frame: G = building grid (massing.py): u east along Filmore St, v north; the street front faces -v.
#   Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "filmore_4631_4633", "FILMORE_4631_4633"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, plane = MS["G"], MS["plane"]
T_ROOF, PARTY_U = MS["T_ROOF"], MS["PARTY_U"]
W_S, W_N, E_S, E_N = MS["W_S"], MS["W_N"], MS["E_S"], MS["E_N"]
Z_BASE_W, Z_BASE_E = MS["Z_BASE_W"], MS["Z_BASE_E"]
W_FG, E_FG = MS["W_FG"], MS["E_FG"]                 # (peak u, slope) of the front gables
W_PORCH, E_PORCH = MS["W_PORCH"], MS["E_PORCH"]
W_CAN, W_LEANTO = MS["W_CAN"], MS["W_LEANTO"]
DEM = MS["dem"]

# W unit (4631) lines
WU0, WSPL = MS["W_WALL_U0"], MS["W_SPLIT_U"]                       # -155.75, -154.35
WV_ENT, WV_BAY, WV_N = MS["W_WALL_ENTRY_V"], MS["W_WALL_BAY_V"], MS["W_WALL_N_V"]   # 69.90, 69.35, 79.55
# E unit (4633) lines
EU1, ESPL = MS["E_WALL_U1"], MS["E_SPLIT_U"]                       # -144.45, -148.00
EV_ENT, EV_BAY, EV_N = MS["E_WALL_ENTRY_V"], MS["E_WALL_BAY_V"], MS["E_WALL_N_V"]   # 71.70, 71.05, 81.30

OFF, GW = 0.06, 0.015           # siding skin / glass plane (w, m outward of the massing wall)
# Floor levels. Porch floors are the massing's (W 0.60, E -0.45). The upper floors are set by the windows: the L2 sills
# must clear the porch roof where it meets the wall (W 3.96-4.18, E 2.93-3.17), and the L3 heads sit ~0.75 under the
# front wall top (W 9.00, E 7.96), as in both head-on views. E = W - 1.03 (the measured roof step).
FW = {"F1": 0.60, "F2": 3.50, "F3": 6.30}
FE = {k: round(v - 1.03, 2) for k, v in FW.items()}
FE["F1"] = MS["E_PORCH_FLOOR"]

SID_W, SID_E = "MAT_SidingCream", "MAT_SidingWhite"
ROOF, WHITE, CONC = "MAT_RoofShingle", "MAT_TrimWhite", "MAT_Concrete"
GLASS, SASH, AWN = "MAT_Glass", "MAT_SashBrown", "MAT_AwningTan"


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
    return dem_at(*G(u, v))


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
mat(SASH, (0.33, 0.21, 0.15), 0.6)                        # clay-brown vinyl sashes, door frames, cable deck rails
mat(AWN, (0.58, 0.48, 0.36), 0.9, cull=False)             # 4631's tan fabric awning over the porch windows
assert all(n in bpy.data.materials for n in (SID_W, SID_E, ROOF, WHITE, CONC))       # massing.py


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


# ------------------------------------------------------------------ skin with holes
def skin(W, s0, s1, z0, z1, m, top=None, w_out=None, w_in=GW):
    """Siding face at w_out over s0..s1, z0..z1 with the wall's holes (a, b, za, zb[, kind]) cut out and revealed back
    to w_in (kind "stepped" = a door: no bottom reveal). `top`: extra polygon (s, z) at w_out above z1 (gable /
    sloped wall top), drawn as given."""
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


# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, rails=(), splits=(), fw=0.055, d0=GW, dep=0.04, m=SASH):
    """brown vinyl sash / door frame with horizontal rails at heights and vertical splits at fractions"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for z in rails:
        W.db.box(a + fw, b - fw, d0, d1 + 0.01, z - 0.035, z + 0.035, m, "FTD")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.03, x + 0.03, d0, d1, za + fw, zh - fw, m, "FLR")


def casing(W, a, b, za, zh, cw=0.10, sill=True):
    """white flat casing round the opening, on the siding (both head-on views), and a white sill"""
    w0, w1 = W.off - 0.005, W.off + 0.022
    W.db.box(a - cw, b + cw, w0, w1, zh, zh + cw + 0.02, WHITE, "FTLR")
    W.db.box(a - cw, a, w0, w1, za, zh, WHITE, "FL")
    W.db.box(b, b + cw, w0, w1, za, zh, WHITE, "FR")
    if sill:
        W.db.box(a - cw - 0.03, b + cw + 0.03, w0, W.off + 0.05, za - 0.05, za + 0.008, WHITE, "FTDLR")  # 8 mm over the reveal


def window(W, sc, width, za, zh, dh=True, splits=()):
    """1-over-1 double-hung window: glass at GW, brown sash with a meeting rail, white casing and sill"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash(W, a, b, za, zh, ((za + zh) / 2,) if dh else (), splits)
    casing(W, a, b, za, zh)


def slider(W, sc, width, za, zh):
    """sliding glass door (rear decks; ASSUMED type): two panels, brown frame, white casing"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped"))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash(W, a, b, za, zh, (), (0.5,), fw=0.07)
    casing(W, a, b, za, zh, sill=False)


SIGNS = []


def door(W, sc, za, number, width=0.86, h=2.05, tr=0.42):
    """front door (head-on views): dark red-brown frame and door, full-height storm glass, a glass transom with the
    house number over it, white casing"""
    a, b = sc - width / 2, sc + width / 2
    zh, zt = za + h, za + h + tr
    W.holes.append((a, b, za, zt, "stepped"))
    W.mb.rect_w(a, b, za, zh, GW, 1, SASH)                                   # door leaf
    W.db.rect_w(a + 0.14, b - 0.14, za + 0.25, zh - 0.18, GW + 0.045, 1, GLASS)   # storm-door glass
    sash(W, a, b, za, zh, (), (), fw=0.10, dep=0.045)                         # storm-door frame
    W.mb.rect_w(a, b, zh, zt, GW, 1, GLASS)                                  # transom
    sash(W, a, b, zh - 0.02, zt, (), (), fw=0.05)
    W.db.box(sc + width / 2 - 0.22, sc + width / 2 - 0.16, GW + 0.045, GW + 0.08, za + 0.95, za + 1.10, WHITE, "FTDLR")
    casing(W, a, b, za, zt, sill=False)
    W.mb.box(a - 0.05, b + 0.05, GW, W.off + 0.04, za - 0.03, za, WHITE, "FTLR")   # threshold
    # the house number is lettered on the transom glass: a thin panel on it carries the wording
    SIGNS.append((W, sc, zh + 0.05, zt - 0.06, number))


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")


def even(a, b, n):
    return [a + (b - a) * k / (n - 1) for k in range(n)]


# ================================================================== levels / tops
def wall_top_s(ps, v):          # front wall top (under the S roof slab) at wall line v
    return plane(ps, v) - T_ROOF


def wall_top_n(pn, v):
    return plane(pn, v) - T_ROOF


def gable_top(fg, pk_z, z1, s_of_u):
    """the front-gable skin triangle (s, z) above the bay wall top z1, up to the gable roof's underside"""
    pk_u, slope = fg
    zp = pk_z - T_ROOF - 0.02
    du = (zp - z1) / slope
    return [(s_of_u(pk_u - du), z1), (s_of_u(pk_u + du), z1), (s_of_u(pk_u), zp)]


def front(tag, sid, F, ps, fg, pk_z, u0, split, u1, v_ent, v_bay, ent_c, bay_c, number, z_base):
    """S (street) elevation of one unit: entry strip (door + one window per upper floor) and bay (3 porch windows,
    two windows per upper floor, the full-width front gable)"""
    # entry strip
    w = Wall(f"{tag}_S_Entry", (u0, v_ent), (split, v_ent))
    S = lambda u: u - u0                                                     # noqa: E731
    door(w, S(ent_c), F["F1"], number)
    window(w, S(ent_c), 0.66, F["F2"] + 0.85, F["F2"] + 2.30)
    window(w, S(ent_c), 0.66, F["F3"] + 0.70, F["F3"] + 1.95)
    skin(w, -OFF, w.L, F["F1"], wall_top_s(ps, v_ent), sid)
    downspout(w, w.L - 0.10, plane(MS[f"{tag}_PORCH"][4], v_ent) + 0.02, wall_top_s(ps, v_ent) + 0.12)
    emit(w, "S")
    # bay
    w = Wall(f"{tag}_S_Bay", (split, v_bay), (u1, v_bay))
    S = lambda u: u - split                                                  # noqa: E731
    for k in (-1, 0, 1):                                                      # 3 windows behind the deck
        window(w, S(bay_c + 0.84 * k), 0.72, F["F1"] + 0.70, F["F1"] + 2.15)
    for k in (-1, 1):                                                         # 2 per upper floor
        window(w, S(bay_c + 0.92 * k), 0.80, F["F2"] + 0.85, F["F2"] + 2.30)
        window(w, S(bay_c + 0.92 * k), 0.80, F["F3"] + 0.70, F["F3"] + 1.95)
    z1 = wall_top_s(ps, v_bay)
    skin(w, 0.0, w.L + (OFF if tag == "W" else OFF), F["F1"], z1, sid, top=gable_top(fg, pk_z, z1, S))
    emit(w, "S")
    # bay side return (0.55-0.65 m, between the bay face and the recessed entry strip): plain siding over the porch
    return w


# ================================================================== S (street) elevations
front("W", SID_W, FW, W_S, W_FG, MS["W_FG_Z"], WU0, WSPL, PARTY_U, WV_ENT, WV_BAY, (WU0 + WSPL) / 2, -151.95, "4631",
      Z_BASE_W)                                  # export pass: door on the 1.75 m strip centre, bay on the gable peak
front("E", SID_E, FE, E_S, E_FG, MS["E_FG_Z"], PARTY_U, ESPL, EU1, EV_ENT, EV_BAY, -148.93, -146.22, "4633", Z_BASE_E)


# ================================================================== N (rear) elevations
def rear_w():
    """4631 rear (export pass, review defect 2; raw points under the canopy, u -155.4..-150.5, v 79.6..80.65):
    - 25 returns at z 2.8-3.9, median 3.42, p90 3.54, flat: a deck at the L2 floor (3.50), reached by a sliding door.
    - 44 returns at z 4.8-6.1, median 5.54, on a plane falling 0.70 / m away from the wall (6.00 at the wall, 5.30 at
      v 80.6; med |res| 0.065): a sloped surface, not a floor. Modelled as a shingled pent roof over the L2 deck, under
      the L3 floor (6.30).
    - The canopy (8.42 -> 8.00) covers the L3 openings (Google 3D from the N: a dark band under the canopy): a wide
      paired window and a single, no balcony (an L3 floor at 6.30 would leave < 2 m under the canopy).
    Two L1 windows below the deck. Door / window types ASSUMED."""
    w = Wall("W_N", (PARTY_U, WV_N), (WU0, WV_N))                            # s = PARTY_U - u
    S = lambda u: PARTY_U - u                                                 # noqa: E731
    for u, wd in ((-155.05, 0.70), (-151.30, 0.80)):
        window(w, S(u), wd, FW["F1"] + 0.85, FW["F1"] + 2.25)
    slider(w, S(-153.60), 1.60, DECK_LO, DECK_LO + 2.05)
    window(w, S(-151.30), 0.80, DECK_LO + 0.85, DECK_LO + 2.05)
    window(w, S(-153.60), 1.60, FW["F3"] + 0.60, FW["F3"] + 1.82, splits=(0.5,))
    window(w, S(-151.30), 0.80, FW["F3"] + 0.60, FW["F3"] + 1.82)
    zt = wall_top_n(W_N, WV_N)
    zg = gz(-153.0, WV_N + 0.5)
    skin(w, -OFF, w.L + OFF, zg + 0.25, zt, SID_W)
    w.mb.rect_w(-OFF, w.L + OFF, Z_BASE_W, zg + 0.25, OFF, 1, CONC)          # foundation strip
    for sd in (0.12, w.L - 0.15):                                             # each downspout to its own grade
        downspout(w, sd, gz(PARTY_U - sd, WV_N + OFF + 0.06) - 0.05, zt + 0.12)
    emit(w, "N")


def rear_e():
    """4633 rear (Google 3D from the N: two windows per floor). L1 sits ~1.7 m over the yard (ground -2.15):
    concrete foundation below it. ASSUMED: windows only, no rear door."""
    w = Wall("E_N", (EU1, EV_N), (PARTY_U, EV_N))                            # s = EU1 - u
    S = lambda u: EU1 - u                                                     # noqa: E731
    for u in (-148.70, -145.70):
        window(w, S(u), 0.80, FE["F1"] + 0.85, FE["F1"] + 2.25)
        window(w, S(u), 0.80, FE["F2"] + 0.85, FE["F2"] + 2.30)
        window(w, S(u), 0.80, FE["F3"] + 0.70, FE["F3"] + 1.95)
    zt = wall_top_n(E_N, EV_N)
    skin(w, -OFF, w.L, FE["F1"] - 0.25, zt, SID_E)
    skin(w, -OFF, w.L, Z_BASE_E, FE["F1"] - 0.25, CONC)
    downspout(w, 0.15, gz(-144.6, EV_N + 0.5), zt + 0.12)
    emit(w, "N")


# 4631 rear deck at the L2 floor (lidar returns under the canopy: median 3.42, p90 3.54); see rear_w()
DECK_LO = FW["F2"]
PENT = (6.00, 5.26)        # pent roof over the deck: top z at the wall (v 79.55) and at v 80.70 (plane fit, 44 returns)
rear_w()
rear_e()


# ================================================================== E wall of 4633 (seen from the SE, Nov 2024)
def side_e():
    w = Wall("E_E", (EU1, EV_BAY), (EU1, EV_N))                              # s = v - EV_BAY
    S = lambda v: v - EV_BAY                                                  # noqa: E731
    vf, vr = 72.65, 79.40                    # SE view: a column just behind the bay corner and one near the rear
    window(w, S(vf), 0.72, FE["F1"] + 0.85, FE["F1"] + 2.15)
    for v in (vf, vr):
        window(w, S(v), 0.72, FE["F2"] + 0.85, FE["F2"] + 2.20)
        window(w, S(v), 0.72, FE["F3"] + 0.70, FE["F3"] + 1.90)
    zf, zn = wall_top_s(E_S, EV_BAY), wall_top_n(E_N, EV_N)
    vr_, zr_ = MS["vre"], MS["zre"] - T_ROOF
    z1 = min(zf, zn)
    topl = [(0.0, z1), (w.L, z1), (S(EV_N), zn), (S(vr_), zr_), (S(EV_BAY), zf)]
    skin(w, 0.0, w.L, FE["F1"] - 0.25, z1, SID_E, top=topl)
    skin(w, 0.0, w.L, Z_BASE_E, FE["F1"] - 0.25, CONC)
    emit(w, "E")


side_e()


# ================================================================== W wall of 4631 (behind the big tree: ASSUMED)
def side_w():
    w = Wall("W_W", (WU0, WV_N), (WU0, WV_ENT))                              # s = WV_N - v
    S = lambda v: WV_N - v                                                    # noqa: E731
    v1 = 72.10                                # ASSUMED: one window a floor ahead of the lean-to / chimney chase
    window(w, S(v1), 0.72, FW["F1"] + 0.85, FW["F1"] + 2.15)
    window(w, S(v1), 0.72, FW["F2"] + 0.85, FW["F2"] + 2.20)
    window(w, S(v1), 0.72, FW["F3"] + 0.70, FW["F3"] + 1.90)
    window(w, S(78.40), 0.60, FW["F3"] + 0.90, FW["F3"] + 1.90)              # ASSUMED: over the lean-to
    zf, zn = wall_top_s(W_S, WV_ENT), wall_top_n(W_N, WV_N)
    vr_, zr_ = MS["vrw"], MS["zrw"] - T_ROOF
    z1 = min(zf, zn)
    topl = [(0.0, z1), (w.L, z1), (S(WV_ENT), zf), (S(vr_), zr_), (S(WV_N), zn)]
    zg = gz(WU0 - 0.5, 72.0)
    skin(w, 0.0, w.L, zg + 0.25, z1, SID_W, top=topl)
    skin(w, 0.0, w.L, Z_BASE_W, zg + 0.25, CONC)
    emit(w, "W")


side_w()


# ================================================================== world-space builders (grid G)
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


# ================================================================== corner boards (white, both head-on views)
def corner(u, v, z0, z1, k=0.08):
    gbox(ent_d, u - k, u + k, v - k, v + k, z0, z1, WHITE, "SNEWT")


for u, v, z0, z1 in ((WU0, WV_ENT, FW["F1"], wall_top_s(W_S, WV_ENT)), (WSPL, WV_BAY, FW["F1"], wall_top_s(W_S, WV_BAY)),
                     (PARTY_U, WV_BAY, FE["F1"], wall_top_s(W_S, WV_BAY)), (WU0, WV_N, Z_BASE_W + 2.0, wall_top_n(W_N, WV_N)),
                     (PARTY_U, EV_ENT, FE["F1"], wall_top_s(E_S, EV_ENT)), (ESPL, EV_BAY, FE["F1"], wall_top_s(E_S, EV_BAY)),
                     (EU1, EV_BAY, FE["F1"] - 0.25, wall_top_s(E_S, EV_BAY)), (EU1, EV_N, FE["F1"] - 0.25, wall_top_n(E_N, EV_N)),
                     (PARTY_U, EV_N, FE["F1"] - 0.25, wall_top_n(E_N, EV_N))):
    corner(u, v, z0, z1)


# ================================================================== ENTRY: porches, posts, deck rails, stairs, garages
def rail_run(mb, a, b, zf, h=1.0, n_cab=6, post=1.25):
    """rust-brown metal deck rail with horizontal cables (head-on views): posts, top + bottom rail, cables"""
    A, B = Vector((*a, 0.0)), Vector((*b, 0.0))           # grid (u, v)
    L = (B - A).length
    n = max(1, round(L / post))
    for k in range(n + 1):
        p = A + (B - A) * (k / n)
        bar(mb, (p.x, p.y, zf), (p.x, p.y, zf + h), 0.025, SASH)
    bar(mb, (A.x, A.y, zf + h), (B.x, B.y, zf + h), 0.03, SASH)
    bar(mb, (A.x, A.y, zf + 0.10), (B.x, B.y, zf + 0.10), 0.02, SASH)
    for k in range(1, n_cab + 1):
        z = zf + 0.10 + (h - 0.14) * k / (n_cab + 1)
        bar(mb, (A.x, A.y, z), (B.x, B.y, z), 0.006, SASH)


def porch(tag, F1, pp, posts, deck_u0, deck_u1, side_u, gar_u, ground_door):
    pu0, pu1, pv0, pv1, pl = pp
    vf = pv0 + 0.20                                                  # garage-box front (massing.py)
    vp = vf + 0.10                                                   # post line
    for u in posts:                                                  # white square posts (head-on: 3 per porch)
        z_top = plane(pl, vp) - 0.15
        gbox(ent, u - 0.065, u + 0.065, vp - 0.065, vp + 0.065, F1, z_top, WHITE, "SNEW")
        gbox(ent_d, u - 0.09, u + 0.09, vp - 0.09, vp + 0.09, F1, F1 + 0.18, WHITE, "SNEWT")      # base trim
        gbox(ent_d, u - 0.09, u + 0.09, vp - 0.09, vp + 0.09, z_top - 0.14, z_top, WHITE, "SNEWD")  # capital
    # white deck fascia over the garage front (head-on: a light band under the rail)
    gbox(ent_d, pu0 + 0.15, pu1 - (0.0 if tag == "W" else 0.10), vf - 0.03, vf, F1 - 0.28, F1, WHITE, "SWET")
    # deck rail over the bay part, and its open end
    rail_run(ent_d, (deck_u0, vp), (deck_u1, vp), F1)
    rail_run(ent_d, (side_u, vp), (side_u, MS[f"{tag}_WALL_BAY_V"] - 0.05), F1)
    # garage door under the deck (head-on: W beige 4-section door with a row of 4 lights; E dark door in a well)
    g0, g1 = gar_u
    zt = ground_door + 2.10
    gw = Wall(f"{tag}_Garage", (g0, vf), (g1, vf), off=0.0)
    L = gw.L
    gw.mb.rect_w(0.0, L, ground_door, zt, 0.012, 1, SID_W if tag == "W" else CONC)
    for k in range(1, 4):
        z = ground_door + (zt - ground_door) * k / 4
        gw.db.box(0.02, L - 0.02, 0.012, 0.022, z - 0.012, z + 0.012, WHITE, "FTD")
    if tag == "W":
        zw0 = ground_door + 2.10 * 0.75 + 0.12
        for k in range(4):
            a = 0.18 + k * (L - 0.36) / 4 + 0.06
            gw.db.rect_w(a, a + (L - 0.36) / 4 - 0.12, zw0, zw0 + 0.22, 0.024, 1, GLASS)
    gw.db.box(-0.10, 0.0, 0.0, 0.04, ground_door, zt + 0.10, WHITE, "FTLR")
    gw.db.box(L, L + 0.10, 0.0, 0.04, ground_door, zt + 0.10, WHITE, "FTLR")
    gw.db.box(-0.10, L + 0.10, 0.0, 0.04, zt, zt + 0.10, WHITE, "FTDLR")
    emit(gw, "S")
    # garage apron (concrete) from the door to the sidewalk
    fxyz(ent, [(g0, 63.6, gz(g0, 63.6) - 0.03), (g1, 63.6, gz(g1, 63.6) - 0.03), (g1, vf, ground_door + 0.02),
               (g0, vf, ground_door + 0.02)], (0, 0, 1), CONC)


def stairs(tag, u0, u1, v_top, z_top, z_bot, v_min=63.7, rail_sides=(True, True), cheek=0.20):
    """straight concrete stairs from the porch front down toward the sidewalk, with concrete cheek / planter walls and
    rust-brown handrails (head-on views)"""
    n = max(1, round((z_top - z_bot) / 0.18))
    rise = (z_top - z_bot) / n
    run = min(0.28, (v_top - v_min) / max(1, n - 1))
    for k in range(1, n):
        v0 = v_top - run * k
        gbox(ent, u0, u1, v0, v0 + run, z_bot - 0.3, z_top - rise * k, CONC, "SEWT")
    v_bot = v_top - run * (n - 1)
    for i, (ua, ub) in enumerate(((u0 - cheek, u0), (u1, u1 + cheek))):
        uprism(ent, ua, ub, [(v_bot - 0.3, z_bot - 0.3), (v_top, z_bot - 0.3), (v_top, z_top + 0.15),
                             (v_bot - 0.3, z_bot + 0.45)], CONC)
        if rail_sides[i]:
            uc = ua + cheek / 2
            zr0, zr1 = z_bot + 0.45 + 0.85, z_top + 0.15 + 0.85
            bar(ent_d, (uc, v_bot - 0.2, zr0), (uc, v_top, zr1), 0.022, SASH)
            for (vv, zz, zb) in ((v_bot - 0.2, zr0, z_bot + 0.45), (v_top - 0.05, zr1, z_top + 0.15),
                                 ((v_bot + v_top) / 2, (zr0 + zr1) / 2, (z_bot + z_top) / 2 + 0.3)):
                bar(ent_d, (uc, vv, zb), (uc, vv, zz), 0.02, SASH)
    print(tag, "STAIRS", n, "risers", round(rise, 3), "run", round(run, 3), "v", round(v_bot, 2), "..", v_top)


# W (4631): posts at the W corner, the entry / deck divide and the E end; deck over the bay part; stairs up on the W
g_w = gz(-152.5, 66.8)
porch("W", FW["F1"], W_PORCH, (-155.90, WSPL, PARTY_U - 0.10), WSPL, PARTY_U - 0.10, PARTY_U - 0.10,
      (-153.70, -151.30), round(g_w, 2))
stairs("W", -155.50, -154.25, W_PORCH[2] + 0.20, FW["F1"], gz(-154.9, 64.2))    # on the door axis (u -154.875)
# E (4633)
g_e = gz(-146.0, 68.8)
porch("E", FE["F1"], E_PORCH, (PARTY_U + 0.10, ESPL, E_PORCH[1] - 0.20), ESPL, E_PORCH[1] - 0.20, E_PORCH[1] - 0.20,
      (-147.35, -144.75), round(g_e, 2))
stairs("E", -149.70, -148.30, E_PORCH[2] + 0.20, FE["F1"], gz(-149.0, 66.3), rail_sides=(True, False))

# 4631 tan fabric awning over the three deck windows (head-on: from just under the porch ceiling to the window heads,
# ~0.8 m out, with a short valance)
aw0, aw1 = WSPL + 0.12, PARTY_U - 0.20
z_aw_top = plane(W_PORCH[4], WV_BAY) - 0.15 - 0.10
z_aw_lo = FW["F1"] + 1.90                                         # export pass: valance bottom 2.30 (lidar 2.1-2.4)
v_aw = W_PORCH[2] + 0.10                                          # out to the porch-roof edge (pano L_Sl..., lidar v 66.0-66.5)
for nrm in ((0, -0.6, 1), (0, 0.6, -1)):
    fxyz(ent_d, [(aw0, WV_BAY - OFF, z_aw_top), (aw1, WV_BAY - OFF, z_aw_top), (aw1, v_aw, z_aw_lo),
                 (aw0, v_aw, z_aw_lo)], nrm, AWN)
    fxyz(ent_d, [(aw0, v_aw, z_aw_lo), (aw1, v_aw, z_aw_lo), (aw1, v_aw, z_aw_lo - 0.22), (aw0, v_aw, z_aw_lo - 0.22)],
         (0, -nrm[1], 0), AWN)
# open sides: an extended retractable awning (pano L_Sl... sees it from the side)

# 4631 rear deck at L2 under a pent roof, both under the canopy (see rear_w()): slab, cable rail on the three open sides,
# two white posts from grade up to the canopy; the pent roof is shingled like the main roofs.
cu0, cu1, cv0, cv1, cz0, cz1 = W_CAN
gbox(ent, cu0, cu1, cv0 + 0.06, cv1 - 0.05, DECK_LO - 0.25, DECK_LO, SASH)     # brown composite deck boards (ASSUMED)
rail_run(ent_d, (cu0 + 0.05, cv1 - 0.08), (cu1 - 0.05, cv1 - 0.08), DECK_LO)
rail_run(ent_d, (cu0 + 0.05, cv0 + 0.06), (cu0 + 0.05, cv1 - 0.08), DECK_LO)
rail_run(ent_d, (cu1 - 0.05, cv0 + 0.06), (cu1 - 0.05, cv1 - 0.08), DECK_LO)
pv1 = cv1 + 0.05
uprism(rf, cu0, cu1, [(cv0 + OFF, PENT[0] - 0.12), (pv1, PENT[1] - 0.12), (pv1, PENT[1]), (cv0 + OFF, PENT[0])], ROOF)
gbox(rd, cu0 - 0.01, cu1 + 0.01, pv1, pv1 + 0.025, PENT[1] - 0.20, PENT[1] + 0.01, WHITE, "NEWTD")  # white fascia, pent roof edge
for u in (cu0 + 0.08, cu1 - 0.08):
    g = gz(u, cv1)
    gbox(ent, u - 0.07, u + 0.07, cv1 - 0.19, cv1 - 0.05, g - 0.2, cz1 - 0.12, WHITE, "SNEW")
# Behind the canopy (v 80.7..83.5) the lidar has a layer at z 4.0-5.5 (192 returns) that is NOT modelled: it is not
# flat (plane fit med |res| 0.44, p50 per 1 m cell 3.9-5.3, rising to 5.6-5.8 by v 84), a 1 m strip at u -154..-153 sits
# ~2 m lower at every v, a deck at L2 would put the returns at 3.5 (only 25 of 192 are at 3.0-4.0), and the same layer
# continues W of the building line (u -158..-156.5, median 4.69) and behind 4633 (v 82-85, median 4.39, |res| 0.75),
# whose L2 is at 2.47. Verdict: rear-yard tree / shrub crowns (the area is in tree shadow in the top-down).
# No rear stair: the flat-roofed neighbour (way/543159701) stands 2-4 m behind, and the lidar sees nothing
# under the canopy's ends. The decks are reached from inside.

# W lean-to (ASSUMED an open cover: the trees hide it): two slim white posts at its outer corners
lu0, lu1, lv0, lv1, lp = W_LEANTO
z_lo = lp[0] + lp[1] * (lu0 + 0.15) + lp[2] * (lv0 + lv1) / 2 - 0.15
for v in (lv0 + 0.12, lv1 - 0.12):
    g = gz(lu0 + 0.15, v)
    gbox(ent, lu0 + 0.08, lu0 + 0.20, v - 0.06, v + 0.06, g - 0.2, z_lo, WHITE, "SNEW")

# ================================================================== ROOFS: gutters, downspouts, skylights, vents
GT = 0.12


def gutter(u0, u1, v_e, z_e, side):
    """white K-gutter on the fascia (side 'S' = gutter in front (-v) of the eave line, 'N' behind it)"""
    if side == "S":
        gbox(rd, u0, u1, v_e - GT, v_e, z_e - 0.17, z_e - 0.03, WHITE, "SEWD")
    else:
        gbox(rd, u0, u1, v_e, v_e + GT, z_e - 0.17, z_e - 0.03, WHITE, "NEWD")


gutter(MS["W_RAKE_U"], WSPL, MS["W_EAVE_ENTRY_V"], plane(W_S, MS["W_EAVE_ENTRY_V"]), "S")
gutter(MS["W_RAKE_U"], PARTY_U, MS["W_EAVE_N_V"], plane(W_N, MS["W_EAVE_N_V"]), "N")
gutter(PARTY_U, ESPL, MS["E_EAVE_ENTRY_V"], plane(E_S, MS["E_EAVE_ENTRY_V"]), "S")
gutter(PARTY_U, MS["E_RAKE_U"], MS["E_EAVE_N_V"], plane(E_N, MS["E_EAVE_N_V"]), "N")
# porch-roof gutters
for pp in (W_PORCH, E_PORCH):
    gutter(pp[0], pp[1], pp[2], plane(pp[4], pp[2]), "S")


def skylight(u0, u1, v0, v1, ps):
    """curb-mounted skylight on a front slope (Google top-down: one light rectangle per unit)"""
    za, zb = plane(ps, v0) + 0.01, plane(ps, v1) + 0.01
    h = 0.12
    fxyz(rf, [(u0, v0, za + h), (u1, v0, za + h), (u1, v1, zb + h), (u0, v1, zb + h)], (0, -0.3, 1), GLASS)
    uprism(rf, u0 - 0.05, u0, [(v0, za - 0.05), (v1, zb - 0.05), (v1, zb + h), (v0, za + h)], SASH)
    uprism(rf, u1, u1 + 0.05, [(v0, za - 0.05), (v1, zb - 0.05), (v1, zb + h), (v0, za + h)], SASH)
    uprism(rf, u0, u1, [(v0 - 0.05, za - 0.07), (v0, za - 0.05), (v0, za + h), (v0 - 0.05, za + h - 0.02)], SASH)
    uprism(rf, u0, u1, [(v1, zb - 0.05), (v1 + 0.05, zb - 0.03), (v1 + 0.05, zb + h + 0.02), (v1, zb + h)], SASH)


skylight(-155.45, -154.70, 72.20, 73.40, W_S)
skylight(-149.35, -148.60, 74.00, 75.20, E_S)
# plumbing vents on the rear slopes (Google 3D from the N: dark dots)
VR_W, VR_E = MS["vrw"] + 0.45, MS["vre"] + 0.45                  # top-down: ~3 dots per unit close to the ridge
for (u, v, pn) in ((-154.9, VR_W, W_N), (-152.9, VR_W, W_N), (-151.0, VR_W, W_N),
                   (-148.4, VR_E, E_N), (-146.8, VR_E, E_N), (-145.3, VR_E, E_N)):
    cyl(rd, u, v, plane(pn, v) - 0.05, plane(pn, v) + 0.35, 0.05, SASH, n=6)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0

# ================================================================== signs: house numbers on the transoms
for i, (W, sc, z0, z1, text) in enumerate(SIGNS, 1):
    sg = MB()
    sg.box(sc - 0.30, sc + 0.30, GW + 0.005, GW + 0.015, z0, z1, GLASS, "FBTDLR")
    name = f"SIGN_{i}"
    ob = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = W.M
    ob["text"] = text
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
print("FLOORS W", FW, "E", FE, "GARAGE FLOORS", round(g_w, 2), round(g_e, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
r.pop("model_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
