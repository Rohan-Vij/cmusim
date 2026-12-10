# 1021 Devonshire Road (CMU; OSM way/544174666): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1021.blend \
#       --python blender/reference/devonshire_1021/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1021_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1021 (FACADE_W / N / S / E, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano 40.4464998,-79.943808, heading 90, 40y: the W front head-on. Self-calibrated on the
#     pavilion (5.00 m = 339 px) and the main front (12.15 m = 740 px): camera at G ~(145.2, 165.55), f ~810 px,
#     67.8 px/m on the pavilion face, 60.9 px/m on the main face. Positions below are read off that view (+-0.1 m).
#   Street View Sep 2023, pano 40.4462308,-79.9437605 (in front of 1098/1030), heading 52, 35y: the S side past
#     1030's porch (chimney from grade, the S windows, basement lights, white downspouts).
#   Street View Sep 2023, pano 40.4465888,-79.9438131 (in front of 1020), heading 120, 45y: the NW corner, the N
#     chimney, the windows in the pavilion's N side wall, the fence and gate toward 1019.
#   Street View Sep 2023, pano 40.4464105,-79.9438038 (in front of 1026), heading 70: SW corner, S chimney cap.
#   Not seen at street level (ASSUMED, marked below): the back of the main block, the wing (garage door from the massing
#   pass's Google 3D notes), the addition.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1021", "DEVONSHIRE_1021"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, ROOF, Z_EAVE, SLOPE = MS["MAIN"], MS["ROOF"], MS["Z_EAVE"], MS["SLOPE"]
PED, PAV, CHIM_S, CHIM_N = MS["PED"], MS["PAV"], MS["CHIM_S"], MS["CHIM_N"]
WING, WING_W, DORM_S, DORM_N = MS["WING"], MS["WING_W"], MS["DORM_S"], MS["DORM_N"]
ADD, ADD_W, HOOD = MS["ADD"], MS["ADD_W"], MS["HOOD"]
Z_BASE = MS["z_base"]
DEM = MS["dem"]
za_add = MS["za"]                                   # addition roof plane (top surface)

UW, UE, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]            # 158.45 / 165.90 / 157.32 / 169.47 (review fix 1)
PU, PV0, PV1 = PAV["u0"], PAV["v0"], PAV["v1"]                              # 157.10 / 160.90 / 165.90
VC = PED["vc"]                                                              # 163.40 (front symmetry axis)
WV0, WV1, WU1 = WING_W["v0"], WING_W["v1"], WING_W["u1"]                    # 160.37 / 166.72 / 175.45
AU1, AV0, AV1 = ADD_W["u1"], ADD_W["v0"], ADD_W["v1"]                       # 178.37 / 161.65 / 165.42
Z_WE = WING["z_e"]                                                          # 13.10 (wing soffit)

OFF, GW = 0.10, 0.03            # brick skin / glass plane (w, m outward of the massing wall)
FF = 10.00                      # ground floor (head-on: door sill 9.98; three brick risers from the walk at 9.4)
GR = (10.75, 12.25)             # outer front windows, ground floor (head-on: 10.81 / 12.25)
UP = (13.70, 14.95)             # 2nd floor (13.76 / 14.96: the heads sit two courses under the cornice)
PUP = (13.60, 14.88)            # pavilion window over the door (13.58 / 14.86)
WIN_W, SH = 1.02, 0.36          # outer front windows (glass + frame 1.02), louvred shutters 0.36 each
V_BAYS = (VC + 3.95, VC - 3.95)  # 167.35 / 159.45 (head-on: 167.34 / 159.46)
SIDE_W = 0.95                   # S / N windows (1098 view: a little narrower than the front ones)

BRICK, SHINGLE, WHITE, DARK = "MAT_Brick", "MAT_RoofShingle", "MAT_TrimWhite", "MAT_TrimDark"
GLASS, BLUE, CONC = "MAT_Glass", "MAT_DoorBlue", "MAT_Concrete"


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


# ------------------------------------------------------------------ materials (shared names / colours; 7 in all)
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
mat(BLUE, (0.03, 0.07, 0.25), 0.45)                       # the blue panelled front door (head-on)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # chimney caps, flue tiles, the side-door step (shared)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE, DARK))     # massing.py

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


# ================================================================== W FRONT (Devonshire Rd, outward -u)
def facade_w():
    # --- main front N of the pavilion (s = VN - v) and S of it (s = PV0 - v)
    w = Wall("W_N", (UW, VN), (UW, PV1))
    S = lambda v: VN - v
    window(w, S(V_BAYS[0]), WIN_W, *GR, shut=SH)
    window(w, S(V_BAYS[0]), WIN_W, *UP, shut=SH)
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "W")
    w = Wall("W_S", (UW, PV0), (UW, VS))
    S = lambda v: PV0 - v
    window(w, S(V_BAYS[1]), WIN_W, *GR, shut=SH)
    window(w, S(V_BAYS[1]), WIN_W, *UP, shut=SH)
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "W")

    # --- pavilion front (s = PV1 - v): door in a white pedimented surround, 6/6 window over it (no shutters)
    w = Wall("Pav_W", (PU, PV1), (PU, PV0))
    S = lambda v: PV1 - v
    sc = S(VC)
    window(w, sc, 1.04, *PUP)
    # head-on: surround 2.28 wide (pilasters 0.30), opening 1.68 = two sidelights + a 0.90 leaf; leaf head 11.95,
    # white transom panel to the entablature at 12.22, frieze 12.22-12.50, pediment to 13.11.
    ZT, ZE, ZP = 11.95, 12.22, 12.50
    oa, ob = sc - 0.84, sc + 0.84
    la, lb = sc - 0.45, sc + 0.45
    w.holes.append((oa, ob, FF, ZE, "stepped"))
    door_leaf(w, la, lb, FF, ZT)
    w.mb.rect_w(oa, la, FF, ZE, GW, 1, WHITE)
    w.mb.rect_w(lb, ob, FF, ZE, GW, 1, WHITE)
    w.mb.rect_w(la, lb, ZT, ZE, GW, 1, WHITE)
    for x0, x1 in ((oa + 0.08, la - 0.08), (lb + 0.08, ob - 0.08)):                       # sidelights (4 lights)
        w.db.box(x0, x1, GW, GW + 0.005, 10.40, 11.85, GLASS, "F")
        for k in range(1, 4):
            z = 10.40 + 1.45 * k / 4
            w.db.box(x0, x1, GW, GW + 0.02, z - 0.012, z + 0.012, WHITE, "FTD")
    w.db.box(la - 0.03, lb + 0.03, GW, GW + 0.05, ZT - 0.02, ZT + 0.04, WHITE, "FTD")       # head casing
    w.mb.box(oa, ob, 0.0, OFF + 0.04, FF - 0.04, FF + 0.01, CONC, "FTLR")                  # threshold
    for x0, x1 in ((sc - 1.14, oa), (ob, sc + 1.14)):                                       # pilasters + flutes
        w.mb.box(x0, x1, OFF, OFF + 0.08, FF - 0.02, ZE, WHITE, "FLR")
        for k in range(1, 4):
            x = x0 + (x1 - x0) * k / 4
            w.db.box(x - 0.012, x + 0.012, OFF + 0.08, OFF + 0.09, FF + 0.25, ZE - 0.12, WHITE, "FLR")
        w.db.box(x0 - 0.02, x1 + 0.02, OFF, OFF + 0.10, FF - 0.02, FF + 0.20, WHITE, "FTLR")     # plinth
    w.mb.box(sc - 1.20, sc + 1.20, OFF, OFF + 0.14, ZE, ZP, WHITE, "FTDLR")                 # entablature
    w.db.box(sc - 1.24, sc + 1.24, OFF, OFF + 0.17, ZP - 0.06, ZP, WHITE, "FTDLR")         # cornice lip
    # pediment over the surround (head-on: low gable, apex 13.11): white tympanum + raking cornice
    P = [(sc - 1.24, ZP), (sc + 1.24, ZP), (sc, 13.11)]
    w.mb.face([(s, OFF + 0.12, z) for s, z in P], (0, 1, 0), WHITE)
    for (s0, z0), (s1, z1) in (((sc - 1.28, ZP - 0.02), (sc, 13.13)), ((sc, 13.13), (sc + 1.28, ZP - 0.02))):
        nrm = (-(z1 - z0), 0, s1 - s0)
        w.mb.face([(s0, OFF, z0), (s1, OFF, z1), (s1, OFF + 0.17, z1), (s0, OFF + 0.17, z0)], nrm, WHITE)
        w.mb.face([(s0, OFF + 0.17, z0), (s1, OFF + 0.17, z1), (s1, OFF + 0.17, z1 - 0.10),
                   (s0, OFF + 0.17, z0 - 0.10)], (0, 1, 0), WHITE)
    # coach lantern hung in front of the frieze (head-on: black lantern at 12.1-12.45 on the door axis)
    w.db.box(sc - 0.03, sc + 0.03, OFF + 0.14, OFF + 0.30, 12.40, 12.46, DARK, "FTDLR")
    w.db.box(sc - 0.08, sc + 0.08, OFF + 0.22, OFF + 0.38, 12.08, 12.34, GLASS, "FTDLR")
    w.db.box(sc - 0.10, sc + 0.10, OFF + 0.20, OFF + 0.40, 12.34, 12.40, DARK, "FTDLR")
    w.db.box(sc - 0.09, sc + 0.09, OFF + 0.21, OFF + 0.39, 12.03, 12.08, DARK, "FTDLR")
    # house number plaque on the door (head-on: white plaque, "1021", at mid height)
    sg = MB()
    sg.box(sc - 0.11, sc + 0.11, GW + 0.02, GW + 0.035, 11.02, 11.13, WHITE, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "1021"
    ob_["cm_collide"] = 0
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    # brick band under the tympanum (head-on: a projecting course where the pediment starts)
    w.db.box(-OFF - 0.02, w.L + OFF + 0.02, OFF, OFF + 0.10, Z_EAVE - 0.14, Z_EAVE, BRICK, "FDLR")
    emit(w, "W")

    # --- pavilion side walls: one narrow window a floor (NW oblique: 2 lights wide, on both floors)
    w = Wall("Pav_N", (UW, PV1), (PU, PV1))                     # s = UW - u
    S = lambda u: UW - u
    for z in ((10.95, 12.15), (13.75, 14.80)):
        window(w, S(157.78), 0.50, *z, lites=(2, 2))
    skin(w, OFF, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "N")
    w = Wall("Pav_S", (PU, PV0), (UW, PV0))                     # s = u - PU
    S = lambda u: u - PU
    for z in ((10.95, 12.15), (13.75, 14.80)):                  # ASSUMED (mirror of the N side)
        window(w, S(157.78), 0.50, *z, lites=(2, 2))
    skin(w, -OFF, w.L - OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "S")


# ================================================================== S and N end walls (exterior chimneys from grade)
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    # 1098 view: the ground window E of the stack is bare. Review fix 3: the W-bay shutters almost touch the stack in
    # the 1098 pano, so the W bay sits at u 160.45 (was 160.0; E shutter edge 161.32 vs stack face 161.45).
    for u, sg in ((160.45, SH), (164.5, 0.0)):
        window(w, S(u), SIDE_W, *GR, shut=sg)
        window(w, S(u), SIDE_W, *UP, shut=SH)
        basement(w, S(u), 0.60, gz(u, VS - 0.4))
    s_c0, s_c1 = S(CHIM_S["u0"]), S(CHIM_S["u1"])
    skin(w, -OFF, s_c0, Z_BASE, Z_EAVE, BRICK)
    skin(w, s_c1, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    downspout(w, 0.12, gz(UW + 0.1, VS - 0.4) - 0.05, Z_EAVE - 0.05)                       # SW view: white
    downspout(w, w.L - 0.12, gz(UE - 0.1, VS - 0.4) - 0.05, Z_EAVE - 0.05)                 # 1098 view
    print("S grade W/E", round(gz(UW, VS - 0.5), 2), round(gz(UE, VS - 0.5), 2))
    emit(w, "S")


def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    # ASSUMED: mirror of the S side (all shuttered); W bay at u 160.40 so its shutter clears the N stack (u 161.35)
    for u in (164.5, 160.40):
        window(w, S(u), SIDE_W, *GR, shut=SH)
        window(w, S(u), SIDE_W, *UP, shut=SH)
        basement(w, S(u), 0.60, gz(u, VN + 0.4))
    skin(w, -OFF, S(CHIM_N["u1"]), Z_BASE, Z_EAVE, BRICK)
    skin(w, S(CHIM_N["u0"]), w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    downspout(w, 0.12, gz(UE - 0.1, VN + 0.4) - 0.05, Z_EAVE - 0.05)
    downspout(w, w.L - 0.12, gz(UW + 0.1, VN + 0.4) - 0.05, Z_EAVE - 0.05)
    emit(w, "N")


# ================================================================== main block E (back): S of the wing, over it, N of it
def facade_e_main():
    w = Wall("E_MainS", (UE, VS), (UE, WV0))                   # s = v - VS
    S = lambda v: v - VS
    zd = FF                                                     # side door under the hood (grade 9.66)
    a, b = S(159.10) - 0.45, S(159.10) + 0.45
    w.holes.append((a, b, zd, zd + 2.05, "stepped"))
    door_leaf(w, a, b, zd, zd + 2.05, leaf=WHITE)
    w.db.box(a + 0.15, b - 0.15, GW, GW + 0.01, zd + 1.20, zd + 1.90, GLASS, "F")          # ASSUMED glazed top
    w.mb.box(a, b, 0.0, OFF + 0.04, zd - 0.04, zd + 0.01, CONC, "FTLR")
    w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.03, zd - 0.02, zd + 2.13, WHITE, "FTLR")      # casing
    window(w, S(158.95), 0.90, *UP)                                                         # ASSUMED
    skin(w, -OFF, w.L - OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "E")
    # over the wing roof (hidden below the wing roof surface, which runs up to the ridge at 16.02)
    w = Wall("E_MainMid", (UE, WV0), (UE, WV1))
    skin(w, -OFF, w.L + OFF, Z_WE, Z_EAVE, BRICK)
    emit(w, "E")
    w = Wall("E_MainN", (UE, WV1), (UE, VN))                   # s = v - WV1 (patio side; ASSUMED one bay)
    S = lambda v: v - WV1
    window(w, S(168.25), 0.95, *GR)
    window(w, S(168.25), 0.95, *UP)
    skin(w, OFF, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "E")


# ================================================================== rear wing (1.5 storeys) and the addition
def facade_wing():
    # wing S (driveway court): two shuttered windows W, the double garage door E (Google 3D, massing notes)
    w = Wall("Wing_S", (UE, WV0), (WU1, WV0))                  # s = u - UE
    S = lambda u: u - UE
    for u in (167.95, 169.55):
        window(w, S(u), 0.80, 10.65, 12.00, shut=0.30)
    zg = gz(172.75, WV0 - 0.6)
    ga, gb, gt = S(170.55), S(174.95), 12.10
    w.holes.append((ga, gb, zg, gt, "stepped"))
    w.mb.rect_w(ga, gb, zg, gt, GW, 1, WHITE)
    for k in range(1, 4):                                       # sectional door joints + raised panels
        z = zg + (gt - zg) * k / 4
        w.db.box(ga, gb, GW, GW + 0.01, z - 0.015, z + 0.015, DARK, "F")
    for k in range(4):
        z0 = zg + (gt - zg) * k / 4 + 0.10
        z1 = zg + (gt - zg) * (k + 1) / 4 - 0.10
        for j in range(8):
            x0 = ga + 0.10 + (gb - ga - 0.20) * j / 8
            x1 = ga + 0.10 + (gb - ga - 0.20) * (j + 1) / 8 - 0.08
            w.db.box(x0, x1, GW, GW + 0.02, z0, z1, WHITE, "FTDLR")
    w.db.box(ga - 0.10, gb + 0.10, OFF, OFF + 0.03, gt, gt + 0.12, WHITE, "FTDLR")         # head trim
    w.db.box(ga - 0.10, ga, OFF, OFF + 0.03, zg, gt, WHITE, "FLR")
    w.db.box(gb, gb + 0.10, OFF, OFF + 0.03, zg, gt, WHITE, "FLR")
    skin(w, OFF, w.L + OFF, Z_BASE, Z_WE, BRICK)
    downspout(w, w.L - 0.12, gz(WU1 - 0.1, WV0 - 0.4) - 0.05, Z_WE - 0.05)
    print("garage grade", round(zg, 2))
    emit(w, "S")
    # wing N (patio): three small windows on the ground floor (massing notes, Google 3D N oblique)
    w = Wall("Wing_N", (WU1, WV1), (UE, WV1))                  # s = WU1 - u
    S = lambda u: WU1 - u
    for u in (173.80, 171.00, 168.20):
        window(w, S(u), 0.75, 10.95, 11.95)
    skin(w, -OFF, w.L - OFF, Z_BASE, Z_WE, BRICK)
    downspout(w, 0.12, gz(WU1 - 0.1, WV1 + 0.4) - 0.05, Z_WE - 0.05)
    emit(w, "N")
    # wing E strips either side of the addition
    w = Wall("Wing_ES", (WU1, WV0), (WU1, AV0))
    skin(w, -OFF, w.L - OFF, Z_BASE, Z_WE, BRICK)
    emit(w, "E")
    w = Wall("Wing_EN", (WU1, AV1), (WU1, WV1))
    skin(w, OFF, w.L + OFF, Z_BASE, Z_WE, BRICK)
    emit(w, "E")
    # attic window in the wing's E gable (ASSUMED: lights the half-storey room), on the massing gable cap
    w = Wall("Wing_Gable", (WING["u_e"], WV0), (WING["u_e"], WV1))
    sc = WING["v_r"] - WV0
    a, b = sc - 0.35, sc + 0.35
    w.db.rect_w(a, b, 13.60, 14.45, 0.01, 1, GLASS)
    sash66(w, a, b, 13.60, 14.45, d0=0.01)
    w.db.box(a - 0.06, b + 0.06, 0.0, 0.06, 13.52, 13.60, WHITE, "FTDLR")
    emit(w, "E")
    # S gable wall dormer: brick face on the wall line, one 6/6 sash (massing notes)
    w = Wall("Dorm_S", (DORM_S["u0"], WV0), (DORM_S["u1"], WV0))   # s = u - u0
    Ld = w.L
    zt = lambda s: DORM_S["z_e"] + (DORM_S["z_r"] - DORM_S["z_e"]) * (1 - abs(s - Ld / 2) / (Ld / 2)) - 0.03
    window(w, Ld / 2, 0.70, 13.55, 14.40, sill=False)
    z0 = Z_WE + 0.827 * (WV0 - OFF - WING["v0"]) - 0.02
    skin(w, 0.0, Ld, z0, zt, BRICK, breaks=[Ld / 2])
    w.db.box(Ld / 2 - 0.42, Ld / 2 + 0.42, GW, OFF + 0.05, 13.48, 13.56, WHITE, "FTDLR")   # white sill, 1 cm proud
    emit(w, "S")
    # N shed dormer face: a pair of windows with white trim (Google 3D N oblique)
    zr = lambda v: 39.302 - 0.0156 * 0.5 * (DORM_N["u0"] + DORM_N["u1"]) - 0.1307 * v
    w = Wall("Dorm_N", (DORM_N["u1"], DORM_N["v_face"]), (DORM_N["u0"], DORM_N["v_face"]))   # s = u1 - u
    S = lambda u: DORM_N["u1"] - u
    uc = 0.5 * (DORM_N["u0"] + DORM_N["u1"])
    z_top = zr(DORM_N["v_face"]) - 0.15
    for u in (uc + 0.52, uc - 0.52):
        window(w, S(u), 0.80, 13.92, 14.62, lites=(3, 1), sill=False)
        w.db.box(S(u) - 0.48, S(u) + 0.48, GW, OFF + 0.04, 13.87, 13.93, WHITE, "FTDLR")   # 1 cm over the reveal
    w.db.box(-0.02, w.L + 0.02, OFF, OFF + 0.03, z_top - 0.12, z_top, WHITE, "FDLR")        # white frieze board
    skin(w, 0.0, w.L, 13.65, z_top, BRICK)
    emit(w, "N")

    # one-storey addition (walls hidden by trees: ASSUMED brick with windows E, S and N)
    za_w = lambda u: za_add(u) - 0.20
    w = Wall("Add_S", (WU1, AV0), (AU1, AV0))                  # s = u - WU1
    window(w, 1.46, 0.90, 10.55, 11.95)
    skin(w, OFF, w.L + OFF, Z_BASE, lambda s: za_w(WU1 + s), BRICK)
    emit(w, "S")
    w = Wall("Add_E", (AU1, AV0), (AU1, AV1))                  # s = v - AV0
    for v in (162.60, 164.47):
        window(w, v - AV0, 0.90, 10.55, 11.95)
    skin(w, -OFF, w.L + OFF, Z_BASE, za_w(AU1), BRICK)
    downspout(w, 0.12, gz(AU1 + 0.4, AV0 + 0.1) - 0.05, za_w(AU1) - 0.02)
    emit(w, "E")
    w = Wall("Add_N", (AU1, AV1), (WU1, AV1))                  # s = AU1 - u
    window(w, AU1 - 176.9, 0.90, 10.55, 11.95)
    skin(w, -OFF, w.L - OFF, Z_BASE, lambda s: za_w(AU1 - s), BRICK)
    emit(w, "N")


facade_w()
facade_s()
facade_n()
facade_e_main()
facade_wing()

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

# ================================================================== ENTRY: brick front steps with iron rails (head-on)
U_SKIN = PU - OFF
g_st = gz(155.2, VC)
SV0, SV1 = VC - 1.30, VC + 1.30
gbox(ent, 155.95, U_SKIN, SV0, SV1, g_st - 0.30, FF - 0.03, BRICK, "SNWT")                         # landing
gbox(ent, 155.65, 155.95, SV0 + 0.05, SV1 - 0.05, g_st - 0.30, FF - 0.03 - 0.19, BRICK, "SNWT")    # risers
gbox(ent, 155.35, 155.65, SV0 + 0.10, SV1 - 0.10, g_st - 0.30, FF - 0.03 - 0.38, BRICK, "SNWT")
for v in (SV0 + 0.04, SV1 - 0.04):                                                               # black iron rails
    zt = FF - 0.03
    bar(ent_d, (156.95, v, zt), (156.95, v, zt + 0.88), 0.02, DARK)
    bar(ent_d, (155.95, v, zt), (155.95, v, zt + 0.88), 0.02, DARK)
    bar(ent_d, (155.42, v, zt - 0.38), (155.42, v, zt + 0.50), 0.02, DARK)
    bar(ent_d, (156.97, v, zt + 0.88), (155.95, v, zt + 0.88), 0.022, DARK)
    bar(ent_d, (155.95, v, zt + 0.88), (155.40, v, zt + 0.50), 0.022, DARK)
    bar(ent_d, (156.95, v, zt + 0.10), (155.95, v, zt + 0.10), 0.012, DARK)
    for k in range(1, 6):
        u = 156.95 - 1.0 * k / 6
        bar(ent_d, (u, v, zt + 0.10), (u, v, zt + 0.88), 0.008, DARK)
print("STEPS grade", round(g_st, 2), "landing", FF - 0.03)

# side door (main E wall, under the hood): brick landing + step, ASSUMED; hood brackets (white)
g_sd = gz(166.6, 159.1)
gbox(ent, UE + OFF, 166.45, 158.50, 159.70, g_sd - 0.25, FF - 0.03, BRICK, "SNET")
gbox(ent, 166.45, 166.75, 158.55, 159.65, g_sd - 0.25, (FF - 0.03 + g_sd) / 2, BRICK, "SNET")
for v in (HOOD["v0"] + 0.10, HOOD["v1"] - 0.15):
    fxyz(ent_d, [(UE + OFF, v, 12.68), (167.15, v, 12.20), (UE + OFF, v, 11.95)], (0, -1, 0), WHITE)
    fxyz(ent_d, [(UE + OFF, v + 0.05, 12.68), (167.15, v + 0.05, 12.20), (UE + OFF, v + 0.05, 11.95)], (0, 1, 0),
         WHITE)
    fxyz(ent_d, [(UE + OFF, v, 11.95), (167.15, v, 12.20), (167.15, v + 0.05, 12.20), (UE + OFF, v + 0.05, 11.95)],
         (0.3, 0, -1), WHITE)

# ================================================================== ROOFS
# chimney caps (SW and 1098 views: plain stacks with a corbelled top course and a cap; a flue / rain cap on each)
for ch in (CHIM_S, CHIM_N):
    u0, u1, v0, v1, z1 = ch["u0"], ch["u1"], ch["v0"], ch["v1"], ch["z1"]
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.36, z1 - 0.24, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.06, CONC, "SNEWT")
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    gbox(rd, uc - 0.14, uc + 0.14, vc - 0.14, vc + 0.14, z1 + 0.06, z1 + 0.22, CONC, "SNEWT")       # flue tile
    gbox(rd, uc - 0.20, uc + 0.20, vc - 0.20, vc + 0.20, z1 + 0.30, z1 + 0.33, DARK, "SNEWTD")     # rain cap
    for du in (-0.12, 0.12):
        gbox(rd, uc + du - 0.015, uc + du + 0.015, vc - 0.015, vc + 0.015, z1 + 0.22, z1 + 0.30, DARK, "SNEW")


def eave(u_e, z_e, v0, v1, sgn, m=DARK):
    """fascia at an eave edge running along v (sgn = outward u direction) and a K-style gutter"""
    a, b = sorted((u_e, u_e + sgn * 0.03))
    gbox(rd, a, b, v0, v1, z_e - 0.18, z_e + 0.02, m, "SNEWD")
    a, b = sorted((u_e + sgn * 0.03, u_e + sgn * 0.15))
    gbox(rd, a, b, v0, v1, z_e - 0.15, z_e - 0.01, m, "SNEWTD")


def eave_v(v_e, z_e, u0, u1, sgn, m=DARK):
    a, b = sorted((v_e, v_e + sgn * 0.03))
    gbox(rd, u0, u1, a, b, z_e - 0.18, z_e + 0.02, m, "SNEWD")
    a, b = sorted((v_e + sgn * 0.03, v_e + sgn * 0.15))
    gbox(rd, u0, u1, a, b, z_e - 0.15, z_e - 0.01, m, "SNEWTD")


# main hipped roof: dark boxed cornice + gutter all round (head-on: dark brown), broken by the pediment, the stacks and
# where the wing roof rises over the E eave
eave(ROOF["u0"], Z_EAVE, ROOF["v0"], PED["v0"], -1)
eave(ROOF["u0"], Z_EAVE, PED["v1"], ROOF["v1"], -1)
v_wr = (WING["z_r"] - Z_EAVE) / 0.827                         # half-width of the wing roof above the main eave
eave(ROOF["u1"], Z_EAVE, ROOF["v0"], WING["v_r"] - v_wr - 0.05, 1)
eave(ROOF["u1"], Z_EAVE, WING["v_r"] + v_wr + 0.05, ROOF["v1"], 1)
eave_v(ROOF["v0"], Z_EAVE, ROOF["u0"], CHIM_S["u0"], -1)
eave_v(ROOF["v0"], Z_EAVE, CHIM_S["u1"], ROOF["u1"], -1)
eave_v(ROOF["v1"], Z_EAVE, ROOF["u0"], CHIM_N["u0"], 1)
eave_v(ROOF["v1"], Z_EAVE, CHIM_N["u1"], ROOF["u1"], 1)
# pediment raking cornice (head-on: thin dark rake boards over the brick tympanum)
gprism(rd, [(PED["v0"] - 0.03, PED["z_rake"] + 0.02), (VC, PED["z_apex"] + 0.03), (PED["v1"] + 0.03, PED["z_rake"] + 0.02)],
       0.20, PED["u_front"] - 0.04, PED["u_front"] + 0.06, "u", DARK, DARK, DARK, DARK)
# wing: S and N eaves, E rake board
eave_v(WING["v0"], Z_WE, UE + OFF, WING["u_e"], -1)
eave_v(WING["v1"], Z_WE, UE + OFF, WING["u_e"], 1)
gprism(rd, [(WING["v0"] - 0.02, Z_WE + 0.02), (WING["v_r"], WING["z_r"] + 0.03), (WING["v1"] + 0.02, Z_WE + 0.02)],
       0.20, WING["u_e"] - 0.02, WING["u_e"] + 0.03, "u", DARK, DARK, DARK, DARK)
# S dormer rake boards (dark, like the main cornice)
uc = 0.5 * (DORM_S["u0"] + DORM_S["u1"])
gprism(rd, [(DORM_S["u0"] - 0.05, DORM_S["z_e"] + 0.02), (uc, DORM_S["z_r"] + 0.03),
            (DORM_S["u1"] + 0.05, DORM_S["z_e"] + 0.02)], 0.18, WV0 - OFF - 0.04, WV0 + 0.05, "v",
       DARK, DARK, DARK, DARK)
# arched roof vents (review fix 2; 1098 and 1020 pano zooms): a small eyebrow louvre low on each hip slope just W of
# the stack, a shingled half-cylinder hood over a recessed dark louvre. Base ~0.36 m in from the eave (z ~15.45),
# r 0.36, centred at u 160.60. Non-colliding detail; the back of the hood dies into the slope.
def roof_vent(uc, v_eave, sgn, r=0.36, t=0.05, nseg=8):
    """sgn = outward v direction of the hip (-1 S, +1 N). Hip plane z = Z_EAVE + SLOPE * (sgn * (v_eave - v))."""
    zr = lambda v: Z_EAVE + SLOPE * sgn * (v_eave - v)
    vf = v_eave - sgn * 0.36                                    # vent front plane
    zc = zr(vf) - 0.02                                          # arc centre (2 cm into the slope)
    vb = vf - sgn * ((r + 0.05) / SLOPE + 0.05)                 # back end, buried in the slope
    vl = vf - sgn * 0.06                                        # louvre plane (recessed)
    arc = lambda rr, k: (uc + rr * math.cos(math.pi * k / nseg), zc + rr * math.sin(math.pi * k / nseg))
    out = (0, sgn, 0)
    for k in range(nseg):
        (a0, z0), (a1, z1) = arc(r, k), arc(r, k + 1)
        (b0, y0), (b1, y1) = arc(r - t, k), arc(r - t, k + 1)
        nm = ((a0 + a1) / 2 - uc, 0, (z0 + z1) / 2 - zc)
        fxyz(rd, [(a0, vf, z0), (a1, vf, z1), (a1, vb, z1), (a0, vb, z0)], nm, SHINGLE)     # hood
        fxyz(rd, [(a0, vf, z0), (a1, vf, z1), (b1, vf, y1), (b0, vf, y0)], out, SHINGLE)    # front ring
        fxyz(rd, [(b0, vf, y0), (b1, vf, y1), (b1, vl, y1), (b0, vl, y0)],
             (uc - (b0 + b1) / 2, 0, zc - (y0 + y1) / 2), DARK)                              # reveal
    fxyz(rd, [(uc, vl, zc)] + [(arc(r - t, k)[0], vl, arc(r - t, k)[1]) for k in range(nseg + 1)],
         out, DARK)                                                                          # louvre face
    for k in (1, 2, 3):                                                                      # three louvre slats
        z = zc + (r - t) * k / 4.2
        hw = math.sqrt(max((r - t) ** 2 - (z - zc) ** 2, 0)) - 0.02
        gbox(rd, uc - hw, uc + hw, *sorted((vl, vl + sgn * 0.03)), z - 0.012, z + 0.012, DARK, "SNEWT")


roof_vent(160.60, ROOF["v0"], -1)
roof_vent(160.60, ROOF["v1"], 1)
# addition: white fascia + gutter on its low E edge
eave(ADD["u1"], za_add(ADD["u1"]), ADD["v0"], ADD["v1"], 1, m=WHITE)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0


# ================================================================== pediment oculus (head-on: round window, white
# surround, a cross of muntins and an inner ring; centre ~15.88, glass r 0.30, surround to r 0.45)
oc = MB()
OU, OZ, R0, R1, R2 = PED["u_front"], 15.88, 0.30, 0.45, 0.16
NSEG = 20
ring = lambda r, k: (VC + r * math.cos(2 * math.pi * k / NSEG), OZ + r * math.sin(2 * math.pi * k / NSEG))
fxyz(oc, [(OU - 0.005, *ring(R0, k)) for k in range(NSEG)], (-1, 0, 0), GLASS)
for k in range(NSEG):
    (v0, z0), (v1, z1) = ring(R0, k), ring(R0, k + 1)
    (V0, Z0), (V1, Z1) = ring(R1, k), ring(R1, k + 1)
    fxyz(oc, [(OU - 0.06, v0, z0), (OU - 0.06, v1, z1), (OU - 0.06, V1, Z1), (OU - 0.06, V0, Z0)], (-1, 0, 0), WHITE)
    fxyz(oc, [(OU - 0.06, V0, Z0), (OU - 0.06, V1, Z1), (OU, V1, Z1), (OU, V0, Z0)],
         ((V0 + V1) / 2 - VC, 0, (Z0 + Z1) / 2 - OZ), WHITE)
    fxyz(oc, [(OU - 0.06, v0, z0), (OU - 0.06, v1, z1), (OU, v1, z1), (OU, v0, z0)],
         (0, VC - (v0 + v1) / 2, OZ - (z0 + z1) / 2), WHITE)
    (a0, b0), (a1, b1) = ring(R2, k), ring(R2, k + 1)
    (c0, d0), (c1, d1) = ring(R2 + 0.035, k), ring(R2 + 0.035, k + 1)
    fxyz(oc, [(OU - 0.03, a0, b0), (OU - 0.03, a1, b1), (OU - 0.03, c1, d1), (OU - 0.03, c0, d0)], (-1, 0, 0), WHITE)
gbox(oc, OU - 0.03, OU - 0.005, VC - R0, VC + R0, OZ - 0.015, OZ + 0.015, WHITE, "WTD")
gbox(oc, OU - 0.03, OU - 0.005, VC - 0.015, VC + 0.015, OZ - R0, OZ + R0, WHITE, "WSN")
ob = bpy.data.objects.new("F_Oculus_detail", oc.mesh("F_Oculus_detail"))
coll(DETAIL).objects.link(ob)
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
