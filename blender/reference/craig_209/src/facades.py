# 209 S. Craig St. (OSM way/173057616, cmu:false): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_209.blend \
#       --python blender/reference/craig_209/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_209_MASSING; no verify / save) and recolours the street cornice dark,
# 2. rebuilds every other child collection of CRAIG_209 (FACADE_W / E, ENTRY, ROOFS, TRIM_DETAIL, RAIL_DETAIL,
# SIGN_DETAIL), 3. box UVs, 4. stats, lidar check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, grid_frame, gbox,
# bar, tube, box_uvs) are craig_207/src/facades.py's, copied unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, pano KVnCdWYCXabL7d6R5pYEtA (from the far side of S. Craig, ~16 m out, opposite the 209/211
#     party line), headings 75 / 80 / 85, fov 60-90. Calibrated with a pitched-camera fit (eye 6.57, distance 16.2 m,
#     pitch 12) on craig_207's second-floor sill 10.90 / head 12.60, which then puts the cornice bottom at 13.28 (lidar
#     model 13.20) and the sidewalk at 5.88 (DEM 6.0). Horizontal scale ~73 px/m between the N party line (the joint of
#     the twin door surrounds, green 207 / grey 209) and the dark downspout on the S party line.
#     N to S at street level: 209's half of the twin portal (grey-painted stone pilasters, frieze with a small lamp,
#     cornice and a dark cap; a full-glass aluminium door with "209" in gold on the transom; a black mailbox on the
#     brick S of the S pilaster), up the shared stoop with the galvanised pipe rail (craig_207 models it); two tall single-pane windows in
#     grey aluminium frames with light grey stone sills and thin lintels; the second has a realtor's board inside
#     ("FOR SALE / Jean Ou / kw Steel City": the ground floor is vacant, Mark/Anthony Hair Salon has gone); a tall stone
#     water table with glass-block basement lights and a small vent; the dark downspout on the S party line. The arched
#     gangway S of the downspout belongs to 211 (its brick and dentil frieze, not 209's). Second floor: three 1-over-1
#     white replacement sashes, grey stone sills and lintels (heads level with 207's). Dark grey sheet-metal box cornice
#     (207's is cream) with end brackets; the slate mansard with the white gabled dormer (white 1-over-1); a white leader
#     pipe down the slate at the S end.
#   Rear (Zebina Way Nov 2020 pano O7RUa_1Z6vzTMUImc-D7-Q and Winthrop St Nov 2024 pano HqMB4e7bWasaoYUjQIHGXA): 209's
#     back is hidden behind the white block building on Zebina Way, fences and the big tree, so every rear opening here
#     is ASSUMED (brick, a back door and plain sashes).
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +5.07 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_209", "CRAIG_209"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
V_S, V_N = MS["V_S"], MS["V_N"]                      # 133.80 / 139.92
U_WALL, U_CORNICE = MS["U_WALL"], MS["U_CORNICE"]    # -265.98 / -266.32
Z_EAVE, Z_CORN_BOT = MS["Z_EAVE"], MS["Z_CORNICE_BOT"]   # 13.75 / 13.20
U_MANS_FOOT, U_MANS_TOP = MS["U_MANS_FOOT"], MS["U_MANS_TOP"]
U_MAIN_REAR = MS["U_MAIN_REAR"]
z_main, z_shed, z_ell2 = MS["z_main"], MS["z_shed"], MS["z_ell2"]
DV0, DV1 = MS["DORMER_V"]
DU0, DU1 = MS["DORMER_U"]
D_EAVE, D_RIDGE = MS["DORMER_EAVE"], MS["DORMER_RIDGE"]
U_SHED_REAR, V_ELL_N = MS["U_SHED_REAR"], MS["V_ELL_N"]       # -250.05 / 136.10
U_ELL_EAVE = MS["U_ELL_EAVE"]                                  # -247.90
LU0, LU1, LV0, LV1, LZ = MS["LOW"]                             # rear addition: -250.05 / -247.90 / 136.10 / 139.92 / 9.53
U_PAR0, V_PAR_STEP, Z_PAR = MS["U_PARAPET0"], MS["V_PARAPET_STEP"], MS["Z_PARAPET"]
CHIMNEYS, ROOF_BOXES = MS["CHIMNEYS"], MS["ROOF_BOXES"]
Z_ELL_EAVE = z_ell2(U_ELL_EAVE)                                # 13.44

OFF, GW = 0.12, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 6.68                       # landing / door sill (craig_207's shared stoop, top 6.68)
DOOR = (0.34, 1.34, FF, 9.05)   # door opening s0, s1, sill, head (s = 139.92 - v): head = craig_207's (review M2)
PIL = ((0.0, 0.34), (1.34, 1.70))   # grey portal pilasters
GWIN = ((2.45, 3.49), (4.48, 5.64))  # ground-floor windows (s0, s1)
GW_SILL, GW_HEAD = 7.54, 9.43
UPW = (10.90, 12.60)            # 2nd-floor sashes (sill, head): level with 207's
UPC = (1.20, 3.17, 5.17)        # their centres
WT = 6.73                       # stone water table top

BRICK, SLATE, MEMB, WHITE = "MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_TrimWhite"
GLASS, GREYAL, SILVER, DARK = "MAT_Glass", "MAT_MullionGrey", "MAT_MullionSilver", "MAT_TrimDark"
CONC, GBLOCK, STONE = "MAT_Concrete", "MAT_GlassBlock", "MAT_StoneGrey"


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


# ------------------------------------------------------------------ materials (shared names / values)
# ------------------------------------------------------------------ materials (shared names / values)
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


mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # shared glazing value (craig_207)
mat(GREYAL, (0.40, 0.41, 0.42), 0.4, 0.6)                 # shared: grey anodised door / shop-window frames
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: roof hatch lid, vent, AC unit
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # shared (= craig_207): dark cornice, downspout, mailbox
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # shared: stone sills, lintels, water table, copings
mat(GBLOCK, (0.50, 0.58, 0.60), 0.25)                     # shared: glass-block basement lights
mat(STONE, (0.24, 0.23, 0.215), 0.8)                      # grey-painted stone door surround (new)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, MEMB, WHITE))     # massing.py

# 209's street cornice is dark grey sheet metal (207's is cream): recolour the massing cornice and the ledge face on
# top of the wall behind it (M_Main slot 3, used only by that face). The massing stays the shadow / collider source.
_cor = bpy.data.objects["M_Cornice"].data
_cor.materials[0] = bpy.data.materials[DARK]
_mm = bpy.data.objects["M_Main"].data
assert _mm.materials[3].name == WHITE
_mm.materials[3] = bpy.data.materials[DARK]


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

    def frustum(s, sc, wc, z_top, z_bot, r_top, r_bot, m):
        """4-sided lamp shade around (sc, wc): small square r_top at z_top, wide square r_bot at z_bot, closed"""
        T = [(sc - r_top, wc - r_top), (sc + r_top, wc - r_top), (sc + r_top, wc + r_top), (sc - r_top, wc + r_top)]
        B = [(sc - r_bot, wc - r_bot), (sc + r_bot, wc - r_bot), (sc + r_bot, wc + r_bot), (sc - r_bot, wc + r_bot)]
        for k in range(4):
            j = (k + 1) % 4
            mx, mw = (B[k][0] + B[j][0]) / 2 - sc, (B[k][1] + B[j][1]) / 2 - wc
            s.face([(*B[k], z_bot), (*B[j], z_bot), (*T[j], z_top), (*T[k], z_top)], (mx, mw, 0.3), m)
        s.face([(*p, z_top) for p in T], (0, 0, 1), m)
        s.face([(*p, z_bot) for p in B], (0, 0, -1), m)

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

    def __init__(s, name, a, b):
        s.name = name
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def uv(s, sc, w=0.0):
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def ground(s, sc, w=0.8):
        return gz(*s.uv(sc, w))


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


def sign(wall, name, text, s0, s1, w0, w1, z0, z1, m):
    """flat SIGN_<n> panel on a wall (front, top, bottom and ends; no back face): the runtime draws `text` on it"""
    sg = MB()
    sg.box(s0, s1, w0, w1, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = wall.M
    ob["text"] = text
    ob["cm_collide"] = 0
    return ob


def frame_ring(db, s0, s1, z0, z1, w0, w1, bw, m):
    """a flat picture-frame border bw wide around the rectangle s0..s1 x z0..z1 (front + edges)"""
    db.box(s0 - bw, s1 + bw, w0, w1, z1, z1 + bw, m, "FTDLR")
    db.box(s0 - bw, s1 + bw, w0, w1, z0 - bw, z0, m, "FTDLR")
    db.box(s0 - bw, s0, w0, w1, z0, z1, m, "FLR")
    db.box(s1, s1 + bw, w0, w1, z0, z1, m, "FLR")


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=OFF, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, stepped[, w_in[, reveal material[, capped]]]]) cut out and revealed back to
    the hole's w_in (default w_in). A stepped hole (a door, or a window whose stone sill covers the bottom reveal) gets
    no bottom reveal; a capped hole (a lintel / architrave covers the head) gets no top reveal, so no reveal face is
    coplanar with a sill top or a lintel underside (review M1, z-fighting). Holes outside z0..top are ignored."""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        stepped = len(h) > 4 and bool(h[4])
        hw = h[5] if len(h) > 5 and h[5] is not None else w_in
        hm = h[6] if len(h) > 6 and h[6] is not None else m
        capped = len(h) > 7 and bool(h[7])
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or stepped, zb > ztop + 1e-6 or capped], hw, hm))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4:
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip, hw, hm) in H:
        if not clip[0]:
            mb.rect_s(a, hw, w_out, za, zb, 1, hm)
        if not clip[1]:
            mb.rect_s(b, hw, w_out, za, zb, -1, hm)
        if not clip[2]:
            mb.rect_z(a, b, hw, w_out, za, 1, hm)
        if not clip[3]:
            mb.rect_z(a, b, hw, w_out, zb, -1, hm)


# ------------------------------------------------------------------ openings
def grid_frame(W, a, b, za, zh, cols, rows, m, fw=0.06, d0=GW, d=0.06, row_z=None, mw=None):
    """window frame on the glass plane: outer frame fw wide, cols-1 mullions (mw wide), rows-1 transoms (or row_z)"""
    d1 = d0 + d
    mw = fw if mw is None else mw
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.db.box(x - mw / 2, x + mw / 2, d0, d1, za + fw, zh - fw, m, "FLR")
    zs = row_z if row_z is not None else [za + (zh - za) * k / rows for k in range(1, rows)]
    for z in zs:
        W.db.box(a + fw, b - fw, d0, d1 - 0.005, z - fw / 2, z + fw / 2, m, "FTD")



def sash11(W, sc, width, za, zh):
    """white 1-over-1 replacement sash in a punched opening, grey stone sill and lintel (head-on)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, True, None, None, True))     # sill / lintel cover the bottom / top reveals
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, 1, 1, WHITE, fw=0.07, d=0.05, row_z=[(za + zh) / 2])   # frame + meeting rail
    W.mb.box(a - 0.07, b + 0.07, GW, OFF + 0.06, za - 0.10, za, CONC, "FTDLR")         # stone sill
    W.mb.box(a - 0.08, b + 0.08, 0.0, OFF + 0.03, zh, zh + 0.20, CONC, "FTDLR")        # stone lintel


# ================================================================== STREET (W) face, S. Craig St
def facade_w():
    w = Wall("W_Street", (U_WALL, V_N), (U_WALL, V_S))       # s = V_N - v, outward -u (S. Craig St)
    L = w.L                                                   # 6.12
    # ---- 209's half of the twin portal (207's half, painted green, is craig_207's): grey-painted stone pilasters,
    # architrave, frieze with a small lamp, cornice and a dark cap; a full-glass grey aluminium door with a transom
    d0, d1, dz0, dz1 = DOOR
    w.holes.append((d0, d1, dz0, dz1, True, GW, STONE, True))     # the architrave covers the head reveal
    w.mb.rect_w(d0, d1, dz0, dz1, GW, 1, GLASS)
    dt = 8.78                                                 # transom bar
    for x0, x1, z0, z1 in ((d0, d0 + 0.09, dz0, dz1), (d1 - 0.09, d1, dz0, dz1), (d0, d1, dz0, dz0 + 0.20),
                           (d0, d1, dt - 0.04, dt + 0.05), (d0, d1, dz1 - 0.05, dz1)):
        w.db.box(x0, x1, GW, GW + 0.06, z0, z1, GREYAL, "FTDLR")
    w.db.box(d0 + 0.13, d0 + 0.16, GW + 0.06, GW + 0.10, dz0 + 0.90, dz0 + 1.30, SILVER, "FTDLR")   # pull handle
    for k, (p0, p1) in enumerate(PIL):                       # pilasters: shaft, base, console capital
        sides = "FTR" if k == 0 else "FTLR"                  # the N one abuts 207's green pilaster at v 139.92
        w.mb.box(p0, p1, 0.0, OFF + 0.10, dz0, dz1, STONE, sides)
        w.mb.box(p0, p1 + (0.02 if k else 0.0), 0.0, OFF + 0.13, dz0, dz0 + 0.26, STONE, sides)
        w.mb.box(p0, p1 + (0.02 if k else 0.0), 0.0, OFF + 0.14, dz1 - 0.22, dz1, STONE, "FTD" + sides[1:])
    e1 = PIL[1][1] + 0.04
    # entablature at craig_207's heights (review M2: the two halves are level in the pano)
    w.mb.box(0.0, e1, 0.0, OFF + 0.13, dz1, 9.18, STONE, "FTDLR")                 # architrave
    w.mb.box(0.0, e1, 0.0, OFF + 0.11, 9.18, 9.52, STONE, "FDLR")                 # frieze
    w.mb.box(0.0, e1 + 0.06, 0.0, OFF + 0.26, 9.52, 9.68, STONE, "FTDLR")         # cornice
    aw0, az0, az1, lip = OFF + 0.30, 9.68, 9.98, 0.06                            # dark cap sloping back to the wall
    w.mb.face([(0.0, aw0, az0), (e1 + 0.06, aw0, az0), (e1 + 0.06, 0.0, az1), (0.0, 0.0, az1)], (0, 1, 1.4), DARK)
    w.mb.face([(0.0, aw0, az0 - lip), (e1 + 0.06, aw0, az0 - lip), (e1 + 0.06, aw0, az0), (0.0, aw0, az0)],
              (0, 1, 0), DARK)
    for sx, sg in ((0.0, -1), (e1 + 0.06, 1)):
        w.mb.face([(sx, 0.0, az0 - lip), (sx, aw0, az0 - lip), (sx, aw0, az0), (sx, 0.0, az1)], (sg, 0, 0), DARK)
    # small lamp in the frieze, threshold, black mailbox on the brick S of the pilaster, small white wall fixture
    w.db.box(0.78, 0.90, OFF + 0.11, OFF + 0.14, 9.21, 9.37, SILVER, "FTDLR")
    w.db.frustum(0.84, OFF + 0.21, 9.26, 9.12, 0.03, 0.07, SILVER)
    w.db.box(0.83, 0.85, OFF + 0.14, OFF + 0.21, 9.25, 9.27, SILVER, "FTDLR")
    w.mb.box(d0 - 0.04, d1 + 0.04, 0.0, OFF + 0.03, FF - 0.06, FF + 0.02, CONC, "FTLR")
    w.db.box(1.78, 2.00, OFF, OFF + 0.09, 7.95, 8.25, DARK, "FTDLR")             # mailbox (review L4)
    w.db.box(2.26, 2.36, OFF, OFF + 0.08, 9.28, 9.42, WHITE, "FTDLR")            # white wall fixture (review L4)
    # SIGN_2: "209" in gold on the transom glass
    sign(w, "SIGN_2", "209", d0 + 0.18, d1 - 0.18, GW + 0.004, GW + 0.010, dt + 0.07, dz1 - 0.07, GLASS)
    # ---- two tall shop windows: one fixed pane each in grey aluminium; the S one has a rail where the board ends
    for k, (a, b) in enumerate(GWIN):
        w.holes.append((a, b, GW_SILL, GW_HEAD, True, None, None, True))   # sill / lintel cover the reveals
        w.mb.rect_w(a, b, GW_SILL, GW_HEAD, GW, 1, GLASS)
        grid_frame(w, a, b, GW_SILL, GW_HEAD, 1, 1, GREYAL, fw=0.06, d=0.05, row_z=[8.16] if k else [])
        w.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, GW_SILL - 0.11, GW_SILL, CONC, "FTDLR")
        w.mb.box(a - 0.06, b + 0.06, 0.0, OFF + 0.02, GW_HEAD, GW_HEAD + 0.10, CONC, "FTDLR")
    # SIGN_1: the realtor's board standing inside the S window, against the glass (Sep 2026)
    a, b = GWIN[1]
    sign(w, "SIGN_1", "FOR SALE\n^Jean Ou\n^^kw Steel City", a + 0.08, b - 0.08, GW + 0.004, GW + 0.012, 8.22, 9.33,
         WHITE)
    # ---- second floor: three white 1-over-1 sashes
    for sc in UPC:
        sash11(w, sc, 1.02, *UPW)
    # ---- brick skin above the water table, S return (211's face is behind it)
    skin(w, 0.0, L, WT, Z_CORN_BOT, BRICK)
    w.mb.rect_s(L, 0.0, OFF, WT, Z_CORN_BOT, 1, BRICK)
    # ---- tall stone water table with two glass-block basement lights and a small vent, cut at the door
    gb = []
    for (a, b) in ((2.55, 3.39), (4.62, 5.50)):
        g0 = max(w.ground(a), w.ground(b)) + 0.03
        gb.append((a, b, g0, 6.50))
        w.mb.rect_w(a, b, g0, 6.50, OFF - 0.04, 1, GBLOCK)
        for k in range(1, int((b - a) / 0.19)):                           # block joints
            x = a + k * (b - a) / int((b - a) / 0.19)
            w.db.box(x - 0.008, x + 0.008, OFF - 0.04, OFF - 0.03, g0, 6.50, CONC, "FLR")
        z = g0 + 0.19
        while z < 6.48:
            w.db.box(a, b, OFF - 0.04, OFF - 0.03, z - 0.008, z + 0.008, CONC, "FTD")
            z += 0.19
    w.db.box(4.80, 5.10, OFF - 0.03, OFF - 0.005, gb[1][2], gb[1][2] + 0.16, GREYAL, "FTDLR")   # vent grille
    for sa, sb in ((0.0, d0), (d1, L)):
        skin(w, sa, sb, Z_BASE, WT, CONC, w_out=OFF + 0.03, w_in=OFF - 0.04, holes=gb)
        w.mb.rect_z(sa, sb, 0.0, OFF + 0.03, WT, 1, CONC)
    w.mb.rect_s(d0, OFF, OFF + 0.03, FF, WT, 1, CONC)     # only the part proud of the skin: the stone jamb reveal
    w.mb.rect_s(d1, OFF, OFF + 0.03, FF, WT, -1, CONC)    # covers GW..OFF (no stone / concrete z-fight)
    w.mb.rect_s(L, 0.0, OFF + 0.03, Z_BASE, WT, 1, CONC)
    # ---- dark sheet-metal cornice: end brackets and a bed moulding under the massing box cornice
    for b0, b1 in ((0.0, 0.22), (L - 0.22, L)):
        w.mb.box(b0, b1, OFF, U_WALL - U_CORNICE - 0.04, 12.88, Z_CORN_BOT, DARK, "FDLR")
    w.mb.box(0.22, L - 0.22, OFF, OFF + 0.08, 13.08, Z_CORN_BOT, DARK, "FDLR")
    # ---- dark downspout on the S party line, from the cornice gutter to the sidewalk
    gs = w.ground(6.0)
    w.db.box(5.95, 6.06, OFF + 0.02, OFF + 0.12, gs + 0.05, Z_CORN_BOT, DARK, "FLR")
    w.db.box(5.95, 6.06, OFF + 0.02, OFF + 0.30, gs - 0.02, gs + 0.08, DARK, "FTLR")
    emit(w, "W")
    return w


# ================================================================== DORMER face (in the mansard)
def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def facade_dormer():
    wo = 0.04
    w = Wall("W_Dormer", (DU0, DV1), (DU0, DV0))             # s = DV1 - v, outward -u
    L = w.L                                                   # 1.20
    pa, pr, pb = (0.0, D_EAVE), (L / 2, D_RIDGE), (L, D_EAVE)

    def roof(s):
        return lerp(pa, pr, s) if s <= L / 2 else lerp(pr, pb, s)

    a, b, za, zh = 0.22, L - 0.22, 14.02, 15.12               # one white 1-over-1 sash in white casing
    w.holes.append((a, b, za, zh, False, 0.01, WHITE))
    w.mb.rect_w(a, b, za, zh, 0.01, 1, GLASS)
    grid_frame(w, a, b, za, zh, 1, 2, WHITE, fw=0.06, d0=0.01, d=0.04)
    w.db.box(a - 0.08, a, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(b, b + 0.08, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(a - 0.08, b + 0.08, wo, wo + 0.03, zh, zh + 0.09, WHITE, "FTDLR")
    w.db.box(a - 0.07, b + 0.07, 0.01, wo + 0.06, za - 0.06, za, WHITE, "FTDLR")
    skin(w, 0.0, L, Z_EAVE + 0.10, lambda s: roof(s) - 0.12, WHITE, breaks=[L / 2], w_out=wo, w_in=0.01)
    for (s0, z0), (s1, z1) in ((pa, pr), (pr, pb)):           # rake boards under the slate
        w.db.face([(s0, wo + 0.02, z0 - 0.14), (s1, wo + 0.02, z1 - 0.14), (s1, wo + 0.02, z1), (s0, wo + 0.02, z0)],
                  (0, 1, 0), WHITE)
    emit(w, "W")


# ================================================================== REAR (E): S ell end wall + one-storey addition
# Not seen in any imagery (hidden from Zebina Way and Winthrop St): brick as in the massing, openings ASSUMED.
def sash_plain(W, a, b, za, zh):
    W.holes.append((a, b, za, zh, True, None, None, True))     # sill / lintel cover the bottom / top reveals
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, 1, 2, WHITE, fw=0.06, d=0.05)
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, za - 0.08, za, CONC, "FTDLR")
    W.mb.box(a - 0.08, b + 0.08, 0.0, OFF + 0.02, zh, zh + 0.18, CONC, "FTDLR")


def facade_rear():
    w = Wall("E_Rear", (U_ELL_EAVE, V_S), (U_ELL_EAVE, V_N))   # s = v - V_S, outward +u (the yard / Zebina Way)
    L = w.L
    se = V_ELL_N - V_S                                          # 2.30: ell end wall S of it, addition N of it
    sash_plain(w, 0.70, 1.60, 7.10, 8.65)                      # ell, ground floor (ASSUMED)
    sash_plain(w, 0.70, 1.60, 10.45, 12.05)                    # ell, second floor (ASSUMED)
    # back door into the addition (ASSUMED), on a concrete step
    sd0, sd1 = 2.85, 3.80
    gd = w.ground((sd0 + sd1) / 2, 0.6)
    ds, dh = gd + 0.17, gd + 0.17 + 2.08
    w.holes.append((sd0, sd1, ds, dh, True, 0.008, WHITE))
    w.mb.rect_w(sd0 + 0.06, sd1 - 0.06, ds, dh - 0.06, 0.008, 1, WHITE)
    w.db.box(sd0 + 0.24, sd1 - 0.24, 0.008, 0.023, ds + 1.25, dh - 0.25, GLASS, "FTDLR")
    w.db.box(sd0 + 0.14, sd0 + 0.18, 0.008, 0.06, ds + 0.95, ds + 1.05, SILVER, "FTDLR")
    for x0, x1 in ((sd0 - 0.08, sd0), (sd1, sd1 + 0.08)):
        w.db.box(x0, x1, OFF, OFF + 0.025, ds, dh + 0.08, WHITE, "FTLR")
    w.db.box(sd0 - 0.08, sd1 + 0.08, OFF, OFF + 0.025, dh, dh + 0.08, WHITE, "FTDLR")
    w.mb.box(sd0 - 0.12, sd1 + 0.12, 0.0, OFF + 0.40, gd - 0.15, ds - 0.005, CONC, "FTLR")
    sash_plain(w, 4.55, 5.45, 7.25, 8.70)                      # addition window (ASSUMED)
    skin(w, 0.0, se, Z_BASE, Z_ELL_EAVE, BRICK)
    skin(w, se, L, Z_BASE, LZ, BRICK)
    w.mb.rect_s(0.0, 0.0, OFF, Z_BASE, Z_ELL_EAVE, -1, BRICK)
    w.mb.rect_s(se, 0.0, OFF, LZ, Z_ELL_EAVE, 1, BRICK)        # ell N corner above the addition roof
    w.mb.rect_s(L, 0.0, OFF, Z_BASE, LZ, 1, BRICK)
    w.mb.box(0.0, se, 0.0, OFF + 0.16, Z_ELL_EAVE - 0.20, Z_ELL_EAVE + 0.02, WHITE, "FTDLR")   # eave fascia / gutter
    w.mb.box(se, L, -0.02, OFF + 0.03, LZ, LZ + 0.06, CONC, "FTLR")                          # addition coping
    emit(w, "E")


def facade_shed_e():
    """shed block's rear wall above the addition roof, up to the parapet (flat 15.92 N of v 138.0)"""
    w = Wall("E_Shed", (U_SHED_REAR, V_ELL_N), (U_SHED_REAR, V_N))   # s = v - V_ELL_N, outward +u
    L = w.L
    sp = V_PAR_STEP - V_ELL_N
    sash_plain(w, 2.15, 2.85, 10.95, 12.35)                    # small rear window (ASSUMED)
    skin(w, 0.0, sp, LZ, lambda s: z_shed(V_ELL_N + s, U_SHED_REAR) + 0.2, BRICK)
    skin(w, sp, L, LZ, Z_PAR, BRICK)
    w.mb.rect_s(sp, 0.0, OFF, z_shed(V_PAR_STEP, U_SHED_REAR) + 0.2, Z_PAR, -1, BRICK)
    emit(w, "E")


facade_w()
facade_dormer()
facade_rear()
facade_shed_e()


# ================================================================== world-space builders (grid G)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def NRM(d):
    return tuple(W3(d) - W3((0, 0, 0)))


def fxyz(mb, P, N, m):
    mb.face_xyz([W3(p) for p in P], NRM(N), m)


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


def gprism(mb, top_pts, t, a0, a1, axis, m_top, m_bot, m_cap0, m_cap1):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1. Top faces m_top, underside m_bot, end caps m_cap0 (at a0) / m_cap1 (at a1)."""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    up = lambda s0, z0, s1, z1: (-(z1 - z0), s1 - s0)
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = up(s0, z0, s1, z1)
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m_top)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m_bot)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m_bot)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m_cap0)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m_cap1)


def bar(mb, p0, p1, r, m, caps=True):
    """square bar of half-width r between two grid points (u, v, z): four long faces (+ end caps)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    if caps:
        fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
        fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


def tube(mb, p0, p1, r, m, n=8, r1=None):
    """n-sided tube (or cone, radius r -> r1) between grid points p0, p1 (u, v, z), with end caps"""
    a, b = Vector(p0), Vector(p1)
    r1 = r if r1 is None else r1
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized()
    e2 = d.cross(e1).normalized()
    U = [(e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    A, B = [c * r for c in U], [c * r1 for c in U]
    for k in range(n):
        j = (k + 1) % n
        fxyz(mb, [tuple(a + A[k]), tuple(b + B[k]), tuple(b + B[j]), tuple(a + A[j])], tuple(U[k] + U[j]), m)
    if r1 > 1e-4:
        fxyz(mb, [tuple(b + c) for c in B], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in A], tuple(-d), m)



ent, rf, rd = MB(), MB(), MB()          # entry, roofs (collide), roof detail (no collide)

# ================================================================== ENTRY
# craig_207 models the shared stoop, 209's half included (landing top 6.68 to v 138.80, treads 6.50 / 6.32 down to the
# S, pipe rail): it is NOT rebuilt here. The door measured in Street View runs to s 1.34 (v 138.58), 0.22 m past the end
# of 207's landing, so a stone threshold block (top 6.68, 0.40 m out from the brick) carries the landing under the S
# jamb; it sits on 207's first tread, one 0.18 riser.
TB = (V_N - 1.42, V_N - 1.12)            # v 138.50 .. 138.80
gbox(ent, U_WALL - OFF - 0.40, U_WALL, TB[0], TB[1], 6.30, FF, CONC, "SNEWT")
print("THRESHOLD BLOCK v", TB, "u", round(U_WALL - OFF - 0.40, 2), "top", FF)

# ================================================================== MANSARD: white leader pipe down the slate (S end)
SLOPE = (z_main(U_MANS_TOP) - Z_EAVE) / (U_MANS_TOP - U_MANS_FOOT)
SL = math.atan(SLOPE)
NU, NZ = -math.sin(SL), math.cos(SL)


def on_mans(z, v, d):
    return (U_MANS_FOOT + (z - Z_EAVE) / SLOPE + NU * d, v, z + NZ * d)


vp = V_N - 5.88
tube(rd, on_mans(z_main(U_MANS_TOP) - 0.05, vp, 0.05), on_mans(Z_EAVE + 0.05, vp, 0.05), 0.035, WHITE, n=6)
print("MANSARD slope", round(SLOPE, 3), "deg", round(math.degrees(SL), 1))

# ================================================================== ROOFS: chimney caps, copings, hatch lid, vents, AC
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:             # stone caps on the 209 halves (the S face is 211's)
    gbox(rf, cu0 - 0.05, cu1 + 0.05, cv0, cv1 + 0.05, cz - 0.06, cz + 0.02, CONC, "NEWTD")
# rear parapet copings: sloped S of v 138.0, flat N of it
pa0, pa1 = U_PAR0 - 0.03, U_SHED_REAR + OFF + 0.03
gprism(rf, [(V_ELL_N, z_shed(V_ELL_N, U_SHED_REAR) + 0.25), (V_PAR_STEP, z_shed(V_PAR_STEP, U_SHED_REAR) + 0.25)],
       0.07, pa0, pa1, "u", CONC, CONC, CONC, CONC)
gbox(rf, pa0, pa1, V_PAR_STEP, V_N, Z_PAR, Z_PAR + 0.05, CONC, "SEWT")
# roof hatch: galvanised lid on the lidar curb (16.48)
_, hu0, hu1, hv0, hv1, hz = ROOF_BOXES[1]
gbox(rf, hu0 - 0.02, hu1 + 0.02, hv0 - 0.02, hv1 + 0.02, hz, hz + 0.04, SILVER, "SNEWT")
# the raised ridge strip reads as a skylight in the Google 3D oblique (review L2): aluminium curb + glass top on it
_, su0, su1, sv0, sv1, sz = ROOF_BOXES[0]
for a0, a1, b0, b1 in ((su0, su1, sv0, sv0 + 0.06), (su0, su1, sv1 - 0.06, sv1),
                       (su0, su0 + 0.06, sv0 + 0.06, sv1 - 0.06), (su1 - 0.06, su1, sv0 + 0.06, sv1 - 0.06)):
    gbox(rd, a0, a1, b0, b1, sz, sz + 0.08, SILVER, "SNEWT")
gbox(rd, su0 + 0.06, su1 - 0.06, sv0 + 0.06, sv1 - 0.06, sz, sz + 0.06, GLASS, "T")
# small vent stack on the main roof (lidar 16.6 at u -262.05, v 137.6-138.0)
tube(rd, (-262.05, 137.80, z_main(-262.05) - 0.05), (-262.05, 137.80, 16.48), 0.07, SILVER, n=8)
tube(rd, (-262.05, 137.80, 16.48), (-262.05, 137.80, 16.60), 0.13, SILVER, n=8, r1=0.03)
# the 0.42 m bump on the shed roof (lidar 15.40-15.44 at u -254.6, v 138.3): a metal hatch / vent hood
gbox(rf, -254.90, -254.30, 138.05, 138.65, z_shed(138.05, -254.6) - 0.15, 15.42, SILVER, "SNEWT")
# AC unit on the rear addition roof (lidar 10.2-10.3 at u -249.5..-249.0, v 137.0..137.5)
gbox(rf, -249.55, -248.95, 136.95, 137.55, LZ, 10.22, SILVER, "SNEWT")
gbox(rd, -249.50, -249.00, 137.00, 137.50, 10.22, 10.24, DARK, "SNEWT")

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
