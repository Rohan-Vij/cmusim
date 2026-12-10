# 1011 Devonshire Road (CMU; OSM way/544174667): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1011.blend \
#       --python blender/reference/devonshire_1011/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1011_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1011 (FACADE_W / S / E / N, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the massing
# stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, sash66, shutters, window,
# door_leaf, gbox, gprism, bar, box_uvs) are the ones devonshire_1021/src/facades.py uses.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View May 2008, pano 40.4468808,-79.9438188, heading 92 (spring, before the front tree filled in): the W
#     front head-on. N end of the front wall -> portico centre 6.15 m gives ~43 px/m on the zoom; the shuttered ground
#     window sits 2.44 m from the N end (v ~203.8, under the N dormer), the 2nd-floor windows sit over it and over the
#     portico (v ~200.05, under the S dormer). Nothing else on the front: brick S of the portico.
#   Street View Sep 2023, pano 40.4467691,-79.943823, heading 60-72: the portico close up (two round white columns,
#     white pilasters at the wall, a pediment with a red roof, a hanging black lantern, a maroon door with glazed
#     sidelights both sides), the 2nd-floor window over it with black shutters, the white eave gutter, a dark downspout
#     at the SW corner, a small white oval plaque S of the portico (not legible).
#   Street View Sep 2023 + May 2008, pano 40.4468281,-79.9438026 heading 92: the white N sun room seen past the front
#     wall (corner posts, a pair of glazed French doors between two multi-pane windows, transom lights over all).
#   Street View Sep 2023 + May 2008, pano 40.4466785,-79.9438183, heading 45-75: the S side. The front block's S gable
#     with one shuttered window high in the gable, the white W dormers (white cheeks), both chimneys; the low S bay /
#     porch with a white corner post and a dark glazed front under a low roof; the wing behind with its white dormer.
#     A garage with dark doors further along the driveway has its gable toward the street, so it is a separate building
#     at the end of the drive, not the wing (the wing's S side is an eave side).
#   Google satellite (2026): the roofs are red / terracotta now (the 2008 pano shows grey: re-roofed since). Kept
#     MAT_RoofTileRed from the massing pass.
#   Not seen at street level (ASSUMED, marked below): the front block S wall below the gable, the main body's S wall
#     over the S bay, the wing, the main body's N and E walls, the front block's N wall, the sun room's N and E sides.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1011", "DEVONSHIRE_1011"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
FD = MS["FASCIA_D"]
FU0, FU1, FV0, FV1 = MS["FRONT_WALL"]               # 158.70 / 166.45 / 197.40 / 206.20
MU0, MU1, MV0, MV1 = MS["MAIN_WALL"]                # 162.80 / 170.55 / 198.80 / 206.10
WU0, WU1, WV0, WV1 = MS["WING_WALL"]                # 170.55 / 177.20 / 196.00 / 202.80
SBU0, SBU1, SBV0, SBV1 = MS["SBAY"]                 # 166.45 / 170.55 / 196.90 / 198.80
NPU0, NPU1, NPV0, NPV1 = MS["NPORCH"]               # 159.30 / 163.50 / 206.20 / 208.45
PTU0, PTU1, PTV0, PTV1 = MS["PORTICO"]              # 156.95 / 158.70 / 199.15 / 200.95
PT_SOFFIT = MS["PORTICO_Z"][0]                      # 11.85
Z_FS, Z_MS, Z_WS = MS["Z_FRONT_SOFFIT"], MS["Z_MAIN_SOFFIT"], MS["Z_WING_SOFFIT"]   # 14.32 / 14.38 / 11.50
FRONT_PLANES, MAIN_PLANES, WING_PLANES = MS["FRONT_PLANES"], MS["MAIN_PLANES"], MS["WING_PLANES"]
FR, MR, WR = (MS["ridge_of"](p) for p in (FRONT_PLANES, MAIN_PLANES, WING_PLANES))  # 162.59 / 202.62 / 199.52
FRONT_EAVE_U, FRONT_END_V = MS["FRONT_EAVE_U"], MS["FRONT_END_V"]
MAIN_EAVE_V, MAIN_RAKE_U = MS["MAIN_EAVE_V"], MS["MAIN_RAKE_U"]
WING_EAVE_V, WING_RAKE_U = MS["WING_EAVE_V"], MS["WING_RAKE_U"]
DORMERS, STACKS = MS["DORMERS"], MS["STACKS"]


def roof2(planes, s):
    """top of a two-plane gable roof at s (u for the front block, v for the main body and the wing)"""
    (a0, b0), (a1, b1) = planes
    return min(a0 * s + b0, a1 * s + b1)


def sbay_z(v):                                       # S bay lean-to: 11.80 at its S edge -> 12.40 at the main S wall
    z0, z1 = MS["SBAY_Z"]
    return z0 + (z1 - z0) * (v - SBV0) / (SBV1 - SBV0)


def np_z(v):                                         # N porch: 12.35 at the front block's N wall -> 12.05 at its N edge
    zn, zw = MS["NPORCH_Z"]
    return zw + (zn - zw) * (v - NPV0) / (NPV1 - NPV0)


OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 9.55                       # ground floor: the walk at the portico is 9.11 (DEM), two risers up (2023 close-up)
FFW = 9.40                      # rear wing floor: one step down (its eaves are only 2.4 m over the ground, 9.1-9.3)
FFP = 9.40                      # sun room floor (2008/2023: its sills sit lower than the main front's)
GR = (10.30, 11.80)             # ground-floor sashes (2008 head-on: ~1.5 m tall, heads level with the portico soffit)
UP = (12.95, 14.15)             # 2nd floor: heads just under the soffit (2023: the gutter sits right over the heads)
WIN_W, SH = 1.00, 0.42          # front windows (2008 zoom ~1.0 m) and black louvred shutters (~0.45 each)
SIDE_W = 0.95                   # ASSUMED side / back windows
V_N, V_DOOR = 203.80, 200.05    # front bays: the N bay (under dormer A) and the door / bay over it (under dormer B)

BRICK, TILE, WHITE, MEMB = "MAT_BrickRed", "MAT_RoofTileRed", "MAT_TrimWhite", "MAT_RoofMembrane"
GLASS, DARK, CONC, DOOR = "MAT_Glass", "MAT_TrimDark", "MAT_Concrete", "MAT_DoorMaroon"
BLUE = DOOR                     # door_leaf()'s default leaf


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



# ------------------------------------------------------------------ materials (shared names / values; 8 in all)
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
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # black shutters, lantern, downspouts (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoop, steps, chimney caps, flue tiles (shared)
mat(DOOR, (0.26, 0.07, 0.09), 0.45)                       # the maroon front door (2023 close-up)
assert all(n in bpy.data.materials for n in (BRICK, TILE, WHITE, MEMB))     # massing.py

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


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=OFF, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal. Holes outside z0..top are ignored for this skin piece."""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                   zb > ztop + 1e-6]))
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
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def sash66(W, a, b, za, zh, lites=(3, 2), d0=GW):
    """white double-hung (Street View: 6-over-6 sashes everywhere): frame, meeting rail, muntins"""
    d1 = d0 + 0.05
    fw = 0.065
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, WHITE, "FTD")          # meeting rail
    nx, nz = lites
    for k in range(1, nx):
        x = a + fw + (b - a - 2 * fw) * k / nx
        W.db.box(x - 0.012, x + 0.012, d0, d0 + 0.03, za + fw, zh - fw, WHITE, "FLR")
    for z0s, z1s in ((za + fw, zm - 0.035), (zm + 0.035, zh - fw)):
        for k in range(1, nz):
            z = z0s + (z1s - z0s) * k / nz
            W.db.box(a + fw, b - fw, d0, d0 + 0.03, z - 0.012, z + 0.012, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw):
    """black louvred shutters either side (Street View head-on / S side: full sash height): board, stiles, louvres"""
    for x0, x1 in ((a - 0.03 - sw, a - 0.03), (b + 0.03, b + 0.03 + sw)):
        W.db.box(x0, x1, OFF, OFF + 0.03, za - 0.03, zh + 0.03, DARK, "FTDLR")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, OFF + 0.03, OFF + 0.045, za - 0.03, zh + 0.03, DARK, "FLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.05, x1 - 0.05, OFF + 0.03, OFF + 0.045, zz - 0.04, zz + 0.04, DARK, "FTD")
        z = za + 0.06
        while z < zh - 0.04:
            if abs(z - zz) > 0.07:
                W.db.box(x0 + 0.05, x1 - 0.05, OFF + 0.03, OFF + 0.04, z - 0.012, z + 0.012, DARK, "FD")
            z += 0.085


def window(W, sc, width, za, zh, shut=0.0, lites=(3, 2), sill=True):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash66(W, a, b, za, zh, lites)
    if sill:                                                                                    # brick rowlock sill
        W.mb.box(a - 0.05, b + 0.05, GW, OFF + 0.06, za - 0.10, za, BRICK, "FTDLR")
    if shut:
        shutters(W, a, b, za, zh, shut)


def basement(W, sc, width, zg):
    """small basement light at grade (1098 view: dark sashes just above the lawn on the S side)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zg + 0.05, zg + 0.36))
    W.mb.rect_w(a, b, zg + 0.05, zg + 0.36, GW, 1, GLASS)
    W.db.box(a, b, GW, GW + 0.04, zg + 0.05, zg + 0.36, WHITE, "F")
    W.db.box((a + b) / 2 - 0.015, (a + b) / 2 + 0.015, GW, GW + 0.05, zg + 0.05, zg + 0.36, WHITE, "FLR")


def door_leaf(W, a, b, zs, zt, leaf=BLUE):
    """panelled leaf on the glass plane: six raised panels, knob"""
    W.mb.rect_w(a, b, zs, zt, GW, 1, leaf)
    for z0, z1 in ((zs + 0.15, zs + 0.70), (zs + 0.80, zs + 1.35), (zs + 1.45, zt - 0.12)):
        for x0, x1 in ((a + 0.10, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.10)):
            W.db.box(x0, x1, GW, GW + 0.02, z0, z1, leaf, "FTDLR")
    W.db.box(a + 0.07, a + 0.13, GW, GW + 0.07, zs + 0.95, zs + 1.02, DARK, "FTDLR")         # knob


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


# ================================================================== extra openings
def french(W, a, b, zs, zt, leaves=2, lites=(2, 5)):
    """glazed French door(s) on the glass plane: white stiles / rails, muntins, bottom panel (sun room)"""
    W.mb.rect_w(a, b, zs, zt, GW, 1, GLASS)
    lw = (b - a) / leaves
    fw = 0.07
    for k in range(leaves):
        x0, x1 = a + k * lw, a + (k + 1) * lw
        W.db.box(x0, x1, GW, GW + 0.05, zt - fw, zt, WHITE, "FD")
        W.db.box(x0, x1, GW, GW + 0.05, zs, zs + 0.35, WHITE, "FT")                      # bottom rail / panel
        W.db.box(x0, x0 + fw, GW, GW + 0.05, zs + 0.35, zt - fw, WHITE, "FR")
        W.db.box(x1 - fw, x1, GW, GW + 0.05, zs + 0.35, zt - fw, WHITE, "FL")
        nx, nz = lites
        for j in range(1, nx):
            x = x0 + fw + (x1 - x0 - 2 * fw) * j / nx
            W.db.box(x - 0.012, x + 0.012, GW, GW + 0.03, zs + 0.35, zt - fw, WHITE, "FLR")
        for j in range(1, nz):
            z = zs + 0.35 + (zt - fw - zs - 0.35) * j / nz
            W.db.box(x0 + fw, x1 - fw, GW, GW + 0.03, z - 0.012, z + 0.012, WHITE, "FTD")


def lights(W, a, b, za, zh, n, d0=GW):
    """a row of fixed lights (transoms): glass, white frame, n-1 bars"""
    W.mb.rect_w(a, b, za, zh, d0, 1, GLASS)
    W.db.box(a, b, d0, d0 + 0.04, za, za + 0.05, WHITE, "FT")
    W.db.box(a, b, d0, d0 + 0.04, zh - 0.05, zh, WHITE, "FD")
    for k in range(1, n):
        x = a + (b - a) * k / n
        W.db.box(x - 0.015, x + 0.015, d0, d0 + 0.04, za + 0.05, zh - 0.05, WHITE, "FLR")


def gable_top(planes, s_of, z_floor):
    """skin top for a gable wall: under the rake plate (roof plane - fascia depth), never below z_floor"""
    return lambda s: max(z_floor, roof2(planes, s_of(s)) - FD - 0.01)


def _soffit(planes, e0, e1):
    """underside of a gable roof's boxed eave section (massing gable_section): linear from eave e0 to eave e1"""
    (a0, b0), (a1, b1) = planes
    z0, z1 = a0 * e0 + b0 - FD, a1 * e1 + b1 - FD
    return lambda s: z0 + (z1 - z0) * (s - e0) / (e1 - e0) + 0.01


front_soff = _soffit(FRONT_PLANES, *FRONT_EAVE_U)    # by u
main_soff = _soffit(MAIN_PLANES, *MAIN_EAVE_V)       # by v
wing_soff = _soffit(WING_PLANES, *WING_EAVE_V)       # by v


# ================================================================== W FRONT (Devonshire Rd, outward -u)
def facade_w():
    w = Wall("W_Front", (FU0, FV1), (FU0, FV0))                # s = FV1 - v
    S = lambda v: FV1 - v
    window(w, S(V_N), WIN_W, *GR, shut=SH)                     # 2008 head-on
    window(w, S(V_N), WIN_W, *UP, shut=SH)                     # 2008 head-on
    window(w, S(V_DOOR), WIN_W, *UP, shut=SH)                  # 2023 close-up (over the portico)
    # front door (2023 close-up): maroon six-panel leaf with a glazed sidelight each side in a white frame
    sc = S(V_DOOR)
    oa, ob, la, lb, ZT, ZH = sc - 0.70, sc + 0.70, sc - 0.44, sc + 0.44, 11.55, 11.62
    w.holes.append((oa, ob, FF, ZH, "stepped"))
    door_leaf(w, la, lb, FF, ZT, leaf=DOOR)
    w.mb.rect_w(oa, la, FF, ZH, GW, 1, WHITE)
    w.mb.rect_w(lb, ob, FF, ZH, GW, 1, WHITE)
    w.mb.rect_w(la, lb, ZT, ZH, GW, 1, WHITE)
    for x0, x1 in ((oa + 0.06, la - 0.05), (lb + 0.05, ob - 0.06)):                     # sidelights, 4 lights
        w.db.box(x0, x1, GW, GW + 0.005, FF + 0.45, ZT - 0.08, GLASS, "F")
        for k in range(1, 4):
            z = FF + 0.45 + (ZT - 0.08 - FF - 0.45) * k / 4
            w.db.box(x0, x1, GW, GW + 0.02, z - 0.012, z + 0.012, WHITE, "FTD")
    w.mb.box(oa, ob, 0.0, OFF + 0.04, FF - 0.04, FF + 0.01, CONC, "FTLR")                 # threshold
    for x0, x1 in ((sc - 0.92, oa), (ob, sc + 0.92)):                                       # white pilasters
        w.mb.box(x0, x1, OFF, OFF + 0.06, FF - 0.02, PT_SOFFIT, WHITE, "FLR")
    # oval house-number plaque S of the portico (2023 close-up; the wording is not legible)
    sg = MB()
    zc, sp = 11.20, S(198.83)
    sg.box(sp - 0.17, sp + 0.17, OFF, OFF + 0.02, zc - 0.08, zc + 0.08, WHITE, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "(oval house-number plaque beside the door; wording not legible in Street View)"
    ob_["cm_collide"] = 0
    zt = front_soff(FU0 - OFF)
    skin(w, -OFF, w.L + OFF, Z_BASE, zt, BRICK)
    downspout(w, w.L - 0.12, w.ground(w.L - 0.12) - 0.05, zt - 0.05, m=DARK)              # SW corner (2023)
    downspout(w, 0.12, w.ground(0.12) - 0.05, zt - 0.05, m=DARK)                          # NW corner (ASSUMED)
    emit(w, "W")


# ================================================================== front block S gable, S bay, main S wall over it
def facade_s():
    w = Wall("S_Front", (FU0, FV0), (FU1, FV0))                # s = u - FU0
    S = lambda u: u - FU0
    for u in (160.40, 164.70):                                  # ASSUMED (hidden by the driveway trees)
        window(w, S(u), SIDE_W, *GR, shut=SH)
        window(w, S(u), SIDE_W, *UP, shut=SH)
    window(w, S(FR), 0.75, 15.25, 16.30, shut=0.30, lites=(2, 2))                        # gable window (seen)
    top = gable_top(FRONT_PLANES, lambda s: FU0 + s, Z_FS)
    skin(w, -OFF, w.L, Z_BASE, top, BRICK, breaks=[S(FR)])
    skin(w, w.L, w.L + OFF, 11.85, top, BRICK)                                            # corner over the S bay
    emit(w, "S")

    # front block E face over the S bay (eave side)
    w = Wall("E_FrontS", (FU1, FV0), (FU1, MV0))               # s = v - FV0
    skin(w, -OFF, w.L, 11.85, front_soff(FU1 + OFF), BRICK)
    emit(w, "E")

    # main body S wall over the S bay roof: one shuttered 2nd-floor window (ASSUMED)
    w = Wall("S_Main", (FU1, MV0), (MU1, MV0))                 # s = u - FU1
    window(w, 168.50 - FU1, SIDE_W, *UP, shut=0.38)
    skin(w, 0.0, w.L + OFF, 12.30, main_soff(MV0 - OFF), BRICK)
    emit(w, "S")

    # S bay (2008 S oblique: a white corner post, a dark glazed front under a low roof): brick knee wall, white posts
    # and frieze, three glazed bays (ASSUMED enclosed, like the massing)
    KNEE = 10.20
    w = Wall("S_Bay", (SBU0, SBV0), (SBU1, SBV0))              # s = u - SBU0
    L = w.L
    posts = [(0.0, 0.14), (L / 3 - 0.07, L / 3 + 0.07), (2 * L / 3 - 0.07, 2 * L / 3 + 0.07), (L - 0.14, L)]
    for (p0, p1), (q0, q1) in zip(posts, posts[1:]):
        window(w, (p1 + q0) / 2, q0 - p1, KNEE, 11.40, lites=(3, 2))
    for p0, p1 in posts:
        w.db.box(p0 - (OFF if p0 == 0 else 0), p1, OFF, OFF + 0.05, KNEE, 11.45, WHITE, "FLR")
    SBAY_TOP = MS["SBAY_Z"][0]
    w.db.box(-OFF, L - OFF, OFF, OFF + 0.06, 11.45, SBAY_TOP, WHITE, "FTDLR")                   # frieze board
    skin(w, -OFF, L - OFF, Z_BASE, KNEE, BRICK)
    skin(w, -OFF, L - OFF, KNEE, SBAY_TOP, WHITE)
    emit(w, "S")
    w = Wall("W_Bay", (SBU0, FV0), (SBU0, SBV0))               # s = FV0 - v (0.5 m return W of the bay)
    top = lambda s: sbay_z(FV0 - s)
    skin(w, 0.0, w.L + OFF, Z_BASE, KNEE, BRICK)
    skin(w, 0.0, w.L + OFF, KNEE, top, WHITE)
    emit(w, "W")

    # wing W strip S of the S bay
    w = Wall("W_Wing", (WU0, SBV0), (WU0, WV0))                # s = SBV0 - v
    skin(w, 0.0, w.L + OFF, Z_BASE, lambda s: wing_soff(SBV0 - s), BRICK)
    emit(w, "W")


# ================================================================== rear wing (ASSUMED: never seen at street level)
def facade_wing():
    w = Wall("S_Wing", (WU0, WV0), (WU1, WV0))                 # s = u - WU0
    S = lambda u: u - WU0
    a, b = S(171.55) - 0.45, S(171.55) + 0.45                   # back door off the driveway
    w.holes.append((a, b, FFW, FFW + 1.98, "stepped"))
    door_leaf(w, a, b, FFW, FFW + 1.98, leaf=WHITE)
    w.db.box(a + 0.15, b - 0.15, GW, GW + 0.01, FFW + 1.15, FFW + 1.85, GLASS, "F")
    # casing as a frame (jambs + head) so the white leaf and its top light stay visible (review defect 1)
    w.db.box(a - 0.08, a, OFF, OFF + 0.03, FFW - 0.02, FFW + 2.06, WHITE, "FTLR")
    w.db.box(b, b + 0.08, OFF, OFF + 0.03, FFW - 0.02, FFW + 2.06, WHITE, "FTLR")
    w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.03, FFW + 1.98, FFW + 2.06, WHITE, "FTDLR")
    for u in (173.85, 175.95):
        window(w, S(u), 0.90, 10.25, 11.30)
    zt = wing_soff(WV0 - OFF)
    skin(w, -OFF, w.L + OFF, Z_BASE, zt, BRICK)
    downspout(w, w.L - 0.12, w.ground(w.L - 0.12) - 0.05, zt - 0.05, m=DARK)
    emit(w, "S")
    w = Wall("E_Wing", (WU1, WV0), (WU1, WV1))                 # s = v - WV0 (E gable)
    S = lambda v: v - WV0
    for v in (197.90, 201.10):
        window(w, S(v), 0.90, 10.25, 11.30)
    window(w, S(WR), 0.70, 12.30, 13.30, lites=(2, 2))                                     # attic light
    skin(w, -OFF, w.L + OFF, Z_BASE, gable_top(WING_PLANES, lambda s: WV0 + s, Z_WS), BRICK, breaks=[S(WR)])
    emit(w, "E")
    w = Wall("N_Wing", (WU1, WV1), (WU0, WV1))                 # s = WU1 - u
    S = lambda u: WU1 - u
    for u in (175.60, 172.60):
        window(w, S(u), 0.90, 10.25, 11.30)
    zt = wing_soff(WV1 + OFF)
    skin(w, -OFF, w.L - OFF, Z_BASE, zt, BRICK)
    downspout(w, 0.12, w.ground(0.12) - 0.05, zt - 0.05, m=DARK)
    emit(w, "N")


# ================================================================== main body E and N (ASSUMED)
def facade_main_back():
    w = Wall("E_Main", (MU1, WV1), (MU1, MV1))                 # s = v - WV1 (N of the wing)
    S = lambda v: v - WV1
    window(w, S(204.45), 0.90, *GR)
    window(w, S(204.45), 0.90, *UP)
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_MS, BRICK)
    emit(w, "E")
    w = Wall("E_MainMid", (MU1, MV0), (MU1, WV1))              # over the wing's N slope (below it: hidden)
    skin(w, -OFF, w.L - OFF, Z_WS, Z_MS, BRICK)              # ends at v WV1 - OFF where E_Main starts (no overlap)
    emit(w, "E")
    w = Wall("E_MainGable", (MU1, MV0), (MU1, MV1))            # s = v - MV0 (the gable over the wing roof)
    S = lambda v: v - MV0
    window(w, S(MR), 0.75, 16.15, 17.10, lites=(2, 2))
    skin(w, -OFF, w.L + OFF, Z_MS, gable_top(MAIN_PLANES, lambda s: MV0 + s, Z_MS), BRICK, breaks=[S(MR)])
    emit(w, "E")
    w = Wall("N_Main", (MU1, MV1), (FU1, MV1))                 # s = MU1 - u
    S = lambda u: MU1 - u
    window(w, S(168.50), SIDE_W, *GR, shut=SH)
    window(w, S(168.50), SIDE_W, *UP, shut=SH)
    zt = main_soff(MV1 + OFF)
    skin(w, -OFF, w.L, Z_BASE, zt, BRICK, w_out=OFF + 0.01)  # 1 cm off the front roof's N gable face (v 206.20)
    downspout(w, 0.12, w.ground(0.12) - 0.05, zt - 0.05, m=DARK)
    emit(w, "N")


# ================================================================== front block N gable (chimney in the middle)
def facade_n():
    ch = [s for s in STACKS if s[0] == "M_Chimney_N"][0]
    w = Wall("N_Front", (FU1, FV1), (FU0, FV1))                # s = FU1 - u
    S = lambda u: FU1 - u
    window(w, S(165.00), SIDE_W, *GR, shut=0.38)              # ASSUMED (E of the sun room)
    window(w, S(165.00), SIDE_W, *UP, shut=0.38)
    window(w, S(160.30), SIDE_W, *UP, shut=0.38)              # over the sun room roof
    top = gable_top(FRONT_PLANES, lambda s: FU1 - s, Z_FS)
    skin(w, -OFF, S(ch[2]), Z_BASE, top, BRICK, breaks=[S(FR)])
    skin(w, S(ch[1]), w.L + OFF, Z_BASE, top, BRICK, breaks=[S(FR)])
    emit(w, "N")


# ================================================================== N sun room (white; W side seen, N / E ASSUMED)
def post_row(W, xs, z0, z1):
    for x in xs:
        W.db.box(x - 0.07, x + 0.07, OFF, OFF + 0.05, z0, z1, WHITE, "FLR")


def facade_sunroom():
    TR = (11.50, 11.85)                                         # transom band (2023: lights over every bay)
    # W face (seen): corner posts, window | French doors | window, transoms over all
    w = Wall("W_Sun", (NPU0, NPV1), (NPU0, NPV0))              # s = NPV1 - v
    L = w.L
    top = lambda s: np_z(NPV1 - s)
    bays = [(0.12, 0.65), (0.73, 1.52), (1.60, L - 0.12)]
    window(w, (bays[0][0] + bays[0][1]) / 2, bays[0][1] - bays[0][0], 10.05, 11.40, lites=(2, 3), sill=False)
    window(w, (bays[2][0] + bays[2][1]) / 2, bays[2][1] - bays[2][0], 10.05, 11.40, lites=(2, 3), sill=False)
    a, b = bays[1]
    w.holes.append((a, b, FFP, 11.40, "stepped"))
    french(w, a, b, FFP, 11.40)
    w.mb.box(a, b, 0.0, OFF + 0.04, FFP - 0.04, FFP + 0.01, CONC, "FTLR")
    for a, b in bays:
        w.holes.append((a, b, *TR))
        lights(w, a, b, *TR, 3)
    post_row(w, [0.07 - OFF / 2, 0.69, 1.56, L - 0.07 + OFF / 2], FFP, TR[1])
    skin(w, -OFF, w.L, Z_BASE, FFP, BRICK)
    skin(w, -OFF, w.L, FFP, top, WHITE)
    emit(w, "W")
    # N face (ASSUMED glazed like the W side): four windows with transoms
    w = Wall("N_Sun", (NPU1, NPV1), (NPU0, NPV1))              # s = NPU1 - u
    L = w.L
    xs = [0.07 + (L - 0.14) * k / 4 for k in range(5)]
    for x0, x1 in zip(xs, xs[1:]):
        window(w, (x0 + x1) / 2, x1 - x0 - 0.14, 10.05, 11.40, lites=(2, 3), sill=False)
        w.holes.append((x0 + 0.07, x1 - 0.07, *TR))
        lights(w, x0 + 0.07, x1 - 0.07, *TR, 2)
    post_row(w, xs, FFP, TR[1])
    skin(w, -OFF, L + OFF, Z_BASE, FFP, BRICK)
    skin(w, -OFF, L + OFF, FFP, np_z(NPV1), WHITE)
    emit(w, "N")
    # E face (ASSUMED): one window
    w = Wall("E_Sun", (NPU1, NPV0), (NPU1, NPV1))              # s = v - NPV0
    L = w.L
    window(w, L / 2, 1.20, 10.05, 11.40, lites=(3, 3), sill=False)
    w.holes.append((L / 2 - 0.60, L / 2 + 0.60, *TR))
    lights(w, L / 2 - 0.60, L / 2 + 0.60, *TR, 3)
    post_row(w, [L - 0.07 + OFF / 2], FFP, TR[1])
    skin(w, 0.0, L + OFF, Z_BASE, FFP, BRICK)
    skin(w, 0.0, L + OFF, FFP, lambda s: np_z(NPV0 + s), WHITE)
    emit(w, "E")


# ================================================================== dormer windows (on the massing dormer faces)
def facade_dormers():
    for name, slope, cen, wid, face, zr in DORMERS:
        h = wid / 2
        if slope == "W":                                        # face at u = face, outward -u
            w = Wall("Dorm_" + name[-6:], (face, cen + h), (face, cen - h))
            z0, z1 = 15.60, 16.70
        else:                                                   # wing S slope, outward -v
            w = Wall("Dorm_" + name[-4:], (cen - h, face), (cen + h, face))
            z0, z1 = 13.00, 13.95
        a, b = h - 0.33, h + 0.33
        w.db.rect_w(a, b, z0, z1, 0.01, 1, GLASS)
        sash66(w, a, b, z0, z1, lites=(2, 2), d0=0.01)
        w.db.box(a - 0.06, b + 0.06, 0.0, 0.07, z0 - 0.07, z0, WHITE, "FTDLR")              # sill
        w.db.box(a - 0.06, b + 0.06, 0.0, 0.03, z1, z1 + 0.08, WHITE, "FTDLR")              # head casing
        emit(w, "W" if slope == "W" else "S")


facade_w()
facade_s()
facade_wing()
facade_main_back()
facade_n()
facade_sunroom()
facade_dormers()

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
    up = lambda s0, z0, s1, z1: (-(z1 - z0), s1 - s0)         # 2D normal (s, z) of the top segment, pointing up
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
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):     # end edges
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m_bot)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m_cap0)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m_cap1)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z): four long faces + end caps"""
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


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail


def column(mb, u, v, z0, z1, r, m, n=12):
    """round column as an n-gon prism (sides + top)"""
    P = [(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(n):
        (a0, b0), (a1, b1) = P[k], P[(k + 1) % n]
        fxyz(mb, [(a0, b0, z0), (a1, b1, z0), (a1, b1, z1), (a0, b0, z1)],
             ((a0 + a1) / 2 - u, (b0 + b1) / 2 - v, 0), m)


# ================================================================== ENTRY: portico columns, stoop and step (2023)
U_SKIN = FU0 - OFF
g_st = gz(156.2, V_DOOR)
SV0, SV1 = PTV0 - 0.15, PTV1 + 0.15
gbox(ent, 156.70, U_SKIN, SV0, SV1, g_st - 0.30, FF - 0.03, CONC, "SNWT")                         # stoop
gbox(ent, 156.35, 156.70, SV0 + 0.10, SV1 - 0.10, g_st - 0.30, (FF - 0.03 + g_st) / 2, CONC, "SNWT")   # step
for v in (PTV0 + 0.20, PTV1 - 0.20):                            # two round white columns under the pediment
    uc = PTU0 + 0.22
    gbox(ent, uc - 0.15, uc + 0.15, v - 0.15, v + 0.15, FF - 0.03, FF + 0.15, WHITE, "SNEWT")        # plinth
    column(ent, uc, v, FF + 0.15, PT_SOFFIT - 0.18, 0.10, WHITE)
    gbox(ent, uc - 0.14, uc + 0.14, v - 0.14, v + 0.14, PT_SOFFIT - 0.18, PT_SOFFIT, WHITE, "SNEWD")  # capital
# black lantern hung from the portico ceiling on the door axis (2023 close-up)
lu = (PTU0 + FU0) / 2 + 0.10
gbox(ent_d, lu - 0.01, lu + 0.01, V_DOOR - 0.01, V_DOOR + 0.01, 11.62, PT_SOFFIT, DARK, "SNEW")
gbox(ent_d, lu - 0.10, lu + 0.10, V_DOOR - 0.10, V_DOOR + 0.10, 11.56, 11.62, DARK, "SNEWTD")
gbox(ent_d, lu - 0.08, lu + 0.08, V_DOOR - 0.08, V_DOOR + 0.08, 11.30, 11.56, GLASS, "SNEWTD")
gbox(ent_d, lu - 0.06, lu + 0.06, V_DOOR - 0.06, V_DOOR + 0.06, 11.25, 11.30, DARK, "SNEWTD")
print("STOOP grade", round(g_st, 2), "top", FF - 0.03)
# back door step (wing S, ASSUMED) and the sun room sill step
g_bd = gz(171.55, WV0 - 0.5)
gbox(ent, 171.00, 172.10, WV0 - 0.45, WV0 - OFF, g_bd - 0.25, FFW - 0.03, CONC, "SEWT")
g_sr = gz(NPU0 - 0.5, (NPV0 + NPV1) / 2)
print("BACK step grade", round(g_bd, 2), "SUN step grade", round(g_sr, 2))

# ================================================================== ROOFS
# chimney caps (2023 S oblique: plain brick stacks; corbelled top course, concrete cap)
for name, u0, u1, v0, v1, z0, z1 in STACKS:
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.36, z1 - 0.24, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.06, CONC, "SNEWT")
    # no flue tiles: the lidar has no returns above the caps (review defect 3; the flues were ASSUMED)


def gutter_u(u_e, z_e, v0, v1, sgn, m=WHITE):
    """K-style gutter along an eave running along v (sgn = outward u direction), hung on the fascia"""
    a, b = sorted((u_e, u_e + sgn * 0.13))
    gbox(rd, a, b, v0, v1, z_e - 0.14, z_e - 0.01, m, "SNEWTD")


def gutter_v(v_e, z_e, u0, u1, sgn, m=WHITE):
    a, b = sorted((v_e, v_e + sgn * 0.13))
    gbox(rd, u0, u1, a, b, z_e - 0.14, z_e - 0.01, m, "SNEWTD")


(fa0, fb0), (fa1, fb1) = FRONT_PLANES
(ma0, mb0), (ma1, mb1) = MAIN_PLANES
(wa0, wb0), (wa1, wb1) = WING_PLANES
# white gutters (2023: a white gutter on the front eave; the rest ASSUMED the same)
gutter_u(FRONT_EAVE_U[0], fa0 * FRONT_EAVE_U[0] + fb0, FRONT_END_V[0], FRONT_END_V[1], -1)
gutter_u(FRONT_EAVE_U[1], fa1 * FRONT_EAVE_U[1] + fb1, FRONT_END_V[0], MAIN_EAVE_V[0], 1)
gutter_v(MAIN_EAVE_V[0], ma0 * MAIN_EAVE_V[0] + mb0, FRONT_EAVE_U[1], MAIN_RAKE_U, -1)
gutter_v(MAIN_EAVE_V[1], ma1 * MAIN_EAVE_V[1] + mb1, FRONT_EAVE_U[1], MAIN_RAKE_U, 1)
gutter_v(WING_EAVE_V[0], wa0 * WING_EAVE_V[0] + wb0, WING_RAKE_U[0], WING_RAKE_U[1], -1)
gutter_v(WING_EAVE_V[1], wa1 * WING_EAVE_V[1] + wb1, MU1, WING_RAKE_U[1], 1)
# white crown trim round the sun room's flat roof and the S bay's front edge
gbox(rd, NPU0 - OFF - 0.08, NPU0 - OFF, NPV0, NPV1 + OFF + 0.08, np_z(NPV1) - 0.12, np_z(NPV1) + 0.04, WHITE)
gbox(rd, NPU0 - OFF - 0.08, NPU1 + OFF + 0.08, NPV1 + OFF, NPV1 + OFF + 0.08, np_z(NPV1) - 0.12, np_z(NPV1) + 0.04, WHITE)
gbox(rd, NPU1 + OFF, NPU1 + OFF + 0.08, NPV0, NPV1 + OFF + 0.08, np_z(NPV1) - 0.12, np_z(NPV1) + 0.04, WHITE)
gbox(rd, SBU0 - OFF - 0.08, SBU1, SBV0 - OFF - 0.08, SBV0 - OFF, sbay_z(SBV0) - 0.12, sbay_z(SBV0) + 0.04, WHITE)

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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
