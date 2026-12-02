"""Posner Hall PASS 2: facades + roofs. Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/posner_hall.blend \
        --python blender/reference/posner_hall/src/facades.py

It first re-runs massing.py in-process (without saving) so the massing is always fresh, pushes the skinned walls of
the brick bodies in by the skin depth D (the outer wall face stays on the lidar line, w = 0), then rebuilds
POSNER_HALL_FACADE_{EAST,NORTH,WEST,SOUTH}, POSNER_HALL_ROOFS and the *_DETAIL collections and saves the .blend.

Plan numbers are in the massing grid G (TH = -15.8 deg, see massing.py). Every wall is a local frame
(s along the wall, w outward, z = world Z), walked counter-clockwise so the building is on the left.

The system (Street View: Tech St lawn Jun 2013, Tech St Nov 2024 at mid-block and at the SE corner, the north
forecourt Nov 2017; Google 3D obliques from the NE and W; see ../NOTES.md "Facades"):
  * buff brick in faint light/dark courses; a cast-stone water table at the ground-floor sills (east, north) and a
    cast-stone string course at the 2nd floor (24.45-24.85).
  * levels: ground floor 19.8 (north entrance landing, Tech St), 2nd 24.5 (about Kraus Campo grade), 3rd 28.9,
    1993 cornice 33.35-33.97, 4th floor (2000) 33.97 -> roof 37.6/38.2.
  * 2nd and 3rd floors: tall punched windows, one per ~3.05 m bay, in cast-stone surrounds, grey-painted metal
    frames (centre mullion + transom) over a grey spandrel panel; ground floor: shorter windows on the water table.
  * a dark green frieze band over the 3rd-floor heads and the 1993 trellised cornice: green steel brackets at every
    pier carrying a grille deck and an outer fascia, 1.5 m out (west, north, east; not on the SE corner block).
  * 4th floor (Design Alliance, 2000): pale grey-white panel cladding with a row of wide twin-light windows on the
    same bays and a thin projecting roof fascia.
  * north front: two end blocks with two window stacks each; a recessed centre bay with brick piers (narrow windows)
    either side of a tall arched glazed entrance; a curved fascia under the glazed 4th-floor "bridge" bay; the
    free-standing white "iconic column" at the mouth of the recess.
  * SE corner block on Tech St: plain brick to the roof, green service door at grade.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/posner_hall/src"
PARENT = "POSNER_HALL"
PFX = PARENT + "_"
MCOLL = PFX + "MASSING"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_g = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), _g)
TH = _g["TH"]
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U_W, U_WS, V_WJOG, V_S = _g["U_W"], _g["U_WS"], _g["V_WJOG"], _g["V_S"]
U_E, V_N = _g["U_E"], _g["V_N"]
U_BAY0, U_BAY1, V_RECESS, V_BAY_S, Z_BAY = _g["U_BAY0"], _g["U_BAY1"], _g["V_RECESS"], _g["V_BAY_S"], _g["Z_BAY"]
V_MID_N, V_MID_S = _g["V_MID_N"], _g["V_MID_S"]
Z_ROOF_N, Z_ROOF_M, Z_ROOF_S = _g["Z_ROOF_N"], _g["Z_ROOF_M"], _g["Z_ROOF_S"]
Z_LEDGE_BOT, Z_LEDGE_TOP, LEDGE, V_LEDGE_E_S = _g["Z_LEDGE_BOT"], _g["Z_LEDGE_TOP"], _g["LEDGE"], _g["V_LEDGE_E_S"]
SKY, ROOFBOX, MECH, Z_SCREEN, Z_MDECK, FANS = _g["SKY"], _g["ROOFBOX"], _g["MECH"], _g["Z_SCREEN"], _g["Z_MDECK"], _g["FANS"]
U_NE = U_E(V_N(401.9))
V_NE = V_N(401.9)


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ levels and the window system
D = 0.30                        # skin depth (brick and 4th-floor cladding); reveals are this deep
F1, F2, F3 = 19.8, 24.5, 28.9   # floor levels (north landing DEM 19.6 + step; string course; 3rd floor)
Z_WT0, Z_WT1 = 20.25, 20.45     # cast-stone water table = ground-floor sill line (Street View 2013)
Z_SC0, Z_SC1 = 24.45, 24.85     # cast-stone string course at the 2nd floor
Z_FR0 = 32.60                   # dark green frieze band 32.60 -> Z_LEDGE_BOT (33.35)
Z_DECK0 = 33.80                 # trellis grille deck underside (top stays Z_LEDGE_TOP = 33.97, lidar)
PITCH = 3.05                    # bay pitch target on the long walls (Street View / obliques: ~24 bays on Tech St)
WIN_W = 1.75                    # 2nd/3rd floor openings
F2_SILL, F2_HEAD = 25.05, 28.45
F3_SILL, F3_HEAD = 29.40, 32.35
F1_W, F1_HEAD = 1.30, 23.60     # ground-floor openings (east); sill on the water table or grade + 0.5
F4_W, F4_SILL, F4_HEAD = 2.55, 34.75, 36.65   # 4th-floor twin lights (narrow piers between, Street View 2024)
FASCIA_OUT, FASCIA_H = 0.45, 0.35
BRICK, STONE, GLASS = "MAT_BuffBrick", "MAT_CastStone", "MAT_Glass"
FRAME, PANEL, GREEN, METAL = "MAT_MullionSilver", "MAT_WhitePanel", "MAT_CorniceGreen", "MAT_MetalPanel"


# ------------------------------------------------------------------ DEM (bilinear)
_ref = json.load(open(ROOT / "blender/reference/posner_hall/ref.json"))
_dem = _ref["dem"]
NX, NY, X0, Y0, CELL = _dem["nx"], _dem["ny"], _dem["x0"], _dem["y0"], _dem["cell"]


def gz(x, y):
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = max(0, min(NX - 2, int(math.floor(fx)))), max(0, min(NY - 2, int(math.floor(fy))))
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = _dem["z"]
    a = z[j0 * NX + i0] * (1 - tx) + z[j0 * NX + i0 + 1] * tx
    b = z[(j0 + 1) * NX + i0] * (1 - tx) + z[(j0 + 1) * NX + i0 + 1] * tx
    return a * (1 - ty) + b * ty


def guv(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ materials (names/colours shared with other heroes)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat(BRICK, (0.79, 0.71, 0.58), 0.85)                 # buff brick (Street View 2013/2024, Tech St)
mat(STONE, (0.80, 0.77, 0.69), 0.8)                  # cast-stone surrounds, courses, plaque, the column
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat(FRAME, (0.62, 0.64, 0.66), 0.4, 0.4)             # grey-painted metal window frames and spandrel panels
mat(PANEL, (0.86, 0.85, 0.81), 0.5, 0.1)             # 2000 4th-floor cladding, roof boxes, fascias
mat(GREEN, (0.20, 0.34, 0.28), 0.5, 0.3)             # 1993 trellis cornice, frieze, service door
mat(METAL, (0.70, 0.71, 0.71), 0.4, 0.6)             # mechanical screen, AHU, fans, ducts (massing)
for n in ("MAT_RoofMembrane", "MAT_SkylightGlass"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder (wall-local (s, w, z))
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def cyl(s, u, w, r, z0, z1, m, seg=12, caps=False):
        P = [(u + r * math.cos(2 * math.pi * (i + 0.5) / seg), w + r * math.sin(2 * math.pi * (i + 0.5) / seg))
             for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            ang = 2 * math.pi * (i + 1) / seg
            s.face([(P[i][0], P[i][1], z0), (P[j][0], P[j][1], z0), (P[j][0], P[j][1], z1), (P[i][0], P[i][1], z1)],
                   (math.cos(ang), math.sin(ang), 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)
            s.face([(p[0], p[1], z0) for p in P], (0, 0, -1), m)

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
        box_uv(me)
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


ARCN = 12


def arc_pts(um, zs, r, a0, a1, n):
    return [(um + r * math.cos(a0 + (a1 - a0) * i / n), zs + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def skin(mb, ua, ub, z0, z1, holes, d=D, m=BRICK, top_cap=None, end_caps=(True, True)):
    """Wall skin, outer face w=0, d thick, with holes (u0, u1, za, zb, opts); opts: arch (zb = crown), sill, jamb, head."""
    H = []
    for h in holes:
        o = dict(h[4]) if len(h) > 4 else {}
        if h[0] < ub - 1e-4 and h[1] > ua + 1e-4 and h[3] > z0 and h[2] < z1:
            # a hole straddling the segment end (roof-band cut) is clipped; no jamb on the clipped side
            o["clip0"], o["clip1"] = h[0] < ua - 1e-4, h[1] > ub + 1e-4
            H.append((max(h[0], ua), min(h[1], ub), max(h[2], z0), min(h[3], z1), o))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb, o) in H:
        jm = o.get("jamb", m)
        arch = o.get("arch", False)
        r = (b - a) / 2
        zsp = zb - r if arch else zb
        if not o.get("clip0"):
            mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), jm)
        if not o.get("clip1"):
            mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), jm)
        if o.get("sill", STONE):
            mb.rect_z(a, b, 0, -d, za, 1, o.get("sill", STONE))
        if not arch:
            mb.rect_z(a, b, 0, -d, zb, -1, o.get("head", m))
        else:
            um = (a + b) / 2
            P = arc_pts(um, zsp, r, math.pi, 0, ARCN)
            half = ARCN // 2
            for i in range(half):
                mb.face([(a, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(half, ARCN):
                mb.face([(b, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(ARCN):
                p, q = P[i], P[i + 1]
                mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])],
                        (um - mu, 0, zsp - mz), jm)
    mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap or m)
    for k, (uu, sgn) in enumerate(((ua, -1), (ub, 1))):
        if not end_caps[k]:
            continue
        gaps = sorted((h[2], h[3]) for h in H if h[4].get("clip0" if k == 0 else "clip1"))
        zc = z0
        for ga, gb in gaps + [(z1, z1)]:
            if ga - zc > 1e-4:
                mb.face([(uu, 0, zc), (uu, -d, zc), (uu, -d, ga), (uu, 0, ga)], (sgn, 0, 0), m)
            zc = max(zc, gb)


# ------------------------------------------------------------------ walls (G-frame segments, counter-clockwise)
class Wall:
    def __init__(s, name, p0, p1, key):
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.name, s.key, s.p0, s.p1 = name, key, p0, p1
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))               # outward (building on the left)
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.tg = ((p1[0] - p0[0]) / s.L, (p1[1] - p0[1]) / s.L)   # G-frame unit tangent
        s.mb, s.trim, s.det = MB(), MB(), MB()
        s.holes = []
        s.zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.2, 0)
            s.zz.append(gz(p.x, p.y))
        s.zmin = min(s.zz)

    def s_at_v(s, v):
        """s of the point on this wall with G v-coordinate v (E/W walls)."""
        return (v - s.p0[1]) / s.tg[1]

    def s_at_u(s, u):
        return (u - s.p0[0]) / s.tg[0]

    def grade(s, a):
        return s.zz[min(max(int(a), 0), len(s.zz) - 1)]


COLLS = {}


def coll(key):
    name = PFX + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and c.name != MCOLL:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith("SIGN_") and not o.users_collection:
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


MODS = {}


def place(name, me, wall_M, u, z, key, count=1, pitch=0.0, collide=False):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = wall_M @ Matrix.Translation(V(u, 0, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if not collide:
        ob["cm_collide"] = 0
    return ob


def runs_of(us):
    runs, cur = [], [us[0]]
    for u in us[1:]:
        if len(cur) == 1 or abs((u - cur[-1]) - (cur[1] - cur[0])) < 1e-3:
            cur.append(u)
        else:
            runs.append(cur)
            cur = [u]
    runs.append(cur)
    return runs


def strip(mb, u0, u1, z0, z1, wb, wf, m):
    mb.box(u0, u1, wb, wf, z0, z1, m, "FTDLR")


# ------------------------------------------------------------------ window modules (hole-local: s 0..Wd, z 0..H, w 0 = wall face)
def win_upper(Wd, H, spand, transom):
    """2nd/3rd floor: grey frame with a centre mullion and a transom, grey spandrel panel at the foot, cast-stone
    surround (jambs, head, projecting sill) standing proud of the brick."""
    key = f"WU_{Wd:.2f}x{H:.2f}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    gw, fw = -0.20, 0.07
    wf = gw + 0.07
    mb.rect_w(0.02, Wd - 0.02, spand, H, gw, 1, GLASS)
    mb.box(0.02, Wd - 0.02, gw - 0.02, gw + 0.03, 0, spand, FRAME, "FT")                       # spandrel panel
    strip(mb, 0.02, fw, spand, H, gw, wf, FRAME)
    strip(mb, Wd - fw, Wd - 0.02, spand, H, gw, wf, FRAME)
    strip(mb, 0.02, Wd - 0.02, H - fw, H, gw, wf, FRAME)
    strip(mb, 0.02, Wd - 0.02, spand, spand + fw, gw, wf, FRAME)
    strip(mb, Wd / 2 - 0.035, Wd / 2 + 0.035, spand + fw, H - fw, gw, wf, FRAME)
    strip(mb, fw, Wd - fw, transom - 0.035, transom + 0.035, gw, wf, FRAME)
    sw, sp = 0.20, 0.05                                                                         # surround
    mb.box(-sw, 0, 0, sp, -0.02, H + sw, STONE, "FTLR")
    mb.box(Wd, Wd + sw, 0, sp, -0.02, H + sw, STONE, "FTLR")
    mb.box(0, Wd, 0, sp, H, H + sw, STONE, "FTD")
    mb.box(-sw - 0.06, Wd + sw + 0.06, 0, 0.10, -0.14, -0.02, STONE, "FTDLR")                  # sill
    me = mb.mesh(key)
    MODS[key] = me
    return me


def win_simple(Wd, H, cols=2, transom=None, gw=-0.18, frame=FRAME, sill=True, tag=""):
    """Ground-floor / 4th-floor / pier windows: frame, mullions, optional transom, optional stone sill."""
    key = f"WS{tag}_{Wd:.2f}x{H:.2f}_{cols}_{transom}_{frame[4:9]}_{sill}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    fw = 0.06
    wf = gw + 0.06
    mb.rect_w(0.02, Wd - 0.02, 0, H, gw, 1, GLASS)
    strip(mb, 0.02, fw, 0, H, gw, wf, frame)
    strip(mb, Wd - fw, Wd - 0.02, 0, H, gw, wf, frame)
    strip(mb, 0.02, Wd - 0.02, H - fw, H, gw, wf, frame)
    strip(mb, 0.02, Wd - 0.02, 0, fw, gw, wf, frame)
    for i in range(1, cols):
        u = Wd * i / cols
        strip(mb, u - 0.03, u + 0.03, fw, H - fw, gw, wf, frame)
    if transom:
        strip(mb, fw, Wd - fw, transom - 0.03, transom + 0.03, gw, wf, frame)
    if sill:
        mb.box(-0.08, Wd + 0.08, 0, 0.08, -0.12, 0.0, STONE, "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def win_row(wall, tag, cs, Wd, sill, head, mod, key, holes=None, hole_opts=None):
    """Holes at centres cs + arrayed window objects (one per evenly spaced run)."""
    holes = wall.holes if holes is None else holes
    cs = sorted(cs)
    for c in cs:
        holes.append((c - Wd / 2, c + Wd / 2, sill, head, dict(hole_opts or {})))
    for k, run in enumerate(runs_of(cs)):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"F_{wall.name}_{tag}_{k}", mod, wall.M, run[0] - Wd / 2, sill, key, len(run), pitch)


def bays(a, b, pitch=PITCH):
    n = max(1, round((b - a) / pitch))
    p = (b - a) / n
    return [a + p * (i + 0.5) for i in range(n)], p


# ------------------------------------------------------------------ massing edits
def lines_g():
    """Brick wall lines in G (counter-clockwise), each (A, B); outward = right of A->B."""
    return {
        "E": ((U_E(V_S), V_S), (U_NE, V_NE)),
        "N_E": ((U_NE, V_NE), (U_BAY1, V_N(U_BAY1))),
        "RET_E": ((U_BAY1, V_N(U_BAY1)), (U_BAY1, V_RECESS)),
        "BACK": ((U_BAY1, V_RECESS), (U_BAY0, V_RECESS)),
        "RET_W": ((U_BAY0, V_RECESS), (U_BAY0, V_N(U_BAY0))),
        "N_W": ((U_BAY0, V_N(U_BAY0)), (U_W, V_N(U_W))),
        "W_N": ((U_W, V_N(U_W)), (U_W, V_WJOG)),
        "JOG": ((U_W, V_WJOG), (U_WS, V_WJOG)),
        "W_S": ((U_WS, V_WJOG), (U_WS, V_S)),
        "S": ((U_WS, V_S), (U_E(V_S), V_S)),
    }


def inset_obj(name, lines, d):
    """Offset every vertex lying on one or two of the given wall lines inward by d (corner = offset-line meet)."""
    o = bpy.data.objects.get(name)
    if o is None:
        return
    segs = []
    for (A, B) in lines:
        L = math.hypot(B[0] - A[0], B[1] - A[1])
        t = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
        n = (t[1], -t[0])
        segs.append((A, t, n, L))
    for vx in o.data.vertices:
        u, v = G(vx.co.x, vx.co.y)
        on = []
        for (A, t, n, L) in segs:
            du, dv = u - A[0], v - A[1]
            dist = du * n[0] + dv * n[1]
            a = du * t[0] + dv * t[1]
            if abs(dist) < 0.03 and -0.05 <= a <= L + 0.05:
                if all(abs(n[0] * m[0] + n[1] * m[1]) < 0.9999 for (_, m, _) in on):
                    on.append((A, n, dist))
        if not on:
            continue
        if len(on) == 1:
            (A, n, dist) = on[0]
            u, v = u - (dist + d) * n[0], v - (dist + d) * n[1]
        else:
            (A1, n1, _), (A2, n2, _) = on[:2]
            # solve (Q - A1).n1 = -d, (Q - A2).n2 = -d
            c1 = A1[0] * n1[0] + A1[1] * n1[1] - d
            c2 = A2[0] * n2[0] + A2[1] * n2[1] - d
            det = n1[0] * n2[1] - n1[1] * n2[0]
            u = (c1 * n2[1] - c2 * n1[1]) / det
            v = (n1[0] * c2 - n2[0] * c1) / det
        vx.co.x, vx.co.y = W(u, v)
    o.data.update()


def set_wall_mat(name, m):
    o = bpy.data.objects.get(name)
    if o is not None and o.data.materials:
        o.data.materials[0] = bpy.data.materials[m]


def massing_edits():
    L = lines_g()
    for n in ("M_BodyN", "M_BodyM", "M_BodyS"):
        inset_obj(n, list(L.values()), D)
    # the glazed 4th-floor bridge bay over the entrance: curtain wall 0.25 behind the wall line
    inset_obj("M_NorthBay", [((U_BAY1, V_N(U_BAY1)), (U_BAY0, V_N(U_BAY0)))], 0.25)
    set_wall_mat("M_NorthBay", PANEL)
    # 1993 trellis: a thin grille deck (plan and top unchanged, so is the lidar fit) carried by brackets below
    for n in ("M_CorniceW", "M_CorniceNW", "M_CorniceNE", "M_CorniceE"):
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        for vx in o.data.vertices:
            if abs(vx.co.z - Z_LEDGE_BOT) < 0.01:
                vx.co.z = Z_DECK0
        o.data.update()
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials[GREEN])
    # light roof boxes (obliques: white / pale grey)
    for n in ("M_RoofBox", "M_SouthBox", "M_RoofStrip"):
        set_wall_mat(n, PANEL)
    # mechanical screen: Google 3D shows a light silver open frame; the 0.6-metallic MAT_MetalPanel renders near
    # black from most angles (review), so the screen ring and its louvres take the light panel finish
    for n in ("M_MechScreenN", "M_MechScreenS", "M_MechScreenE", "M_MechScreenW"):
        o = bpy.data.objects.get(n)
        if o is not None:
            o.data.materials.clear()
            o.data.materials.append(bpy.data.materials[PANEL])


clear_colls()
massing_edits()
COUNT = {}

# ------------------------------------------------------------------ walls
LG = lines_g()
WALLS = {
    "E": Wall("E", *LG["E"], "FACADE_EAST"),
    "N_E": Wall("N_E", *LG["N_E"], "FACADE_NORTH"),
    "RET_E": Wall("RET_E", *LG["RET_E"], "FACADE_NORTH"),
    "BACK": Wall("BACK", *LG["BACK"], "FACADE_NORTH"),
    "RET_W": Wall("RET_W", *LG["RET_W"], "FACADE_NORTH"),
    "N_W": Wall("N_W", *LG["N_W"], "FACADE_NORTH"),
    "W_N": Wall("W_N", *LG["W_N"], "FACADE_WEST"),
    "JOG": Wall("JOG", *LG["JOG"], "FACADE_WEST"),
    "W_S": Wall("W_S", *LG["W_S"], "FACADE_WEST"),
    "S": Wall("S", *LG["S"], "FACADE_SOUTH"),
}
WIN_KEY = "WINDOW_DETAIL"
COR_KEY = "CORNICE_DETAIL"


def roof_at_v(v):
    return Z_ROOF_N if v > V_MID_N else Z_ROOF_M if v > V_MID_S else Z_ROOF_S


def upper_skin(w, a, b, holes, top_fn, ends=(True, True), fascia_ends=(True, True), m=PANEL):
    """4th-floor cladding from the cornice up to the roof, split where the roof band changes; roof fascia on top."""
    cuts = [a, b]
    if abs(w.tg[1]) > 0.5:                       # E/W walls cross the roof bands
        for vb in (V_MID_N, V_MID_S):
            s = w.s_at_v(vb)
            if a + 0.01 < s < b - 0.01:
                cuts.append(s)
    cuts = sorted(cuts)
    for i, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
        zt = top_fn((s0 + s1) / 2)
        skin(w.mb, s0, s1, Z_LEDGE_BOT, zt, holes, m=m, top_cap=PANEL,
             end_caps=(ends[0] if i == 0 else True, ends[1] if i == len(cuts) - 2 else True))
        e0 = FASCIA_OUT if (i == 0 and fascia_ends[0]) else 0.0
        e1 = FASCIA_OUT if (i == len(cuts) - 2 and fascia_ends[1]) else 0.0
        w.trim.box(s0 - e0, s1 + e1, -D, FASCIA_OUT, zt - FASCIA_H, zt + 0.05, PANEL, "FTDLR")


def top_v(w):
    """roof height along an E/W wall as a function of s."""
    return lambda s: roof_at_v(w.p0[1] + w.tg[1] * s)


def courses(w, a, b, water=True, string=True, frieze=True):
    if water:
        w.trim.box(a, b, 0, 0.06, Z_WT0, Z_WT1, STONE, "FTD")
    if string:
        w.trim.box(a, b, 0, 0.07, Z_SC0, Z_SC1, STONE, "FTDLR")
    if frieze:
        w.trim.box(a, b, 0, 0.04, Z_FR0, Z_LEDGE_BOT, GREEN, "FTDLR")


def trellis(w, a, b, piers):
    """Brackets at the piers under the grille deck, an outer fascia and cross ribs under the deck (no collision)."""
    det = w.det
    for s in piers:
        s0, s1 = s - 0.06, s + 0.06
        for side, ss in ((-1, s0), (1, s1)):
            det.face([(ss, 0, Z_FR0 - 0.3), (ss, 0, Z_DECK0), (ss, LEDGE - 0.05, Z_DECK0)], (side, 0, 0), GREEN)
        L = math.hypot(LEDGE - 0.05, Z_DECK0 - Z_FR0 + 0.3)
        det.face([(s0, 0, Z_FR0 - 0.3), (s1, 0, Z_FR0 - 0.3), (s1, LEDGE - 0.05, Z_DECK0), (s0, LEDGE - 0.05, Z_DECK0)],
                 (0, Z_DECK0 - Z_FR0 + 0.3, -(LEDGE - 0.05)), GREEN)
    det.box(a, b, LEDGE - 0.16, LEDGE + 0.01, Z_DECK0 - 0.22, Z_LEDGE_TOP + 0.03, GREEN, "FBTDLR")
    s = a + 0.3
    n = 0
    while s < b - 0.2:
        det.box(s - 0.025, s + 0.025, 0.02, LEDGE - 0.16, Z_DECK0 - 0.09, Z_DECK0, GREEN, "FDLR")
        s += 0.6
        n += 1
    return n


def plain_lower(w, a, b, z1=Z_LEDGE_BOT, holes=None, ends=(True, True)):
    skin(w.mb, a, b, w.zmin - 0.6, z1, holes or [], m=BRICK, end_caps=ends)


# ================================================================== EAST (Tech St)
w = WALLS["E"]
s_cb = w.s_at_v(V_LEDGE_E_S)                     # SE corner block: plain brick to the roof, no trellis
cs, pE = bays(s_cb, w.L)
piers = [s_cb + pE * k for k in range(len(cs) + 1)]
# Ground floor (review fix): Street View (Tech St Jun 2013, Nov 2024) shows windows only north of about G v -323;
# south of that the wall is blank banded brick with one narrow window and one flush door. The north-part windows
# are narrow (~1.05 m); the last one before the blank stretch (abeam of the lawn) is a wide twin light.
V_F1_END = -323.0
F1E_W, F1E_WIDE = 1.05, 1.75
v_of = lambda s: w.p0[1] + w.tg[1] * s           # noqa: E731
cs1 = [c for c in cs if v_of(c) > V_F1_END]
c_wide = min(cs1, key=v_of)
f1 = {}
for c in cs1:
    if c == c_wide:
        continue
    sill = max(Z_WT1, round(w.grade(c) + 0.5, 1))
    f1.setdefault(sill, []).append(c)
for sill, cc in f1.items():
    win_row(w, f"F1_{sill:.1f}", cc, F1E_W, sill, F1_HEAD,
            win_simple(F1E_W, F1_HEAD - sill, 1, F1_HEAD - sill - 0.55), WIN_KEY)
sill = max(Z_WT1, round(w.grade(c_wide) + 0.5, 1))
win_row(w, "F1W", [c_wide], F1E_WIDE, sill, F1_HEAD, win_simple(F1E_WIDE, F1_HEAD - sill, 2, F1_HEAD - sill - 0.55),
        WIN_KEY)
# blank stretch: the narrow window and the door sit on the nearest bay centres to v -327 / -331
south = [c for c in cs if v_of(c) <= V_F1_END]
c_nw = min(south, key=lambda c: abs(v_of(c) + 327.0))
c_dr = min([c for c in south if c != c_nw], key=lambda c: abs(v_of(c) + 331.0))
NW_W, NW_TOP = 0.9, Z_WT1 + 3.0
win_row(w, "F1N", [c_nw], NW_W, Z_WT1, NW_TOP, win_simple(NW_W, NW_TOP - Z_WT1, 1, NW_TOP - Z_WT1 - 0.55), WIN_KEY)
gdr = w.grade(c_dr)
DOOR2 = (c_dr - 0.5, c_dr + 0.5, gdr, gdr + 2.3, {"sill": None})
w.holes.append(DOOR2)
w.det.box(DOOR2[0], DOOR2[1], -0.17, -0.11, DOOR2[2], DOOR2[3], GREEN, "F")                       # flush leaf
for (a0, a1) in ((DOOR2[0], DOOR2[0] + 0.06), (DOOR2[1] - 0.06, DOOR2[1])):                       # frame
    w.det.box(a0, a1, -0.17, -0.08, DOOR2[2], DOOR2[3], FRAME, "FLR")
w.det.box(DOOR2[0], DOOR2[1], -0.17, -0.08, DOOR2[3] - 0.06, DOOR2[3], FRAME, "FD")
COUNT["E_F1"] = {"windows": len(cs1) + 1, "wide_v": round(v_of(c_wide), 2), "narrow_v": round(v_of(c_nw), 2),
                 "door_v": round(v_of(c_dr), 2), "door_grade": round(gdr, 2), "blank_bays": len(south)}
win_row(w, "F2", cs, WIN_W, F2_SILL, F2_HEAD, win_upper(WIN_W, F2_HEAD - F2_SILL, 0.62, F2_HEAD - F2_SILL - 0.75), WIN_KEY)
win_row(w, "F3", cs, WIN_W, F3_SILL, F3_HEAD, win_upper(WIN_W, F3_HEAD - F3_SILL, 0.55, F3_HEAD - F3_SILL - 0.70), WIN_KEY)
up_holes = []
win_row(w, "F4", cs, F4_W, F4_SILL, F4_HEAD, win_simple(F4_W, F4_HEAD - F4_SILL, 2, None, -0.15, PANEL, False, "4"),
        WIN_KEY, holes=up_holes, hole_opts={"sill": PANEL, "jamb": PANEL, "head": PANEL})
plain_lower(w, s_cb, w.L, holes=w.holes, ends=(False, False))
upper_skin(w, s_cb, w.L, up_holes, top_v(w), ends=(False, False), fascia_ends=(False, True))
# SE corner block (brick to the roof, light coping) with the green service door at grade
gd = w.grade(s_cb / 2)
door = (s_cb / 2 - 0.55, s_cb / 2 + 0.55, gd, gd + 2.3, {"sill": None})
skin(w.mb, 0, s_cb, w.zmin - 0.6, Z_ROOF_S, [door], m=BRICK, top_cap=PANEL, end_caps=(False, False))
w.trim.box(-0.05, s_cb + 0.05, -D, 0.12, Z_ROOF_S - 0.2, Z_ROOF_S + 0.08, PANEL, "FTDLR")
w.trim.box(door[0], door[1], -0.16, -0.10, door[2], door[3], GREEN, "F")
w.trim.box(door[0] - 0.08, door[1] + 0.08, 0, 0.04, door[3], door[3] + 0.12, STONE, "FTDLR")
wt = 0.0                                          # water table, broken at the two doors when they cross it
for (da, db) in sorted((d[0], d[1]) for d in (door, DOOR2) if d[2] < Z_WT1):
    w.trim.box(wt, da - 0.08, 0, 0.06, Z_WT0, Z_WT1, STONE, "FTDLR" if wt > 0 else "FTDR")
    wt = db + 0.08
w.trim.box(wt, w.L, 0, 0.06, Z_WT0, Z_WT1, STONE, "FTDL" if wt > 0 else "FTD")
courses(w, s_cb, w.L, water=False)
COUNT["E_trellis_ribs"] = trellis(w, s_cb, w.L + LEDGE, piers)
COUNT["E"] = {"bays": len(cs), "pitch": round(pE, 3), "L": round(w.L, 2)}

# ================================================================== NORTH end blocks
for nm in ("N_E", "N_W"):
    w = WALLS[nm]
    mid = w.L / 2
    cs = [mid - 1.6, mid + 1.6]
    win_row(w, "F1", cs, WIN_W, 21.9, F1_HEAD, win_simple(WIN_W, F1_HEAD - 21.9, 2, None), WIN_KEY)   # review: as wide as the upper floors
    win_row(w, "F2", cs, WIN_W, F2_SILL, F2_HEAD, win_upper(WIN_W, F2_HEAD - F2_SILL, 0.62, F2_HEAD - F2_SILL - 0.75), WIN_KEY)
    win_row(w, "F3", cs, WIN_W, F3_SILL, F3_HEAD, win_upper(WIN_W, F3_HEAD - F3_SILL, 0.55, F3_HEAD - F3_SILL - 0.70), WIN_KEY)
    up_holes = []
    win_row(w, "F4", cs, F4_W, F4_SILL, F4_HEAD, win_simple(F4_W, F4_HEAD - F4_SILL, 2, None, -0.15, PANEL, False, "4"),
            WIN_KEY, holes=up_holes, hole_opts={"sill": PANEL, "jamb": PANEL, "head": PANEL})
    # N_E runs east->west: the NE corner is at s=0; N_W runs from the bay to the NW corner (s=L)
    corner_at0 = nm == "N_E"
    plain_lower(w, 0, w.L, holes=w.holes, ends=(False, False))
    upper_skin(w, 0, w.L, up_holes, lambda s: Z_ROOF_N, ends=(not corner_at0, corner_at0),
               fascia_ends=(corner_at0, not corner_at0))
    courses(w, 0, w.L)
    a, b = (-LEDGE, w.L) if corner_at0 else (0, w.L + LEDGE)
    trellis(w, a, b, [0.4, mid, w.L - 0.4] + ([mid - 3.2, mid + 3.2]))
    if nm == "N_E":
        # stone plaque by the NE corner, east of the ground-floor windows (Street View Nov 2017, left in the view
        # from the forecourt)
        pl = MB()
        pl.box(0.85, 2.35, 0, 0.06, 22.0, 22.9, STONE, "FTDLR")
        ob = emit("SIGN_1", pl, w.M, "FACADE_NORTH", collide=False)
        ob["text"] = "(stone plaque by the NE corner of the north front; wording not legible in Street View Nov 2017)"

# ================================================================== NORTH centre bay: recess, piers, entrance, column
Z_RB = 19.3
for nm in ("RET_E", "RET_W"):
    w = WALLS[nm]
    # RET_E starts and RET_W ends on the end-block wall line: that cap would duplicate the end-block skin (review)
    skin(w.mb, 0, w.L, Z_RB, Z_LEDGE_BOT, [], m=BRICK, end_caps=(nm != "RET_E", nm != "RET_W"))
w = WALLS["BACK"]                                 # runs east -> west, s 0..7.8
mid = w.L / 2
ARCH_W, ARCH_CROWN = 2.6, 26.0
w.holes.append((mid - ARCH_W / 2, mid + ARCH_W / 2, F1, ARCH_CROWN, {"arch": True, "sill": STONE}))
win_row(w, "F3", [mid], 1.0, 28.6, 29.8, win_simple(1.0, 1.2, 1, None), WIN_KEY)
skin(w.mb, 0, w.L, Z_RB, Z_LEDGE_BOT, w.holes, m=BRICK)
# arched entrance: glazed arch, door pair to 2.45 m, transom, mullions (the frame follows the arch)
mb = MB()
r = ARCH_W / 2
zsp = ARCH_CROWN - r
a0, gw = mid - r, -0.22
mb.rect_w(a0 + 0.02, a0 + ARCH_W - 0.02, F1, zsp, gw, 1, GLASS)
P = arc_pts(mid, zsp, r - 0.02, math.pi, 0, ARCN)
mb.face([(mid, gw, zsp)] + [(p[0], gw, p[1]) for p in P], (0, 1, 0), GLASS)
for (x0, x1) in ((a0, a0 + 0.08), (a0 + ARCH_W - 0.08, a0 + ARCH_W), (mid - 0.04, mid + 0.04)):
    strip(mb, x0, x1, F1, zsp, gw, gw + 0.08, FRAME)
for zt in (F1 + 2.45, zsp - 0.04):
    strip(mb, a0, a0 + ARCH_W, zt - 0.04, zt + 0.04, gw, gw + 0.08, FRAME)
P2 = arc_pts(mid, zsp, r - 0.1, math.pi, 0, ARCN)
for i in range(ARCN):
    p, q, p2, q2 = P[i], P[i + 1], P2[i], P2[i + 1]
    mb.face([(p[0], gw + 0.08, p[1]), (q[0], gw + 0.08, q[1]), (q2[0], gw + 0.08, q2[1]), (p2[0], gw + 0.08, p2[1])],
            (0, 1, 0), FRAME)
mb.box(a0 - 0.1, a0 + ARCH_W + 0.1, 0, 0.06, F1 - 0.05, F1 + 0.02, STONE, "FT")
emit("F_BACK_Entrance", mb, w.M, WIN_KEY, collide=False)
# stone archivolt round the entrance arch
mb = MB()
P1 = arc_pts(mid, zsp, r, math.pi, 0, ARCN)
P2 = arc_pts(mid, zsp, r + 0.25, math.pi, 0, ARCN)
for i in range(ARCN):
    mb.face([(P1[i][0], 0.05, P1[i][1]), (P1[i + 1][0], 0.05, P1[i + 1][1]), (P2[i + 1][0], 0.05, P2[i + 1][1]),
             (P2[i][0], 0.05, P2[i][1])], (0, 1, 0), STONE)
    mb.face([(P2[i][0], 0, P2[i][1]), (P2[i + 1][0], 0, P2[i + 1][1]), (P2[i + 1][0], 0.05, P2[i + 1][1]),
             (P2[i][0], 0.05, P2[i][1])], (P2[i][0] - mid, 0, P2[i][1] - zsp), STONE)
for x in (a0 - 0.25, a0 + ARCH_W):
    mb.box(x, x + 0.25, 0, 0.05, F1, zsp, STONE, "FLR")
w.trim.v, w.trim.f, w.trim.m, w.trim.mats = mb.v, mb.f, mb.m, mb.mats

# brick piers either side of the entrance, their north faces 1.3 m behind the wall line, narrow windows
PIER_W, PIER_BACK = 1.5, 1.3
for side in ("W", "E"):
    if side == "W":
        u0, u1 = U_BAY0, U_BAY0 + PIER_W
    else:
        u0, u1 = U_BAY1 - PIER_W, U_BAY1
    vf = V_N((u0 + u1) / 2) - PIER_BACK
    pw = Wall(f"PIER_{side}", (u1, vf), (u0, vf), "FACADE_NORTH")
    pm = pw.L / 2
    for tag, z0, z1 in (("F1", 21.6, 23.8), ("F2", 25.3, 28.2), ("F3", 29.6, 32.2)):
        win_row(pw, tag, [pm], 0.6, z0, z1, win_simple(0.6, z1 - z0, 1, None, -0.12), WIN_KEY)
    skin(pw.mb, 0, pw.L, Z_RB, Z_LEDGE_BOT, pw.holes, d=0.2, m=BRICK, end_caps=(side == "W", side == "E"))
    # pier body behind its skin (side face toward the entrance; back against the recess wall)
    body = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
    ua, ub = (u1 - 0.0, u1) if False else (u0, u1)
    vb0, vb1 = V_RECESS, vf - 0.2
    inner_u = u1 if side == "W" else u0
    body.face([(inner_u, vb0, Z_RB), (inner_u, vb1, Z_RB), (inner_u, vb1, Z_LEDGE_BOT), (inner_u, vb0, Z_LEDGE_BOT)],
              (1 if side == "W" else -1, 0, 0), BRICK)
    body.face([(u0, vb0, Z_LEDGE_BOT), (u1, vb0, Z_LEDGE_BOT), (u1, vb1, Z_LEDGE_BOT), (u0, vb1, Z_LEDGE_BOT)],
              (0, 0, 1), BRICK)
    emit(f"F_PIER_{side}_Body", body, Matrix.Identity(4), "FACADE_NORTH")
    emit(f"F_PIER_{side}_Skin", pw.mb, pw.M, "FACADE_NORTH")

# recess floor: a paved landing flush with the ground floor
mb = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
mb.box(U_BAY0, U_BAY1, V_RECESS - 0.02, V_N((U_BAY0 + U_BAY1) / 2) + 0.4, F1 - 0.6, F1, STONE, "FTLRB")
emit("F_NORTH_Landing", mb, Matrix.Identity(4), "FACADE_NORTH")

# curved fascia under the glazed bridge bay, from end block to end block, lowest where the column meets it
w = WALLS["N_W"]                                  # use a frame along the bay: s from U_BAY1 (east) to U_BAY0
bayw = Wall("BAY", (U_BAY1, V_N(U_BAY1)), (U_BAY0, V_N(U_BAY0)), "FACADE_NORTH")
fm = MB()
NS = 16
zc = 32.05
pts = []
for i in range(NS + 1):
    s = bayw.L * i / NS
    x = 2 * s / bayw.L - 1
    pts.append((s, Z_LEDGE_BOT - 0.35 - (Z_LEDGE_BOT - 0.35 - zc) * (1 - x * x)))
for wv, sgn in ((0.05, 1), (-0.35, -1)):
    for i in range(NS):
        (sa, za), (sb, zb) = pts[i], pts[i + 1]
        fm.face([(sa, wv, za), (sb, wv, zb), (sb, wv, Z_LEDGE_BOT), (sa, wv, Z_LEDGE_BOT)], (0, sgn, 0), GREEN)
for i in range(NS):
    (sa, za), (sb, zb) = pts[i], pts[i + 1]
    fm.face([(sa, 0.05, za), (sb, 0.05, zb), (sb, -0.35, zb), (sa, -0.35, za)], (0, 0, -1), GREEN)
fm.box(0, bayw.L, -2.0, -0.35, Z_LEDGE_BOT - 0.12, Z_LEDGE_BOT, GREEN, "D")      # soffit under the bay
emit("F_NORTH_BayFascia", fm, bayw.M, "FACADE_NORTH")

# glazed 4th-floor bridge bay (curtain wall at w -0.25 .. dark top band)
cw = MB()
gwc = -0.20
cw.box(0, bayw.L, -0.25, 0.02, Z_LEDGE_BOT, 34.0, FRAME, "FT")
cw.rect_w(0, bayw.L, 34.0, 37.85, gwc, 1, GLASS)
cw.box(-0.02, bayw.L + 0.02, -0.25, 0.06, 37.85, Z_BAY + 0.03, GREEN, "FTLR")
emit("F_NORTH_BridgeBay", cw, bayw.M, "FACADE_NORTH")
mm = MB()
for k in range(5):
    s = 0.04 + (bayw.L - 0.08) * k / 4
    strip(mm, s - 0.05, s + 0.05, 34.0, 37.85, gwc, 0.06, FRAME)
for z in (34.0, 35.95, 37.85):
    strip(mm, 0, bayw.L, z - 0.05, z + 0.05, gwc, 0.06, FRAME)
emit("F_NORTH_BridgeMullions", mm, bayw.M, WIN_KEY, collide=False)

# the "iconic column": slender white column at the mouth of the recess, grade to the fascia
uc = (U_BAY0 + U_BAY1) / 2
vc = V_N(uc) - 0.55
gcol = guv(uc, vc)
col = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
col.box(uc - 0.45, uc + 0.45, vc - 0.45, vc + 0.45, F1 - 0.3, F1 + 0.25, STONE, "FBTLR")
col.cyl(uc, vc, 0.30, F1 + 0.25, zc - 0.25, STONE, 16)
col.cyl(uc, vc, 0.42, zc - 0.25, zc, STONE, 16, caps=True)
emit("F_NORTH_Column", col, Matrix.Identity(4), "FACADE_NORTH")
COUNT["column"] = {"u": round(uc, 2), "v": round(vc, 2), "world": [round(c, 2) for c in W(uc, vc)], "top": zc}

for nm in ("RET_E", "RET_W", "BACK", "N_E", "N_W"):
    w = WALLS[nm]
    emit(f"F_{nm}_Skin", w.mb, w.M, w.key)
    emit(f"F_{nm}_Trim", w.trim, w.M, w.key)
    emit(f"F_{nm}_Trellis", w.det, w.M, COR_KEY, collide=False)

# ================================================================== WEST (Kraus Campo)
w = WALLS["W_N"]                                  # runs north -> south, s 0 at the NW corner
cs, pW = bays(0, w.L)
piers = [pW * k for k in range(len(cs) + 1)]
low = [c for c in cs if w.grade(c) + 0.6 < 22.6]  # ground-floor windows only where the grade falls to the forecourt
for c in low:
    sill = max(Z_WT1, round(w.grade(c) + 0.5, 1))
    win_row(w, f"F1_{c:.0f}", [c], F1_W, sill, F1_HEAD, win_simple(F1_W, F1_HEAD - sill, 2, F1_HEAD - sill - 0.55), WIN_KEY)
F2W_SILL = 25.30                                  # Kraus Campo grade 24.0-25.0: the lowest row sits just above it
win_row(w, "F2", cs, WIN_W, F2W_SILL, F2_HEAD, win_upper(WIN_W, F2_HEAD - F2W_SILL, 0.40, F2_HEAD - F2W_SILL - 0.75), WIN_KEY)
win_row(w, "F3", cs, WIN_W, F3_SILL, F3_HEAD, win_upper(WIN_W, F3_HEAD - F3_SILL, 0.55, F3_HEAD - F3_SILL - 0.70), WIN_KEY)
up_holes = []
win_row(w, "F4", cs, F4_W, F4_SILL, F4_HEAD, win_simple(F4_W, F4_HEAD - F4_SILL, 2, None, -0.15, PANEL, False, "4"),
        WIN_KEY, holes=up_holes, hole_opts={"sill": PANEL, "jamb": PANEL, "head": PANEL})
plain_lower(w, 0, w.L, holes=w.holes, ends=(False, False))
upper_skin(w, 0, w.L, up_holes, top_v(w), ends=(False, False), fascia_ends=(True, True))
courses(w, 0, w.L)
COUNT["W_trellis_ribs"] = trellis(w, -LEDGE, w.L, piers)
COUNT["W_N"] = {"bays": len(cs), "pitch": round(pW, 3), "L": round(w.L, 2), "ground_windows": len(low)}

w = WALLS["JOG"]
plain_lower(w, 0, w.L, ends=(False, False))
upper_skin(w, 0, w.L, [], lambda s: Z_ROOF_S, ends=(False, False), fascia_ends=(False, False))

w = WALLS["W_S"]                                  # Hall of the Arts' west wing abuts below its roof (33.4)
cs, _ = bays(0, w.L)
up_holes = []
win_row(w, "F4", cs, F4_W, F4_SILL, F4_HEAD, win_simple(F4_W, F4_HEAD - F4_SILL, 2, None, -0.15, PANEL, False, "4"),
        WIN_KEY, holes=up_holes, hole_opts={"sill": PANEL, "jamb": PANEL, "head": PANEL})
plain_lower(w, 0, w.L, ends=(False, False))
upper_skin(w, 0, w.L, up_holes, lambda s: Z_ROOF_S, ends=(False, False), fascia_ends=(False, True))
COUNT["W_S"] = {"bays": len(cs)}

# ================================================================== SOUTH (above Hall of the Arts)
w = WALLS["S"]
cs, _ = bays(0, w.L)
up_holes = []
win_row(w, "F4", cs, F4_W, F4_SILL, F4_HEAD, win_simple(F4_W, F4_HEAD - F4_SILL, 2, None, -0.15, PANEL, False, "4"),
        WIN_KEY, holes=up_holes, hole_opts={"sill": PANEL, "jamb": PANEL, "head": PANEL})
plain_lower(w, 0, w.L, ends=(False, False))
upper_skin(w, 0, w.L, up_holes, lambda s: Z_ROOF_S, ends=(False, False), fascia_ends=(True, True))
COUNT["S"] = {"bays": len(cs)}

for nm in ("E", "W_N", "JOG", "W_S", "S"):
    w = WALLS[nm]
    emit(f"F_{nm}_Skin", w.mb, w.M, w.key)
    emit(f"F_{nm}_Trim", w.trim, w.M, w.key)
    emit(f"F_{nm}_Trellis", w.det, w.M, COR_KEY, collide=False)

# ================================================================== ROOFS
GM = lambda x, y, z: Vector((*W(x, y), z))  # noqa: E731  (G-frame u, v, z)

# skylight: aluminium rafters on the glass every 1.2 m, eave rails and a ridge cap
s = SKY
sk = MB(mapf=GM)


def bar(p, q, wdt, h, m):
    """a rafter from p to q (u, v, z) standing h above the line, wdt wide (perpendicular in plan)."""
    du, dv = q[0] - p[0], q[1] - p[1]
    L = math.hypot(du, dv)
    nu, nv = -dv / L * wdt / 2, du / L * wdt / 2
    pts = [(p[0] + a * nu, p[1] + a * nv, p[2] + b) for a in (-1, 1) for b in (0, h)]
    pts += [(q[0] + a * nu, q[1] + a * nv, q[2] + b) for a in (-1, 1) for b in (0, h)]
    # 0:p- low 1:p- high 2:p+ low 3:p+ high 4..7 same at q
    sk.face([pts[1], pts[3], pts[7], pts[5]], (0, 0, 1), m)
    sk.face([pts[0], pts[1], pts[5], pts[4]], (-nu, -nv, 0), m)
    sk.face([pts[2], pts[3], pts[7], pts[6]], (nu, nv, 0), m)


v = s["v0"] + 0.05
nr = 0
while v <= s["v1"] - 0.04:
    bar((s["u0"], v, s["eave"]), (s["ur"], v, s["ridge"]), 0.07, 0.06, FRAME)
    bar((s["ur"], v, s["ridge"]), (s["u1"], v, s["eave"]), 0.07, 0.06, FRAME)
    nr += 1
    v += (s["v1"] - s["v0"] - 0.1) / 15
for (u, z) in ((s["u0"] + 0.04, s["eave"]), (s["u1"] - 0.04, s["eave"]), (s["ur"], s["ridge"])):
    bar((u, s["v0"], z), (u, s["v1"], z), 0.16, 0.10, FRAME)
emit("ROOF_SkylightRafters", sk, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
COUNT["skylight_rafters"] = nr

# roof box: a clerestory window band on its long (E/W) sides
rb = MB(mapf=GM)
u0, u1, v0, v1, ztop = ROOFBOX
for uu, sgn in ((u0 - 0.03, -1), (u1 + 0.03, 1)):
    for k in range(4):
        va = v0 + 0.8 + k * (v1 - v0 - 1.6) / 4 + 0.35
        vb = va + (v1 - v0 - 1.6) / 4 - 0.7
        rb.face([(uu, va, 38.95), (uu, vb, 38.95), (uu, vb, 39.95), (uu, va, 39.95)], (sgn, 0, 0), GLASS)
rb.box(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, ztop - 0.25, ztop + 0.03, PANEL, "FBTDLR")   # coping
emit("ROOF_RoofBox_Windows", rb, Matrix.Identity(4), "ROOFS", collide=False)

# mechanical yard: horizontal louvres on the screen ring, a grille on each fan
lv = MB(mapf=GM)
mu0, mu1, mv0, mv1 = MECH
z = Z_MDECK + 0.35
nl = 0
while z < Z_SCREEN - 0.2:
    lv.box(mu0 - 0.06, mu1 + 0.06, mv0 - 0.06, mv0, z, z + 0.07, PANEL, "BTDLR")
    lv.box(mu0 - 0.06, mu1 + 0.06, mv1, mv1 + 0.06, z, z + 0.07, PANEL, "FTDLR")
    lv.box(mu0 - 0.06, mu0, mv0, mv1, z, z + 0.07, PANEL, "TDLFB")
    lv.box(mu1, mu1 + 0.06, mv0, mv1, z, z + 0.07, PANEL, "TDRFB")
    nl += 1
    z += 0.64                                     # review fix: half the rows (was 0.32) so the screen reads light
lv.box(mu0 - 0.08, mu1 + 0.08, mv0 - 0.08, mv1 + 0.08, Z_SCREEN - 0.02, Z_SCREEN + 0.04, PANEL, "T")
for (cu, cv), rr, zt in FANS:
    ring = [(cu + rr * 0.85 * math.cos(math.radians(22.5 + 45 * i)), cv + rr * 0.85 * math.sin(math.radians(22.5 + 45 * i)))
            for i in range(8)]
    lv.face([(p[0], p[1], zt + 0.02) for p in ring], (0, 0, 1), FRAME)
emit("ROOF_MechLouvres", lv, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
COUNT["louvre_rows"] = nl

# ------------------------------------------------------------------ every mesh has box UVs (1 unit = 1 m)
NO_UV = []
for o in bpy.data.collections[PARENT].all_objects:
    if o.type == "MESH" and not o.data.uv_layers:
        box_uv(o.data)
        NO_UV.append(o.name)
COUNT["uv_added"] = NO_UV

# ------------------------------------------------------------------ report + save
tot = 0
per = {}
model = bpy.data.collections[PARENT]


def tri_count(o):
    deps = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(deps).to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    o.evaluated_get(deps).to_mesh_clear()
    return n


for c in [model] + list(model.children):
    n = sum(tri_count(o) for o in c.objects if o.type == "MESH")
    per[c.name] = (len(c.objects), n)
    tot += n
used = sorted({s.material.name for c in model.children for o in c.objects if o.type == "MESH"
               for s in o.material_slots if s.material})
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("COUNT", json.dumps(COUNT))
print("MATERIALS", len(used), used)
bpy.ops.wm.save_mainfile()
