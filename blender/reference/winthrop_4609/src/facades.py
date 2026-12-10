# 4609 Winthrop St. (CMU, map code GL; OSM way/44156183): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_4609.blend \
#       --python blender/reference/winthrop_4609/src/facades.py
# 1. re-execs massing.py (rebuilds WINTHROP_4609_MASSING incl. the entrance-recess notch; no verify / save);
# 2. rebuilds every other child collection of WINTHROP_4609 (FACADE_S / E / N / W, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every wall gets a skin proud of its massing face (OFF for masonry, BAND for the metal panel band, which overhangs
# the painted brick by 8 cm as in Street View) with openings recessed back to the massing face, so the massing stays
# the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   - Street View Nov 2024, Winthrop St, pano 40.44588,-79.94831 (G -229.0, 117.0): heading 355 head-on of the
#     front, heading 20 fov 20 (the wall sign). Camera fitted to the SE corner, the coping (10.5) and the sidewalk
#     (4.0): pinhole, vertical fov 90, pitch 8; every front position below is back-projected onto v 121.60.
#   - Street View Nov 2024, pano 40.44587,-79.94844 (G -240.4, 116.2), headings 20 / 40: the west half of the front.
#   - Street View Nov 2024 at the Winthrop / Zebina corner (G -218.5, 117.1), heading 330: the Zebina (E) face.
#   - Street View Nov 2020 in Zebina Way (G -219.5, 129), heading 250: E face glass block, window + louvre close up.
#   - Street View Nov 2020 at the N end of Zebina Way (G -222, 139), headings 215 / 175: the annex N face, the
#     glass-block vestibule and the north block's E face (painted concrete block, big window, glazed door, door).
#   - W and N faces: no street-level imagery (alley / private lot); Google 3D obliques only (massing NOTES).
# Frames: G = building grid (massing.py): u east along Winthrop St, v north, TH 4.96 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "winthrop_4609", "WINTHROP_4609"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, roof_n = MS["G"], MS["roof_n"]
WW, WS, WE_S, WE_N, WN, STEP = MS["WW"], MS["WS"], MS["WE_S"], MS["WE_N"], MS["WN"], MS["STEP"]
ROOF_S, A, AL, REC = MS["ROOF_S"], MS["ANNEX"], MS["ANNEX_LOW"], MS["REC"]
Z_BASE = MS["z_ground"]
annex_roof = MS["annex_roof"]
DZ, NX, NY, X0, Y0, C = MS["DZ"], MS["NX"], MS["NY"], MS["X0"], MS["Y0"], MS["C"]


def dem(u, v):
    """DEM ground (Z) under grid point (u, v), bilinear"""
    x, y = G(u, v)
    fx, fy = (x - X0) / C, (y - Y0) / C
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    z = lambda a, b: DZ[min(max(b, 0), NY - 1) * NX + min(max(a, 0), NX - 1)]
    return (z(i, j) * (1 - tx) * (1 - ty) + z(i + 1, j) * tx * (1 - ty) + z(i, j + 1) * (1 - tx) * ty +
            z(i + 1, j + 1) * tx * ty)


OFF, BAND, GW = 0.10, 0.18, 0.02      # masonry skin / metal band skin / glass plane (w, m outward of the massing wall)
Z_SOF = REC["soffit"]                # 7.28: underside of the metal panel band (Street View: 7.28 head-on)
Z_BTOP = 10.42                       # band panels' top; the light metal coping runs 10.42..10.55 (= south roof deck)
Z_NTOP = 11.05                       # north block walls' top; coping 11.05..11.15 (north roof deck 11.15..11.26)
BAND_ROWS = (7.64, 8.26, 9.03, 9.80)  # horizontal panel joints (front head-on: 7.64 / 8.26 / 9.04 / 9.82)

BR, AP, RM, MD, MG = "MAT_PaintedMasonry", "MAT_AluminiumPanel", "MAT_RoofMembraneDark", "MAT_MetalPanelDark", \
    "MAT_MetalGrey"
ST, WM, CO = "MAT_StuccoWhite", "MAT_WhiteMetal", "MAT_Concrete"
GLASS, GLL = "MAT_Glass", "MAT_GlassLight"
SGD, SGR = "MAT_SignDark", "MAT_SignRed"

top = bpy.data.collections[TOP]

# ------------------------------------------------------------------ clean the previous facade pass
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


mat(ST, (0.80, 0.79, 0.75), 0.9)                       # shared (INI): white stucco entrance pier and recess walls
mat(WM, (0.85, 0.85, 0.83), 0.5, 0.3)                  # shared: white aluminium window frames, round columns
mat(CO, (0.62, 0.61, 0.58), 0.9)                       # shared: entrance landing, window-sill ledge
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)  # shared: dark window glass
mat(GLL, (0.62, 0.70, 0.70), 0.15, 0.1, cull=False)    # shared (FMS): glass block; window lights with pale blinds
mat(SGD, (0.25, 0.26, 0.27), 0.5)                      # shared: dark grey CMU address sign / plaque
mat(SGR, (0.72, 0.07, 0.12), 0.5)                      # shared: the red CMU tab on the wall sign
for n in (BR, AP, RM, MD, MG):
    assert n in bpy.data.materials, n                  # from massing.py
# review 5: the Roman brick reads warm cream / buff in Street View 2024, the stucco pier a cooler, brighter white
mat(BR, (0.84, 0.80, 0.70), 0.85)
# review 2: the annex reads light-to-mid grey in both Nov 2020 Zebina Way panos: its massing walls (slot 0 = sides)
#   take MAT_MetalGrey; the vestibule (M_Annex_LowNW) keeps the dark panel
for o in MS["coll"].objects:
    if o.name.startswith("M_Annex_") and o.name != "M_Annex_LowNW":
        o.data.materials[0] = bpy.data.materials[MG]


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

    def s_u(s, u):
        """s of grid u on an E-W wall"""
        return abs(u - s.a[0])

    def s_v(s, v):
        """s of grid v on a N-S wall"""
        return abs(v - s.a[1])


def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1 (default 0..L), z0..z1, cut by W.holes (a, b, za, zt, nobot);
    reveals run back to the massing face (w 0)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4] or h[2] < z0 + 1e-3))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, m)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, m)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, m)


def hole(W, a, b, za, zt, nobot=False):
    W.holes.append((a, b, za, zt, nobot))


def frame(W, a, b, za, zt, fw=0.05, d=0.05, w=GW, bars_z=(), bars_s=(), m=WM, mb=None):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    mb = mb or W.db
    W.box(mb, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(mb, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(mb, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(mb, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(mb, a + fw, b - fw, w, w + d * 0.8, z - 0.025, z + 0.025, m, "FTD")
    for x in bars_s:
        W.box(mb, x - 0.025, x + 0.025, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def window(W, a, b, za, zt, rows=(), cols=(), light_from=None, mb=None):
    """window a..b, za..zt: hole, glass at GW (lights above light_from read pale: blinds), white frame"""
    mb = mb or W.mb
    hole(W, a, b, za, zt)
    if light_from is None:
        W.rect_w(mb, a, b, za, zt, GW, GLASS)
    else:
        W.rect_w(mb, a, b, za, light_from, GW, GLASS)
        W.rect_w(mb, a, b, light_from, zt, GW, GLL)
    frame(W, a, b, za, zt, bars_z=rows, bars_s=cols)


def glass_block(W, a, b, za, zt, unit=0.20, w=GW):
    """glass-block panel: pale block face, white mortar grid (detail)"""
    hole(W, a, b, za, zt)
    W.rect_w(W.mb, a, b, za, zt, w, GLL)
    nx, nz = max(int(round((b - a) / unit)), 1), max(int(round((zt - za) / unit)), 1)
    for k in range(1, nx):
        x = a + (b - a) * k / nx
        W.box(W.db, x - 0.012, x + 0.012, w, w + 0.012, za, zt, WM, "F")
    for k in range(1, nz):
        z = za + (zt - za) * k / nz
        W.box(W.db, a, b, w, w + 0.012, z - 0.012, z + 0.012, WM, "F")
    W.box(W.db, a, b, w, w + 0.03, za, za + 0.04, WM, "FT")


def door(W, a, b, za, zt, m=MG, w=0.03, glazed=False, bars_z=(), bars_s=()):
    hole(W, a, b, za, zt, nobot=True)
    if glazed:
        W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
        frame(W, a, b, za, zt, fw=0.06, bars_z=bars_z, bars_s=bars_s, m=m)
    else:
        W.rect_w(W.mb, a, b, za, zt, w, m)
        W.box(W.db, b - 0.16, b - 0.10, w, w + 0.05, za + 0.95, za + 1.10, WM, "FTDLR")   # handle


def band_joints(W, s0, s1, z0, z1, cols, rows=BAND_ROWS, w=BAND, m=MG):
    """proud joint strips on the metal panel band (5 mm proud, 2.5 cm wide), broken at the band's holes"""
    def free(a, b, za, zb):
        for h in W.holes:
            if h[0] - 0.12 < b and h[1] + 0.12 > a and h[2] < zb and h[3] > za:
                return False
        return True
    for x in cols:
        if s0 + 0.05 < x < s1 - 0.05:
            zs = [z0] + [z for z in rows if z0 < z < z1] + [z1]
            for za, zb in zip(zs, zs[1:]):
                if free(x - 0.0125, x + 0.0125, za, zb):
                    W.box(W.db, x - 0.0125, x + 0.0125, w, w + 0.005, za, zb, m, "FLR")
    xs = sorted([s0] + [x for x in cols if s0 < x < s1] + [s1])
    for z in rows:
        if z0 < z < z1:
            for xa, xb in zip(xs, xs[1:]):
                if free(xa, xb, z - 0.0125, z + 0.0125):
                    W.box(W.db, xa, xb, w, w + 0.005, z - 0.0125, z + 0.0125, m, "FTD")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


SIGNS = []


def sign(W, a, b, z0, z1, text, m=SGD, w0=OFF, d=0.02):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, f"SIGN_{len(SIGNS) + 1}", "SIGN_DETAIL", collide=False)
    ob["text"] = text
    SIGNS.append((ob.name, text))
    return ob


def octo(W, mb, sc, wc, r, z0, z1, m):
    """vertical octagonal column at (s, w)"""
    pts = [(sc + r * math.cos(math.pi * (k + 0.5) / 4), wc + r * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
    for k in range(8):
        (s0, w0), (s1, w1) = pts[k], pts[(k + 1) % 8]
        W.quad(mb, [(s0, w0, z0), (s1, w1, z0), (s1, w1, z1), (s0, w0, z1)],
               ((s0 + s1) / 2 - sc, (w0 + w1) / 2 - wc, 0), m)
    W.quad(mb, [(p[0], p[1], z1) for p in pts], (0, 0, 1), m)


# ================================================================== SOUTH: Winthrop St front (v 121.60)
# s = u - WW (outward south). Head-on pano positions (u), +-0.3 m; the west half from the second pano.
S = Wall("S", (WW, WS), (WE_S, WS), "S")
su = S.s_u
L_S = S.L
# --- ground storey: painted Roman brick, three window groups (u -239.60..-232.85) with white round columns between
#   them, the "4609" plaque on the pier E of the windows, the entrance recess (massing notch u -231.55..-227.87), the
#   smooth white stucco pier with the CMU wall sign (u -227.87..-225.53), painted brick to the SE corner.
Z_GS, Z_GH = 5.25, 6.50                     # ground window glass sill / head (both panos: 5.25-5.30 / 6.46-6.55)
GROUPS = [(-239.60, -237.20), (-236.45, -235.55), (-235.00, -232.85)]
for u0, u1 in GROUPS:
    a, b = su(u0), su(u1)
    rows = [5.67, 6.08] if u1 - u0 > 1.5 else [5.88]
    window(S, a, b, Z_GS, Z_GH, rows=rows, light_from=rows[0] + 0.03)
# white pier faces between the groups and the round columns in front of them (pano 2: two columns, then one)
for u0, u1 in ((-237.20, -236.45), (-235.55, -235.00)):
    S.box(S.db, su(u0), su(u1), OFF, OFF + 0.02, Z_GS, Z_GH, WM, "FLR")        # 2 cm proud of the brick (review 3)
for uc in (-237.00, -236.65, -235.27):
    octo(S, S.db, su(uc), OFF + 0.10, 0.075, Z_GS, Z_GH + 0.02, WM)
# concrete sill ledge under the whole window band (pano 2: a deep, slightly sloping ledge)
S.box(S.mb, su(-239.78), su(-232.68), 0.0, OFF + 0.22, Z_GS - 0.17, Z_GS, CO, "FTDLR")
# projecting brick course over the window heads, W corner to the recess (pano 2 / 40)
S.box(S.mb, -OFF, su(REC["u0"]), OFF, OFF + 0.025, 6.62, 6.72, BR, "FTDL")
skin(S, Z_BASE, Z_SOF, BR, s0=-OFF, s1=su(REC["u0"]))
skin(S, Z_BASE, Z_SOF, ST, s0=su(REC["u1"]), s1=su(-225.53))
skin(S, Z_BASE, Z_SOF, BR, s0=su(-225.53), s1=L_S + OFF)
S.rect_s(S.mb, su(REC["u0"]), 0.0, OFF, Z_BASE, Z_SOF, 1, BR)      # skin ends at the recess mouth
S.rect_s(S.mb, su(REC["u1"]), 0.0, OFF, Z_BASE, Z_SOF, -1, ST)
sign(S, su(-232.64), su(-232.28), 5.49, 5.76, "4609")                                   # address plaque
# CMU wall sign (review 1): plain dark backing, the text field 5 mm proud of it and clear of the red tab
S.box(S.db, su(-227.53), su(-226.69), OFF, OFF + 0.02, 5.44, 5.84, SGD, "FTDLR")
sign(S, su(-227.50), su(-226.88), 5.47, 5.81, "4609 Winthrop St.", w0=OFF + 0.02, d=0.005)
S.box(S.db, su(-226.84), su(-226.67), OFF + 0.02, OFF + 0.03, 5.66, 5.88, SGR, "FTDLR")  # red CMU tab
# --- upper storey: the light metal panel band (7.28..10.42, 8 cm proud of the brick), 2.2 m panels in 4 rows + a
#   bottom strip, three windows at the W end (W1 wide, W2 narrow, W3 wide; 3 lights, top two with pale blinds),
#   a wall lamp at the top near the middle, light metal coping.
for u0, u1 in ((-239.45, -237.30), (-236.40, -235.50), (-235.05, -232.95)):
    window(S, su(u0), su(u1), 8.26, 9.80, rows=[8.78, 9.29], light_from=8.81)
skin(S, Z_SOF, Z_BTOP, AP, s0=-BAND, s1=L_S + BAND, w_out=BAND)
S.rect_z(S.mb, -BAND, L_S + BAND, 0.0, BAND, Z_SOF, -1, AP)                     # band underside / overhang
band_joints(S, -BAND, L_S + BAND, Z_SOF, Z_BTOP,
            [su(u) for u in (-224.35, -226.50, -228.67, -230.85, -232.95, -235.05, -237.20, -239.30)])
S.box(S.mb, -BAND - 0.03, L_S + BAND + 0.03, 0.0, BAND + 0.03, Z_BTOP, ROOF_S, WM, "FTDLR")   # coping (full corners)
S.box(S.db, su(-229.92), su(-229.68), BAND, BAND + 0.18, 10.08, 10.30, MG, "FTDLR")             # wall lamp
S.box(S.db, su(-223.12), su(-222.88), BAND, BAND + 0.18, 10.05, 10.27, MG, "FTDLR")             # lamp, SE corner (review 7)
emit_wall(S)

# --- entrance recess (massing notch): white stucco side and back walls, glazed aluminium door pair with transom on
#   the back wall, a tall narrow sidelight W of a low white stucco block, a narrow sidelight on the E return,
#   white soffit, concrete landing (one step up from the sidewalk) with two white planters.
Z_LAND = dem(-229.7, 121.0) + 0.38
RB = Wall("RecBack", (REC["u0"], REC["v1"]), (REC["u1"], REC["v1"]), "S")   # outward south, s = u - u0
rs = lambda u: u - REC["u0"]
window(RB, rs(-231.10), rs(-230.55), Z_LAND, 6.85, rows=[6.60])
RB.holes[-1] = RB.holes[-1][:4] + (True,)
door(RB, rs(-229.36), rs(-228.05), Z_LAND, 6.85, m=WM, glazed=True, bars_z=[6.60], bars_s=[rs(-228.70)])
skin(RB, Z_LAND - 0.05, Z_SOF - 0.01, ST, s0=0.03, s1=RB.L - 0.03, w_out=0.03)
RB.box(RB.mb, rs(-230.50), rs(-229.42), 0.03, 0.60, Z_LAND, 5.98, ST, "FTLR")       # low white block
RB.box(RB.db, rs(-229.10), rs(-228.98), GW + 0.05, GW + 0.10, Z_LAND + 0.95, Z_LAND + 1.15, MG, "FTDLR")
emit_wall(RB)
RW = Wall("RecW", (REC["u0"], WS), (REC["u0"], REC["v1"]), "S")             # outward +u (into the recess)
skin(RW, Z_LAND - 0.05, Z_SOF - 0.01, ST, s0=-OFF, s1=RW.L - 0.03, w_out=0.03)
emit_wall(RW)
RE = Wall("RecE", (REC["u1"], REC["v1"]), (REC["u1"], WS), "S")             # outward -u, s = 123.0 - v
window(RE, 0.10, 0.70, Z_LAND, 6.85)
RE.holes[-1] = RE.holes[-1][:4] + (True,)
skin(RE, Z_LAND - 0.05, Z_SOF - 0.01, ST, s0=0.03, s1=RE.L + OFF, w_out=0.03)
emit_wall(RE)
RF = MB()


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


gbox(RF, REC["u0"] + 0.03, REC["u1"] - 0.03, WS, REC["v1"] - 0.03, Z_SOF - 0.012, Z_SOF - 0.002, WM, "D")   # soffit
gbox(RF, -231.90, -227.55, 120.95, REC["v1"] - 0.03, Z_BASE, Z_LAND, CO, "TSEW")                          # landing
for u0 in (-230.20, -228.95):                                                                              # planters
    gbox(RF, u0, u0 + 0.85, 121.70, 122.15, Z_LAND, Z_LAND + 0.40, ST, "TNESW")
    gbox(RF, u0 + 0.05, u0 + 0.80, 121.75, 122.10, Z_LAND + 0.40, Z_LAND + 0.41, MD, "T")
emit(RF, "F_Entrance", "FACADE_S")
DL = MB()
for u in (-230.6, -228.8):                                                                                 # downlights
    gbox(DL, u - 0.08, u + 0.08, 122.20, 122.36, Z_SOF - 0.02, Z_SOF - 0.012, WM, "DNESW")
emit(DL, "F_Entrance_detail", DETAIL, collide=False)

# ================================================================== EAST: Zebina Way face of the south block (u -222.60)
# s = v - WS (outward east). Painted brick with two glass-block windows (the S one over a smooth infill patch),
#   the metal band with one 2-light window over a brown louvre, conduit along the top, a wall pack at the N corner.
E = Wall("E", (WE_S, WS), (WE_S, STEP), "E")
sv = E.s_v
glass_block(E, sv(122.60), sv(124.00), 5.85, 6.65)
E.rect_w(E.mb, sv(122.60), sv(124.00), 5.20, 5.85, OFF + 0.006, ST)                    # infilled opening below
glass_block(E, sv(125.50), sv(126.50), 5.40, 6.40)
skin(E, Z_BASE, Z_SOF, BR, s0=-OFF, s1=E.L + OFF)
window(E, sv(125.75), sv(126.65), 8.55, 9.75, rows=[9.15])
E.box(E.mb, sv(125.60), sv(126.80), BAND, BAND + 0.10, 7.95, 8.40, MD, "FTDLR")         # louvre / grille
for z in (8.05, 8.14, 8.23, 8.32):
    E.box(E.db, sv(125.62), sv(126.78), BAND + 0.10, BAND + 0.115, z, z + 0.03, MG, "FTD")
skin(E, Z_SOF, Z_BTOP, AP, s0=-BAND, s1=E.L + BAND, w_out=BAND)
E.rect_z(E.mb, 0.0, E.L + BAND, 0.0, BAND, Z_SOF, -1, AP)        # from s 0: S face's underside has the corner
band_joints(E, -BAND, E.L + BAND, Z_SOF, Z_BTOP, [sv(123.80), sv(126.00)])
E.box(E.mb, 0.0, E.L + BAND + 0.03, 0.0, BAND + 0.03, Z_BTOP, ROOF_S, WM, "FTDR")
E.box(E.db, 0.20, E.L - 0.10, BAND + 0.02, BAND + 0.08, 10.24, 10.30, MG, "FTDLR")      # conduit along the top
E.box(E.db, sv(127.85), sv(128.10), OFF, OFF + 0.20, 7.00, 7.25, MG, "FTDLR")            # wall pack, N corner
g_m = dem(-222.3, 127.4)
for v0 in (126.95, 127.40):                                                               # electric meters (review 7)
    E.box(E.db, sv(v0), sv(v0 + 0.32), OFF, OFF + 0.14, g_m + 1.10, g_m + 1.55, MG, "FTDLR")
E.box(E.db, sv(127.00), sv(127.67), OFF, OFF + 0.05, g_m + 1.62, g_m + 1.70, MG, "FTDLR")   # conduit header
emit_wall(E)

# --- the 1.1 m return at v 128.25 between the south block's E face and the annex (outward north, s = -222.6 - u)
R3 = Wall("Ret", (WE_S, STEP), (A["e"], STEP), "E")
skin(R3, Z_BASE, Z_SOF, BR, s0=-OFF, s1=R3.L)
skin(R3, Z_SOF, Z_BTOP, AP, s0=-BAND, s1=R3.L, w_out=BAND)
R3.rect_z(R3.mb, 0.0, R3.L, 0.0, BAND, Z_SOF, -1, AP)
R3.box(R3.mb, 0.0, R3.L, 0.0, BAND + 0.03, Z_BTOP, ROOF_S, WM, "FTD")
emit_wall(R3)

# ================================================================== the NE annex (mid-grey metal panels, review 2)
# E face on Zebina Way (u -223.70, outward east, s = v - 128.25): tall strip along the roof step (top 10.45 to
#   v 129.55), then 8.70; vertical panel seams, galvanised downspout at the NE corner (Street View 2020).
AE = Wall("AnnexE", (A["e"], STEP), (A["e"], A["n"]), "E")
ae = AE.s_v
skin(AE, Z_BASE, A["flat_z"] - 0.06, MG, s0=OFF, s1=ae(A["strip_n"]))
skin(AE, Z_BASE, A["low_z"] - 0.06, MG, s0=ae(A["strip_n"]), s1=AE.L + OFF)
AE.rect_s(AE.mb, ae(A["strip_n"]), 0.0, OFF, A["low_z"] - 0.06, A["flat_z"] - 0.06, 1, MG)
AE.box(AE.mb, OFF, ae(A["strip_n"]) + 0.04, 0.0, OFF + 0.04, A["flat_z"] - 0.06, A["flat_z"], MD, "FTDLR")
AE.box(AE.mb, ae(A["strip_n"]), AE.L + OFF + 0.04, 0.0, OFF + 0.04, A["low_z"] - 0.06, A["low_z"], MD, "FTDLR")
for v in (129.55, 130.55, 131.45):
    AE.box(AE.db, ae(v) - 0.02, ae(v) + 0.02, OFF, OFF + 0.02, Z_BASE, (A["flat_z"] if v < 129.6 else A["low_z"]) - 0.06,
           MD, "FLR")
for z in (6.10, 7.40):
    AE.box(AE.db, OFF, AE.L + OFF, OFF, OFF + 0.012, z - 0.012, z + 0.012, MG, "FTD")
AE.box(AE.db, AE.L - 0.14, AE.L - 0.04, OFF, OFF + 0.10, Z_BASE, A["low_z"] - 0.10, MG, "FLR")   # downspout
emit_wall(AE)

# N face of the annex's E part (v 132.35, u -223.70..-226.60, outward north, s = -223.70 - u): the roof falls
#   to the street (10.45 -> 8.70), grey metal door at the W end with a lamp over it (Street View 2020, heading 175)
AN = Wall("AnnexN", (A["e"], A["n"]), (A["knee0"], A["n"]), "N")
an = lambda u: A["e"] - u
g_an = dem(-225.5, 132.6)
door(AN, an(-225.55), an(-226.45), g_an, g_an + 2.10, m=MD)
skin(AN, Z_BASE, A["low_z"] - 0.06, MG, s0=-OFF, s1=AN.L)
k1 = an(A["knee1"])
zt = lambda s: annex_roof(A["e"] - s, 0) - 0.06
AN.quad(AN.mb, [(k1, OFF, A["low_z"] - 0.06), (AN.L, OFF, A["low_z"] - 0.06), (AN.L, OFF, zt(AN.L)), (k1, OFF, zt(k1))],
        (0, 1, 0), MG)
AN.quad(AN.mb, [(-OFF - 0.04, OFF + 0.04, A["low_z"]), (k1, OFF + 0.04, A["low_z"]), (AN.L, OFF + 0.04, annex_roof(A["knee0"], 0)),
                 (AN.L, OFF + 0.04, annex_roof(A["knee0"], 0) - 0.12), (k1, OFF + 0.04, A["low_z"] - 0.12),
                 (-OFF - 0.04, OFF + 0.04, A["low_z"] - 0.12)], (0, 1, 0), MD)                    # coping / fascia
for z in (6.10, 7.40):
    AN.box(AN.db, -OFF, AN.L, OFF, OFF + 0.012, z - 0.012, z + 0.012, MG, "FTD")
AN.box(AN.db, an(-225.95) - 0.10, an(-225.95) + 0.10, OFF, OFF + 0.14, g_an + 2.30, g_an + 2.45, MG, "FTDLR")   # lamp
AN.box(AN.db, an(-224.70) - 0.07, an(-224.70) + 0.07, OFF, OFF + 0.10, g_an + 2.60, g_an + 2.72, MG, "FTDLR")
emit_wall(AN)

# the low vestibule NW of the annex (M_Annex_LowNW, top 7.75): glass-block front under a thin dark canopy
VN = Wall("VestN", (A["knee0"], A["n"]), (WE_N, A["n"]), "N")             # outward north, s = -226.60 - u
vn = lambda u: A["knee0"] - u
g_v = dem(-228.3, 132.6)
glass_block(VN, vn(-226.65), vn(-227.65), g_v + 0.05, 7.25, unit=0.20)   # directly W of the annex door (review 4)
skin(VN, Z_BASE, AL["top"] - 0.30, MD, s0=0.0, s1=VN.L)
VN.box(VN.mb, -0.02, VN.L, 0.0, 0.45, AL["top"] - 0.30, AL["top"], MD, "FTDLR")             # canopy slab
emit_wall(VN)

# ================================================================== NORTH BLOCK, E face (u -229.05, outward east)
# Painted concrete block, dark coping. s = v - 128.25. Above the annex (v < 131.30) only the top 0.6 m shows; over
#   the vestibule (v 131.30..132.35) a small 2-light window; on the yard (v 132.35..137.50) the big 3x2 window with
#   blinds, a glazed sectional door and a grey door (Street View 2020, N end of Zebina Way).
NE_ = Wall("NBlockE", (WE_N, STEP), (WE_N, WN), "E")
ne = NE_.s_v
g_y = lambda v: dem(-228.0, v)
window(NE_, ne(131.45), ne(132.25), 8.60, 9.60, rows=[9.10])
window(NE_, ne(133.80), ne(136.90), 8.45, 9.95, rows=[9.20], cols=[ne(134.83), ne(135.87)], light_from=9.23)
door(NE_, ne(133.30), ne(134.60), g_y(134.0), g_y(134.0) + 2.30, m=MG, glazed=True,
     bars_z=[g_y(134.0) + 0.58, g_y(134.0) + 1.15, g_y(134.0) + 1.72])
door(NE_, ne(135.55), ne(136.50), g_y(136.0), g_y(136.0) + 2.10)
skin(NE_, A["flat_z"], Z_NTOP, BR, s0=0.0, s1=ne(AL["v0"]))
skin(NE_, AL["top"], Z_NTOP, BR, s0=ne(AL["v0"]), s1=ne(A["n"]))
skin(NE_, Z_BASE, Z_NTOP, BR, s0=ne(A["n"]), s1=NE_.L + OFF)
NE_.box(NE_.mb, -0.0, NE_.L, 0.0, OFF + 0.05, Z_NTOP, roof_n(WE_N, WN), MD, "FTDL")        # dark coping
NE_.box(NE_.db, NE_.L - 0.30, NE_.L - 0.18, OFF, OFF + 0.12, Z_BASE, Z_NTOP - 0.05, MG, "FLR")   # downspout
emit_wall(NE_)

# ================================================================== NORTH BLOCK, N face (v 137.50, Henry St lot side)
# Painted concrete block, one 2-light window high up (Google 3D obliques only: position +-1 m). s = -229.05 - u.
NN = Wall("NBlockN", (WE_N, WN), (WW, WN), "N")
nn = lambda u: WE_N - u
window(NN, nn(-230.30), nn(-232.30), 8.60, 9.90, rows=[9.25])   # near the E end (NE 3D oblique, review 6); assumed
skin(NN, Z_BASE, Z_NTOP, BR, s0=-OFF, s1=NN.L)
NN.box(NN.mb, -OFF - 0.05, NN.L, 0.0, OFF + 0.05, Z_NTOP, roof_n(WW, WN), MD, "FTDL")
emit_wall(NN)

# ================================================================== WEST: alley face (u -241.15, outward west)
# Painted brick below, the metal panel band above for the full length (taller over the north block), two dark
#   louvres near the N end and a small window (Google 3D obliques only: positions +-1 m). s = WN - v.
Wf = Wall("W", (WW, WN), (WW, WS), "W")
wv = lambda v: WN - v
window(Wf, wv(130.90), wv(130.00), 8.60, 9.60, rows=[9.10])
for v1, v0 in ((137.00, 135.80), (135.40, 134.20)):                                           # louvres
    Wf.box(Wf.mb, wv(v1), wv(v0), BAND, BAND + 0.04, 9.20, 9.75, MD, "FTDLR")
    for z in (9.30, 9.42, 9.54, 9.66):
        Wf.box(Wf.db, wv(v1) + 0.03, wv(v0) - 0.03, BAND + 0.04, BAND + 0.055, z - 0.015, z + 0.015, MG, "FTD")
skin(Wf, Z_BASE, Z_SOF, BR, s0=-OFF, s1=Wf.L + OFF)
skin(Wf, Z_SOF, Z_NTOP, AP, s0=-OFF, s1=wv(STEP), w_out=BAND)
skin(Wf, Z_SOF, Z_BTOP, AP, s0=wv(STEP), s1=Wf.L + BAND, w_out=BAND)
Wf.rect_s(Wf.mb, wv(STEP), 0.0, BAND, Z_BTOP, Z_NTOP, 1, AP)
Wf.rect_s(Wf.mb, -OFF, OFF, BAND, Z_SOF, Z_NTOP, -1, AP)
Wf.rect_z(Wf.mb, -OFF, Wf.L, 0.0, BAND, Z_SOF, -1, AP)
WCOLS = [wv(v) for v in (135.60, 133.40, 131.20, 129.00, 126.80, 124.40)]
band_joints(Wf, -OFF, wv(STEP), Z_SOF, Z_NTOP, WCOLS, rows=BAND_ROWS + (10.45,))
band_joints(Wf, wv(STEP), Wf.L + BAND, Z_SOF, Z_BTOP, WCOLS)
Wf.box(Wf.mb, -OFF - 0.05, wv(STEP), 0.0, BAND + 0.03, Z_NTOP, roof_n(WW, WN), WM, "FTDLR")
Wf.box(Wf.mb, wv(STEP), Wf.L, 0.0, BAND + 0.03, Z_BTOP, ROOF_S, WM, "FTDL")
emit_wall(Wf)

# ================================================================== ROOFS: RTU louvres, vents, stack cap, roof step coping
RD, RFS = MB(), MB()
R = MS["RTU"]
for u in (-231.9, -231.0, -230.1):
    gbox(RD, u, u + 0.6, R["v0"] - 0.012, R["v0"], ROOF_S + 0.20, R["top"] - 0.15, MD, "S")       # louvred panels (S)
gbox(RD, R["u0"] + 0.4, R["u0"] + 1.4, R["v0"] + 0.4, R["v0"] + 1.4, R["top"], R["top"] + 0.06, MD, "TNESW")  # fan
for uc, vc in ((-235.0, 133.5), (-238.9, 130.9), (-235.0, 129.1), (-237.3, 126.6), (-240.3, 137.1)):   # small vents
    z0 = roof_n(uc, vc) if vc > STEP else ROOF_S
    gbox(RFS, uc - 0.20, uc + 0.20, vc - 0.20, vc + 0.20, z0 - 0.05, z0 + 0.35, MG, "TNESW")
SK = MS["STACK"]
gbox(RFS, SK["u"] - 0.26, SK["u"] + 0.26, SK["v"] - 0.26, SK["v"] + 0.26, SK["top"] - 0.08, SK["top"] + 0.02, MG)  # cap
# light coping along the roof step's south edge (v 128.25, north roof 11.26 over the south roof 10.55)
gbox(RFS, WW, WE_N, STEP - 0.12, STEP + 0.05, roof_n(WW, STEP) - 0.10, roof_n(WW, STEP) - 0.005, WM, "TSEWD")
emit(RFS, "F_Roof_equipment", "ROOFS")
emit(RD, "F_Roof_detail", DETAIL, collide=False)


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
print("SIGNS", SIGNS)
print("Z_LAND", round(Z_LAND, 2), "G_ANNEX_N", round(g_an, 2), "G_VEST", round(g_v, 2))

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
