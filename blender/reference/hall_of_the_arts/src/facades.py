"""Hall of the Arts PASS 2: facades + roofs. Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hall_of_the_arts.blend \
        --python blender/reference/hall_of_the_arts/src/facades.py

1. Re-runs massing.py in-process (without its save) so every run starts from the lidar massing.
2. Massing edits (plan tops unchanged, so the lidar fit is unchanged):
   * street walls with punched windows are pushed in by the skin depth D (Frew front of the bar, the tower's east
     and south faces, the west wing / west strip / north end of the west wing), and a brick skin with real
     openings is built on the lidar line (w = 0);
   * the SW addition becomes a grey-panel box on an open undercroft (soffit SWA_SOFFIT) over a glazed ground-floor
     lobby set back to the Frew front line (Street View Nov 2024);
   * the Tech St lobby is split into the body (glass front at U_LOBBY) and its deep flat roof canopy, whose fascia
     is the lidar east rim.
3. Courtyard faces (hidden behind trees, inset would open slots between blocks) get surface-mounted windows.
4. Roofs: copings, the bar's mechanical box louvres, the SW addition's brown standing seams, the entry skylight.

Frame and plan numbers as massing.py: grid G (u along TH = -15.04 deg, ESE along Frew St; v NNE), z = NAVD88 - 272.
Each wall is a local frame (s along the wall, w outward, z = world Z), walked with the building on the left.
Levels, bay counts and the imagery behind them: NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/hall_of_the_arts/src"
PARENT = "HALL_OF_THE_ARTS"
PFX = PARENT + "_"
MCOLL = PFX + "MASSING"

# ------------------------------------------------------------------ 1. pristine massing (no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__hoa_massing__", "__file__": str(SRC / "massing.py")}
exec(compile(_ms, str(SRC / "massing.py"), "exec"), NS)
TH = NS["TH"]
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
BLOCKS = {b[0]: b for b in NS["BLOCKS"]}
ZBOT = NS["ZBOT"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


_ref = json.load(open(ROOT / "blender/reference/hall_of_the_arts/ref.json"))
_dem = _ref["dem"]
NX, NY, X0, Y0, CELL = _dem["nx"], _dem["ny"], _dem["x0"], _dem["y0"], _dem["cell"]


def gz(x, y):
    """Bilinear bare-earth DEM at world x, y."""
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = max(0, min(NX - 2, int(math.floor(fx)))), max(0, min(NY - 2, int(math.floor(fy))))
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = _dem["z"]
    a = z[j0 * NX + i0] * (1 - tx) + z[j0 * NX + i0 + 1] * tx
    b = z[(j0 + 1) * NX + i0] * (1 - tx) + z[(j0 + 1) * NX + i0 + 1] * tx
    return a * (1 - ty) + b * ty


def guv(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ levels (Street View Nov 2024, see NOTES "Facades")
D = 0.30                                 # skin depth = reveal depth of the punched openings
SILLS = (25.60, 29.50, 33.40)            # three window rows over the low basement band (Frew front, west wing, court)
WIN_H = 1.80                             # Frew front: 3-light windows ~1.95 x 1.8 with a low transom
WIN_W = 1.95
WW_W, WW_H = 1.80, 1.60                  # west wing / court: 2-light punched windows (Street View 2013)
Z_PARAPET = 37.65                        # bar parapet line (lidar rim 37.5-37.7)
SWA_SOFFIT = 27.60                       # SW addition: underside of the panel box over the undercroft
SWA_FRONT = -396.40                      # glazed undercroft lobby on the Frew front line
U_LOBBY = 384.00                         # Tech St lobby glass front, under the roof canopy
CAN_SOFFIT = 30.55                       # canopy soffit (fascia 0.78 m; lidar east rim 31.6)
Z_LANDING = 24.80                        # lobby landing (DEM 24.76-24.83 under the canopy)

BRICK, STONE, GLASS = "MAT_CreamBrick", "MAT_CastStone", "MAT_Glass"
FRAME, PANEL, LOUVRE = "MAT_WhiteMetal", "MAT_MetalPanel", "MAT_Louvre"
BLUE, RAIL, CONC, SKY = "MAT_BluePanel", "MAT_RailSteel", "MAT_Concrete", "MAT_SkylightGlass"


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


mat(BRICK, (0.80, 0.76, 0.66), 0.8)                  # pale cream brick (Frew St, Nov 2024; as Porter / Hamerschlag)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                 # sill / head courses, copings
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat(FRAME, (0.88, 0.88, 0.86), 0.35, 0.2)            # white window frames, lobby canopy, flashings
mat(PANEL, (0.72, 0.73, 0.72), 0.4, 0.4)             # grey metal panels: SW addition box, roof mechanical
mat(LOUVRE, (0.30, 0.31, 0.31), 0.6, 0.3)
mat(BLUE, (0.07, 0.36, 0.68), 0.45, 0.2)             # bright blue panels of the north wing (Street View 2013)
mat(RAIL, (0.16, 0.17, 0.18), 0.5, 0.6)              # railings, SW undercroft columns, panel joints
mat(CONC, (0.62, 0.61, 0.58), 0.9)                   # landings, undercroft paving
mat(SKY, (0.78, 0.82, 0.85), 0.1, 0.1, cull=False)   # entry skylight strip
PANEL_G = "MAT_MetalPanelGrey"
mat(PANEL_G, (0.50, 0.51, 0.52), 0.45, 0.4)          # darker grey panels of the 2008 addition's west face (SV 2024)
for n in ("MAT_RoofMembrane", "MAT_MetalRoofBrown"):
    assert n in bpy.data.materials, n

# ------------------------------------------------------------------ 2. massing edits
MASS = bpy.data.collections[MCOLL]


def rebuild(name, rect, zbot=None, planes=None, wall=None, roof=None, new_name=None):
    """Replace a massing block by the same convex solid on another plan rect / bottom."""
    _, _, pl, wm, rm = BLOCKS[name]
    o = bpy.data.objects.get(new_name or name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    zb = zbot if zbot is not None else ZBOT.get(name, NS["ground_min"](*rect) - 1.0)
    return NS["convex_block"](new_name or name, rect, planes or pl, zb, wall or wm, roof or rm)


def shrink(name, u0=0.0, u1=0.0, v0=0.0, v1=0.0):
    r = BLOCKS[name][1]
    rebuild(name, (r[0] + u0, r[1] - u1, r[2] + v0, r[3] - v1))


# review fix 10: no coplanar overlaps in the massing (tops unchanged, so the lidar fit is unchanged)
for n in ("M_SouthBarEdgeS", "M_SouthBarEdgeN", "M_SouthBarEdgeW", "M_SouthBarEdgeE"):
    ZBOT[n] = NS["Z_SB"]                       # the tray wedges start on the bar top, not 0.7 m inside its walls
ZBOT["M_NorthWingParapet"] = 29.55             # just under the north wing roof at its south edge (29.56)
ZBOT["M_SWAdditionRoof"] = NS["Z_SWA_RIM"] - 0.01
for n in ("M_SouthBarEdgeN", "M_SouthBarEdgeE"):
    rebuild(n, BLOCKS[n][1])
# review fix 12: the court-side parapet runs 0.4 m further north (DSM 29.9-30.25 just north of it)
rebuild("M_NorthWingParapet", (NS["CT_U0"], NS["NW_U1"], NS["SEAM_V"], -363.2))

# skinned street walls: push the massing in by D (hidden sides stay inside their neighbours)
for n in ("M_SouthBar", "M_SouthBarEdgeS", "M_SouthBarEdgeW"):
    shrink(n, v0=D)
shrink("M_Tower", u1=D, v0=D)
shrink("M_WestWing", u0=D)
r = BLOCKS["M_WestWingN"][1]
rebuild("M_WestWingN", (r[0] + D, r[1] + D, r[2], r[3] - D))        # east side runs on into the north wing
shrink("M_WestStrip", u0=D, v1=D)
# SW addition: grey panel box on an open undercroft; glazed lobby below on the Frew front line
r = BLOCKS["M_SWAddition"][1]
# west face pushed in by D for the punched-window skin W_SWA (review fix 2)
rebuild("M_SWAddition", (r[0] + D, r[1], r[2], r[3]), zbot=SWA_SOFFIT, wall=PANEL, roof="MAT_RoofMembrane")
# the glazed lobby is set back from the west face: an open walkway with columns along the west side (review fix 3)
SWL_U0 = r[0] + 1.0
rebuild("M_SWAddition", (SWL_U0, r[1], SWA_FRONT, r[3]), planes=[(SWA_SOFFIT + 0.02, 0, 0, 0, 0)],
        wall=GLASS, roof=PANEL, new_name="M_SWALobby")
rebuild("M_SWAdditionRoof", BLOCKS["M_SWAdditionRoof"][1], wall=PANEL)
# Tech St lobby: body behind the glass front + the deep roof canopy (its fascia is the lidar east rim)
r = BLOCKS["M_EastWing2"][1]
rebuild("M_EastWing2", (r[0], U_LOBBY, r[2], r[3]))
rs = BLOCKS["M_EntrySkylight"][1]
rebuild("M_EntrySkylight", (rs[0], U_LOBBY, rs[2], rs[3]), roof=SKY)
rebuild("M_EastWing2", (U_LOBBY, r[1], rs[2], r[3]), zbot=CAN_SOFFIT, wall=FRAME, new_name="M_LobbyCanopy")


def set_wall_mat(o, m):
    for i, sm in enumerate(o.data.materials):
        if sm is not None and sm.name == "MAT_BuffBrick":
            o.data.materials[i] = bpy.data.materials[m]


for o in MASS.objects:
    set_wall_mat(o, {"M_WestStrip": PANEL,                       # part of the 2008 metal-panel addition (fix 1)
                     "M_EastWing2": STONE, "M_EntrySkylight": STONE}.get(o.name, BRICK))   # beige stone (fix 6)


# ------------------------------------------------------------------ collections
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


COLLS = {}


def coll(key):
    name = PFX + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        if key.endswith("_DETAIL"):
            c["cm_collide"] = 0
        COLLS[name] = c
    return COLLS[name]


clear_colls()


# ------------------------------------------------------------------ mesh builder (wall-local (s, w, z) or G (u, v, z))
def V(u, w, z):
    return Vector((u, -w, z))


def GM(u, v, z):
    return Vector((*W(u, v), z))


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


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

    def cyl(s, u, w, r, z0, z1, m, seg=10, caps=False):
        P = [(u + r * math.cos(2 * math.pi * (i + 0.5) / seg), w + r * math.sin(2 * math.pi * (i + 0.5) / seg))
             for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            ang = 2 * math.pi * (i + 1) / seg
            s.face([(P[i][0], P[i][1], z0), (P[j][0], P[j][1], z0), (P[j][0], P[j][1], z1), (P[i][0], P[i][1], z1)],
                   (math.cos(ang), math.sin(ang), 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)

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


def emit(name, mb, M, key, collide=True, **props):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    for k, v in props.items():
        ob[k] = v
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


def strip(mb, u0, u1, z0, z1, wb, wf, m):
    mb.box(u0, u1, wb, wf, z0, z1, m, "FTDLR")


def skin(mb, ua, ub, z0, z1, holes, d=D, m=BRICK, top_cap=None, end_caps=(True, True)):
    """Wall skin, outer face w=0, d thick, with rectangular holes (s0, s1, za, zb, opts); opts: sill/jamb/head mats."""
    H = []
    for h in holes:
        o = dict(h[4]) if len(h) > 4 else {}
        if h[0] < ub - 1e-4 and h[1] > ua + 1e-4 and h[3] > z0 and h[2] < z1:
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
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zb), (a, 0, zb)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zb), (b, 0, zb)], (-1, 0, 0), jm)
        mb.rect_z(a, b, 0, -d, za, 1, o.get("sill", m))
        mb.rect_z(a, b, 0, -d, zb, -1, o.get("head", m))
    mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap or m)
    for k, (uu, sgn) in enumerate(((ua, -1), (ub, 1))):
        if end_caps[k]:
            mb.face([(uu, 0, z0), (uu, -d, z0), (uu, -d, z1), (uu, 0, z1)], (sgn, 0, 0), m)


class Wall:
    """A straight wall from G point p0 to p1, building on the left; local s along, w outward."""

    def __init__(s, name, p0, p1, key):
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.name, s.key, s.p0, s.p1 = name, key, p0, p1
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.trim, s.det = MB(), MB(), MB()
        s.holes = []
        s.zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.2, 0)
            s.zz.append(gz(p.x, p.y))
        s.zmin, s.zmax = min(s.zz), max(s.zz)

    def grade(s, a):
        return s.zz[min(max(int(a), 0), len(s.zz) - 1)]

    def out(s, collide_trim=True):
        emit(f"F_{s.name}_Skin", s.mb, s.M, s.key)
        emit(f"F_{s.name}_Trim", s.trim, s.M, s.key, collide=collide_trim)
        emit(f"F_{s.name}_Detail", s.det, s.M, "WINDOW_DETAIL", collide=False)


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


def bays(a, b, pitch):
    n = max(1, round((b - a) / pitch))
    p = (b - a) / n
    return [a + p * (i + 0.5) for i in range(n)], p


# ------------------------------------------------------------------ modules (hole-local: s 0..Wd, z 0..H, w 0 = wall face)
def win_mod(Wd, H, cols=3, transom=None, gw=-0.16, frame=FRAME, sill=None, tag="R"):
    """White-framed window: glass, perimeter frame, mullions, optional transom (height from the bottom), sill."""
    key = f"W{tag}_{Wd:.2f}x{H:.2f}_{cols}_{transom}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    fw = 0.07
    wf = gw + 0.07
    mb.rect_w(0.01, Wd - 0.01, 0.01, H - 0.01, gw, 1, GLASS)
    strip(mb, 0, fw, 0, H, gw, wf, frame)
    strip(mb, Wd - fw, Wd, 0, H, gw, wf, frame)
    strip(mb, fw, Wd - fw, H - fw, H, gw, wf, frame)
    strip(mb, fw, Wd - fw, 0, fw, gw, wf, frame)
    for i in range(1, cols):
        u = Wd * i / cols
        strip(mb, u - 0.03, u + 0.03, fw, H - fw, gw, wf - 0.01, frame)
    if transom:
        strip(mb, fw, Wd - fw, transom - 0.03, transom + 0.03, gw, wf - 0.01, frame)
    if sill:
        mb.box(-0.06, Wd + 0.06, gw, 0.05, -0.08, 0.0, sill, "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def louvre_mod(Wd, H, gw=-0.22):
    key = f"LV_{Wd:.2f}x{H:.2f}_{gw}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    mb.rect_w(0, Wd, 0, H, gw, 1, LOUVRE)
    n = max(3, int(H / 0.16))
    for k in range(n):
        z = 0.06 + (H - 0.12) * (k + 0.5) / n
        mb.face([(0, gw + 0.02, z - 0.06), (Wd, gw + 0.02, z - 0.06), (Wd, gw + 0.14, z + 0.03),
                 (0, gw + 0.14, z + 0.03)], (0, 1, 0.8), LOUVRE)
    strip(mb, 0, 0.05, 0, H, gw, gw + 0.16, FRAME if gw > -0.05 else LOUVRE)
    strip(mb, Wd - 0.05, Wd, 0, H, gw, gw + 0.16, FRAME if gw > -0.05 else LOUVRE)
    me = mb.mesh(key)
    MODS[key] = me
    return me


def win_row(wall, tag, cs, Wd, sill, head, mod, key="WINDOW_DETAIL", holes=None, hole_opts=None):
    """Holes at centres cs (when holes is not False) + arrayed window objects (one per evenly spaced run)."""
    cs = sorted(cs)
    if holes is not False:
        hl = wall.holes if holes is None else holes
        for c in cs:
            hl.append((c - Wd / 2, c + Wd / 2, sill, head, dict(hole_opts or {})))
    for k, run in enumerate(runs_of(cs)):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"F_{wall.name}_{tag}_{k}", mod, wall.M, run[0] - Wd / 2, sill, key, len(run), pitch)


def coping(wall, a, b, top, inner=D + 0.08, out=0.05, h=0.12, m=STONE):
    wall.trim.box(a, b, -inner, out, top, top + h, m, "FBTDLR")


COUNT = {}

# ================================================================== SOUTH: Frew St front of the bar (v -396.4)
U_SB0, U_SB1, V_SB0 = 337.60, NS["SB_U1"], NS["SB_V0"]
w = Wall("S_BAR", (U_SB0, V_SB0), (U_SB1, V_SB0), "FACADE_SOUTH")
# 12 bays at ~3.02 m from just east of the SW addition; the last 3 m before the tower notch are blank (stair)
cs = [338.70 + 3.02 * k - U_SB0 for k in range(12)]     # first opening starts 0.125 m east of the SWA (fix 9)
for i, sill in enumerate(SILLS):
    win_row(w, f"R{i + 1}", cs, WIN_W, sill, sill + WIN_H, win_mod(WIN_W, WIN_H, 3, 0.62, tag="F"),
            hole_opts={"sill": STONE})
    # continuous sill course and head line across the front (Street View: unbroken bands at each row)
    w.trim.box(0, w.L, 0, 0.04, sill - 0.14, sill, STONE, "FTDLR")
    w.trim.box(0, w.L, 0, 0.02, sill + WIN_H, sill + WIN_H + 0.10, STONE, "FTDLR")
skin(w.mb, 0, w.L, w.zmin - 0.6, Z_PARAPET, w.holes, end_caps=(False, True))
coping(w, -0.05, w.L + 0.05, Z_PARAPET)
w.trim.box(0, w.L, 0, 0.03, w.zmin - 0.6, max(w.zz) + 0.45, STONE, "FTLR")      # low basement band at grade
w.out()
COUNT["S_BAR"] = {"bays": len(cs), "rows": len(SILLS), "L": round(w.L, 2)}

# Frew St railing ~1 m in front of the basement band (Street View: posts + top rail along the whole front)
rl = MB(mapf=GM)
VR = V_SB0 - 1.0
us = [338.2 + 2.0 * k for k in range(18)]
for u in us:
    g = guv(u, VR)
    rl.box(u - 0.025, u + 0.025, VR - 0.025, VR + 0.025, g - 0.1, g + 1.05, RAIL, "FBLR")
for u0, u1 in zip(us, us[1:]):
    g0, g1 = guv(u0, VR), guv(u1, VR)
    for dz, hh in ((1.0, 0.05), (0.15, 0.04)):
        z0, z1 = g0 + dz, g1 + dz
        rl.face([(u0, VR - 0.025, z0 + hh), (u1, VR - 0.025, z1 + hh), (u1, VR + 0.025, z1 + hh), (u0, VR + 0.025, z0 + hh)],
                (0, 0, 1), RAIL)
        rl.face([(u0, VR - 0.025, z0), (u1, VR - 0.025, z1), (u1, VR - 0.025, z1 + hh), (u0, VR - 0.025, z0 + hh)],
                (0, -1, 0), RAIL)
        rl.face([(u0, VR + 0.025, z0), (u1, VR + 0.025, z1), (u1, VR + 0.025, z1 + hh), (u0, VR + 0.025, z0 + hh)],
                (0, 1, 0), RAIL)
    for k in range(1, 8):                                        # pickets
        u = u0 + (u1 - u0) * k / 8
        g = g0 + (g1 - g0) * k / 8
        rl.box(u - 0.01, u + 0.01, VR - 0.01, VR + 0.01, g + 0.19, g + 1.0, RAIL, "FB")
emit("F_FrewRailing", rl, Matrix.Identity(4), "RAIL_DETAIL", collide=False)

# ================================================================== SE tower (Tech St / Frew St corner)
TW_U0, TW_U1, TW_V0, TW_V1, Z_TW = NS["TW_U0"], NS["TW_U1"], NS["TW_V0"], NS["TW_V1"], NS["Z_TW"]
# east face: one window stack near the north edge (3 windows over grey spandrels, a grey panel, a louvre on top)
w = Wall("E_TW", (TW_U1, TW_V0), (TW_U1, TW_V1), "FACADE_EAST")
ST0, ST1 = 6.40, 7.80                                    # s along the face (v -387.5 .. -386.1)
STZ0, STZ1 = 25.50, 39.50
w.holes.append((ST0, ST1, STZ0, STZ1, {"sill": STONE}))
stack_wins = [(25.50, 28.20), (29.40, 32.10), (33.30, 35.90)]
for k, (za, zb) in enumerate(stack_wins):
    place(f"F_E_TW_Stack_{k}", win_mod(ST1 - ST0, zb - za, 2, (zb - za) * 0.55, gw=-0.18, tag="T"), w.M, ST0, za,
          "WINDOW_DETAIL")
for za, zb in ((28.20, 29.40), (32.10, 33.30), (35.90, 37.70)):
    w.det.box(ST0, ST1, -0.20, -0.14, za, zb, PANEL, "FTD")
place("F_E_TW_StackLouvre", louvre_mod(ST1 - ST0, STZ1 - 37.70), w.M, ST0, 37.70, "WINDOW_DETAIL")
skin(w.mb, 0, w.L, w.zmin - 0.6, Z_TW, w.holes, end_caps=(False, True))
# SIGN_1: lettering on the brick by the steps, south part of the east face (Street View Nov 2024)
sg = MB()
sg.box(0.75, 5.25, 0.0, 0.03, 27.95, 28.95, BRICK, "FTDLR")
emit("SIGN_1", sg, w.M, "FACADE_EAST", collide=False,
     text="^Carnegie Mellon University\nHALL OF THE ARTS")
w.out()

# south face (exposed east of the bar's notch): 4 tall louvres at the top, one stack of 4 wide, short stair slots
# (one per floor) at u 378.0 (review fix 5: Street View Nov 2024, Frew St, heading 30)
w = Wall("S_TW", (NS["SB_U1"], TW_V0), (TW_U1, TW_V0), "FACADE_SOUTH")
LV_W, LV_Z0, LV_Z1 = 0.90, 40.60, 42.50
lcs = [w.L * (k + 0.5) / 4 for k in range(4)]
win_row(w, "Louvre", lcs, LV_W, LV_Z0, LV_Z1, louvre_mod(LV_W, LV_Z1 - LV_Z0), hole_opts={"sill": STONE})
for k, za in enumerate((26.30, 29.80, 33.30, 36.80)):
    win_row(w, f"Slot{k}", [378.0 - NS["SB_U1"]], 1.00, za, za + 0.40, win_mod(1.00, 0.40, 1, None, tag="S"),
            hole_opts={"sill": STONE})
skin(w.mb, 0, w.L, w.zmin - 0.6, Z_TW, w.holes, end_caps=(False, False))
w.out()
COUNT["tower"] = {"stack_windows": len(stack_wins), "louvres_S": len(lcs)}

# north face (above the lobby roof): the same 4 louvres, surface-mounted (the lobby abuts below)
w = Wall("N_TW", (TW_U1 - D, TW_V1), (NS["SB_U1"], TW_V1), "FACADE_NORTH")
for s in lcs:
    place(f"F_N_TW_Louvre_{s:.1f}", louvre_mod(LV_W, LV_Z1 - LV_Z0, gw=0.02), w.M, w.L - s - LV_W / 2, LV_Z0,
          "WINDOW_DETAIL")
# tower coping ring (lidar rim 44.1-44.2)
tc = MB(mapf=GM)
u0, u1, v0, v1 = TW_U0, TW_U1, TW_V0, TW_V1
for (a, b, c, d) in ((u0 - 0.05, u1 + 0.05, v0 - 0.05, v0 + 0.4), (u0 - 0.05, u1 + 0.05, v1 - 0.4, v1 + 0.05),
                     (u0 - 0.05, u0 + 0.4, v0 + 0.4, v1 - 0.4), (u1 - 0.4, u1 + 0.05, v0 + 0.4, v1 - 0.4)):
    tc.box(a, b, c, d, Z_TW, Z_TW + 0.18, STONE, "FBTDLR")
emit("R_TowerCoping", tc, Matrix.Identity(4), "ROOFS")

# ================================================================== EAST: Tech St lobby under its roof canopy
E7_V0, E7_V1 = NS["TW_V1"], NS["SEAM_V"]
lb = MB(mapf=GM)
# landing under the canopy, flush with the doors
lb.box(U_LOBBY, NS["E7_U1"] + 0.4, E7_V0, E7_V1, Z_LANDING - 0.8, Z_LANDING, CONC, "TRBF")
# brick end pier at the north end carrying the canopy (Street View: brick return at the Posner end, ~2 m wide)
lb.box(U_LOBBY, NS["E7_U1"], E7_V1 - 2.0, E7_V1, Z_LANDING - 0.6, CAN_SOFFIT, BRICK, "BR")
# canopy fascia upstand (lidar east rim 31.6) and the white soffit band
lb.box(NS["E7_U1"] - 0.3, NS["E7_U1"], E7_V0, E7_V1, NS["Z_E7"], 31.60, FRAME, "TBLRF")
emit("F_LobbyLanding", lb, Matrix.Identity(4), "FACADE_EAST")
w = Wall("E_LOBBY", (U_LOBBY, E7_V0), (U_LOBBY, E7_V1), "FACADE_EAST")
DOOR = (2.55, 4.35)                                     # s of the glass door pair (v -382.3 .. -380.5)
CW = (4.50, 12.10)                                      # curtain wall at 22-59% of the face, 6 bays x 3 rows (fix 6)
CW_TOP = 30.00
d = w.det
d.rect_w(CW[0], CW[1], Z_LANDING, CW_TOP, 0.03, 1, GLASS)
ncw = 6
for k in range(ncw + 1):
    s = CW[0] + (CW[1] - CW[0]) * k / ncw
    strip(d, s - 0.04, s + 0.04, Z_LANDING, CW_TOP, 0.03, 0.15, FRAME)
for z in (Z_LANDING + 0.02, 26.40, 28.20, CW_TOP - 0.04):
    strip(d, CW[0], CW[1], z - 0.04, z + 0.04, 0.03, 0.15, FRAME)
# beige stone panels on the wall under the canopy: joint lines on a ~1.5 m grid (not over the glass or the pier)
PIER_S = w.L - 2.0
for (a, b) in ((0.0, DOOR[0]), (DOOR[1], CW[0]), (CW[1], PIER_S)):
    n = max(1, round((b - a) / 1.5))
    for k in range(1, n):
        s = a + (b - a) * k / n
        d.box(s - 0.008, s + 0.008, 0, 0.01, Z_LANDING, CAN_SOFFIT, RAIL, "FLR")
    z = Z_LANDING + 1.5
    while z < CAN_SOFFIT - 0.3:
        d.box(a, b, 0, 0.01, z - 0.008, z + 0.008, RAIL, "FTD")
        z += 1.5
d.rect_w(DOOR[0], DOOR[1], Z_LANDING, 27.60, 0.03, 1, GLASS)
for s in (DOOR[0], (DOOR[0] + DOOR[1]) / 2, DOOR[1]):
    strip(d, s - 0.04, s + 0.04, Z_LANDING, 27.60, 0.03, 0.14, FRAME)
strip(d, DOOR[0], DOOR[1], 27.56, 27.64, 0.03, 0.14, FRAME)
strip(d, DOOR[0], DOOR[1], 25.00, 26.90, 0.10, 0.12, RAIL)          # door pull bar line (reads as the door split)
w.out()

# skylight strip glazing bars (between the lobby and the tower)
sk = MB(mapf=GM)
Z_E7 = NS["Z_E7"]
for k in range(8):
    u = NS["E9_U1"] + (U_LOBBY - NS["E9_U1"]) * (k + 0.5) / 8
    sk.box(u - 0.04, u + 0.04, E7_V0, NS["E7_V0"], Z_E7, Z_E7 + 0.07, FRAME, "TLR")
sk.box(NS["E9_U1"], U_LOBBY, NS["E7_V0"] - 0.1, NS["E7_V0"], Z_E7, Z_E7 + 0.12, FRAME, "TFB")
emit("R_SkylightBars", sk, Matrix.Identity(4), "ROOF_DETAIL", collide=False)

# ================================================================== WEST: west wing, west strip, north end
WW_U0, WS_U0, WS_VN, WW_VN, NW_U0 = NS["WW_U0"], NS["WS_U0"], NS["WS_VN"], NS["WW_VN"], NS["NW_U0"]
Z_WW = NS["Z_WW"]
WWMOD = win_mod(WW_W, WW_H, 2, None, tag="W")
# west face (Peace Garden / Kraus Campo): 7 bays, 3 rows; louvre at the basement near the north end (SV 2013)
w = Wall("W_WW", (WW_U0, WW_VN), (WW_U0, WS_VN), "FACADE_WEST")
cs, pw = bays(0, w.L, 3.05)
for i, sill in enumerate(SILLS):
    win_row(w, f"R{i + 1}", cs, WW_W, sill, sill + WW_H, WWMOD, hole_opts={"sill": STONE})
g0 = w.grade(2.5)
win_row(w, "Louvre", [2.6], 2.6, g0 + 0.35, g0 + 1.35, louvre_mod(2.6, 1.0))
for sill in SILLS:
    w.trim.box(0, w.L, 0, 0.04, sill - 0.12, sill, STONE, "FTDLR")
skin(w.mb, 0, w.L, w.zmin - 0.6, Z_WW, w.holes, end_caps=(False, False))
coping(w, -D, w.L, Z_WW)
w.out()
COUNT["W_WW"] = {"bays": len(cs), "pitch": round(pw, 2), "L": round(w.L, 2)}

# west strip + SW addition west face: the grey metal-panel 2008 addition (review fixes 1 and 2; Street View Jun 2013
# from the Peace Garden, Nov 2024 from Frew St, Google 3D from the W). Running-bond panels ~1.45 m tall with thin dark
# reveals, small punched windows on two rows, a recessed clerestory band with white fins along the SWA's top storey,
# and a full-height glazed slot where the strip meets the west wing's brick.
PJ = 1.45
SW_ROWS = (29.20, 31.60)
SWW, SWH = 1.20, 0.90
SWMOD = win_mod(SWW, SWH, 1, None, tag="P")


def panel_joints(w, z0, z1, a, b, step=PJ):
    """Horizontal reveals every `step` above z0, broken around the wall's holes."""
    z = z0 + step
    while z < z1 - 0.2:
        cuts = sorted((h[0], h[1]) for h in w.holes if h[2] - 0.03 <= z <= h[3] + 0.03)
        u = a
        for c0, c1 in cuts + [(b, b)]:
            if c0 - u > 0.05:
                w.det.box(u, c0, 0, 0.012, z - 0.012, z + 0.012, RAIL, "FTD")
            u = max(u, c1)
        z += step


def flashing(w, a, b, top):
    w.trim.box(a, b, -D - 0.08, 0.05, top, top + 0.12, PANEL, "FBTDLR")


TOP_WS = Z_WW + 0.05                                      # 36.58
# north face (v -379.7): a full-height glazed slot at the west-wing corner, panels on the rest
w = Wall("N_WS", (WW_U0, WS_VN), (WS_U0, WS_VN), "FACADE_WEST")
SL0, SL1, SLZ0, SLZ1 = 0.0, 1.40, w.grade(0.7) - 0.10, 36.30
w.holes.append((SL0, SL1, SLZ0, SLZ1, {"sill": PANEL}))
w.det.rect_w(SL0, SL1, SLZ0, SLZ1, -0.15, 1, GLASS)
for s in (SL0 + 0.04, SL1 - 0.04):
    strip(w.det, s - 0.04, s + 0.04, SLZ0, SLZ1, -0.15, -0.08, FRAME)
z = SLZ0 + 1.5
while z < SLZ1 - 0.5:
    strip(w.det, SL0, SL1, z - 0.03, z + 0.03, -0.15, -0.08, FRAME)
    z += 1.5
skin(w.mb, 0, w.L, w.zmin - 0.6, TOP_WS, w.holes, m=PANEL, end_caps=(False, False))
panel_joints(w, w.zmin + 0.6, TOP_WS, 0, w.L)
flashing(w, 0, w.L + 0.05, TOP_WS)
w.out()
# west faces (u 328.3), one window grid at 3.0 m pitch along both: strip (to grade) and SWA box (over the undercroft)
w = Wall("W_WS", (WS_U0, WS_VN), (WS_U0, NS["WW_VS"]), "FACADE_WEST")
cs_ws = [1.45, 4.45]
for i, sill in enumerate(SW_ROWS):
    win_row(w, f"R{i + 1}", cs_ws, SWW, sill, sill + SWH, SWMOD, hole_opts={"sill": PANEL})
skin(w.mb, 0, w.L, w.zmin - 0.6, TOP_WS, w.holes, m=PANEL_G, end_caps=(False, True))
panel_joints(w, w.zmin + 0.6, TOP_WS, 0, w.L)
flashing(w, D + 0.08, w.L, TOP_WS)
w.out()
COUNT["W_WS"] = {"windows": len(cs_ws) * len(SW_ROWS), "slot": [round(SLZ0, 2), SLZ1]}

SWA_U0_, SWA_V0_, SWA_V1_ = NS["SWA_U0"], NS["SWA_V0"], NS["SWA_V1"]
Z_RIM_ = NS["Z_SWA_RIM"]
w = Wall("W_SWA", (SWA_U0_, SWA_V1_), (SWA_U0_, SWA_V0_), "FACADE_WEST")
s_off = WS_VN - SWA_V1_                                  # the strip's grid continues: s_strip = s + 5.8
cs_swa = [c - s_off for c in (7.45, 10.45, 13.45, 16.45, 19.45)]
for i, sill in enumerate(SW_ROWS):
    win_row(w, f"R{i + 1}", cs_swa, SWW, sill, sill + SWH, SWMOD, hole_opts={"sill": PANEL})
# corner glazing near the south end (the return of the south glazed slot), soffit to the clerestory
CG0, CG1 = w.L - 2.0, w.L - 0.6
w.holes.append((CG0, CG1, SWA_SOFFIT + 0.3, 33.30, {"sill": PANEL}))
w.det.rect_w(CG0, CG1, SWA_SOFFIT + 0.3, 33.30, -0.15, 1, GLASS)
for s in (CG0 + 0.04, CG1 - 0.04):
    strip(w.det, s - 0.04, s + 0.04, SWA_SOFFIT + 0.3, 33.30, -0.15, -0.08, FRAME)
# recessed clerestory band along the top storey, white fins every 1.2 m
CB0, CB1, CBZ0, CBZ1 = 0.40, w.L - 0.40, 33.60, 36.30
w.holes.append((CB0, CB1, CBZ0, CBZ1, {"sill": PANEL}))
w.det.rect_w(CB0, CB1, CBZ0, CBZ1, -0.15, 1, GLASS)
nf = max(2, round((CB1 - CB0) / 1.2))
for k in range(nf + 1):
    s = CB0 + (CB1 - CB0) * k / nf
    w.det.box(s - 0.03, s + 0.03, -0.15, 0.0, CBZ0, CBZ1, FRAME, "FLR")
skin(w.mb, 0, w.L, SWA_SOFFIT, Z_RIM_, w.holes, m=PANEL_G, end_caps=(False, True))
w.mb.rect_z(0, w.L, 0, -D, SWA_SOFFIT, -1, PANEL_G)     # underside over the undercroft walkway
panel_joints(w, SWA_SOFFIT, Z_RIM_, 0, w.L)
w.out()
COUNT["W_SWA"] = {"windows": len(cs_swa) * len(SW_ROWS), "fins": nf + 1}

# north end of the west wing (v -358.35), 2 bays
w = Wall("N_WWN", (NW_U0, WW_VN), (WW_U0, WW_VN), "FACADE_NORTH")
cs2, _ = bays(0.4, w.L, 3.05)
for i, sill in enumerate(SILLS):
    win_row(w, f"R{i + 1}", cs2, WW_W, sill, sill + WW_H, WWMOD, hole_opts={"sill": STONE})
    w.trim.box(0, w.L, 0, 0.04, sill - 0.12, sill, STONE, "FTDLR")
skin(w.mb, 0, w.L, w.zmin - 0.6, Z_WW, w.holes, end_caps=(False, False))
coping(w, 0, w.L + 0.05, Z_WW)
w.out()

# west wing courtyard-side coping (u 345.3, above the court strip / north wing)
cp = MB(mapf=GM)
cp.box(NS["WW_U1"] - 0.35, NS["WW_U1"] + 0.05, NS["SB_V1"], -363.3, Z_WW, Z_WW + 0.12, STONE, "FBTDLR")
emit("R_WestWingCoping", cp, Matrix.Identity(4), "ROOFS")

# ================================================================== SW addition (grey panel box over an undercroft)
SWA_U0, SWA_U1, SWA_V0, SWA_V1 = NS["SWA_U0"], NS["SWA_U1"], NS["SWA_V0"], NS["SWA_V1"]
SWC_U0, SWC_U1 = NS["SWA_C_U0"], NS["SWA_C_U1"]
Z_RIM = NS["Z_SWA_RIM"]
sw = MB(mapf=GM)
g_sw = guv(333.0, -399.0)
# undercroft paving + entry landing
sw.box(SWA_U0, SWA_U1, SWA_V0, SWA_FRONT, g_sw - 0.6, g_sw + 0.05, CONC, "TBLR")
sw.box(SWA_U0, SWL_U0, SWA_FRONT, SWA_V1, g_sw - 0.6, g_sw + 0.05, CONC, "TL")      # walkway along the west side
emit("F_SWA_Paving", sw, Matrix.Identity(4), "FACADE_SOUTH")
# square light columns ~0.45 m (Street View Nov 2024): both front corners + two more along the west walkway (fix 3)
sw = MB(mapf=GM)
COLS = ((SWA_U0 + 0.45, SWA_V0 + 0.45), (SWC_U1 + 0.35, SWA_V0 + 0.45), (SWA_U0 + 0.45, -397.0), (SWA_U0 + 0.45, -392.0))
for (u, v) in COLS:
    sw.box(u - 0.225, u + 0.225, v - 0.225, v + 0.225, g_sw - 0.05, SWA_SOFFIT, FRAME, "FBLR")
emit("F_SWA_Columns", sw, Matrix.Identity(4), "FACADE_SOUTH")
# glazed slots either side of the panel box (south face, from the soffit to the rim) and the east return
gl = MB(mapf=GM)
VS = SWA_V0 - 0.03
for (a, b) in ((SWA_U0, SWC_U0), (SWC_U1, SWA_U1)):
    gl.rect_w(a, b, SWA_SOFFIT, Z_RIM - 0.25, VS, -1, GLASS)
    for k in range(int(round((Z_RIM - 0.25 - SWA_SOFFIT) / 1.5)) + 1):
        z = SWA_SOFFIT + k * 1.5
        gl.box(a, b, VS - 0.06, VS, z - 0.03, z + 0.03, FRAME, "BTD")
    for u in (a + 0.04, b - 0.04):
        gl.box(u - 0.04, u + 0.04, VS - 0.06, VS, SWA_SOFFIT, Z_RIM - 0.25, FRAME, "BLR")
gl.face([(SWA_U1 + 0.03, SWA_V0, SWA_SOFFIT), (SWA_U1 + 0.03, SWA_FRONT, SWA_SOFFIT),
         (SWA_U1 + 0.03, SWA_FRONT, Z_RIM - 0.25), (SWA_U1 + 0.03, SWA_V0, Z_RIM - 0.25)], (1, 0, 0), GLASS)
# (the west face is the W_SWA skin: punched windows, corner glazing, clerestory band)
# ground-floor lobby glazing mullions (south + west faces of M_SWALobby)
for k in range(7):
    u = SWL_U0 + (SWA_U1 - SWL_U0) * k / 6
    gl.box(u - 0.04, u + 0.04, SWA_FRONT - 0.08, SWA_FRONT, g_sw, SWA_SOFFIT, RAIL, "BLR")
gl.box(SWL_U0, SWA_U1, SWA_FRONT - 0.08, SWA_FRONT, g_sw + 2.4, g_sw + 2.48, RAIL, "BTD")
for k in range(1, 6):
    v = SWA_FRONT + (SWA_V1 - SWA_FRONT) * k / 6
    gl.box(SWL_U0 - 0.08, SWL_U0, v - 0.04, v + 0.04, g_sw, SWA_SOFFIT, RAIL, "FBL")
gl.box(SWL_U0 - 0.08, SWL_U0, SWA_FRONT, SWA_V1, g_sw + 2.4, g_sw + 2.48, RAIL, "LTD")
emit("F_SWA_Glazing", gl, Matrix.Identity(4), "WINDOW_DETAIL", collide=False)
# panel joints on the box (running-bond grey panels ~1.45 m tall): thin dark reveals on the south + west faces
pj = MB(mapf=GM)
z = SWA_SOFFIT + 1.45
while z < Z_RIM - 0.3:
    pj.box(SWC_U0, SWC_U1, SWA_V0 - 0.015, SWA_V0, z - 0.015, z + 0.015, RAIL, "BT")
    z += 1.45
for k in range(1, 3):
    u = SWC_U0 + (SWC_U1 - SWC_U0) * k / 3
    pj.box(u - 0.015, u + 0.015, SWA_V0 - 0.015, SWA_V0, SWA_SOFFIT, Z_RIM - 0.1, RAIL, "BLR")
emit("F_SWA_PanelJoints", pj, Matrix.Identity(4), "WINDOW_DETAIL", collide=False)
# brown standing-seam centre roof: seams along the slope every 0.5 m, flashing on the rims
rf = MB(mapf=GM)
z0c, dzdu, dzdv, uref, vref = NS["SWA_C"]
zc = lambda v: z0c + dzdv * (v - vref)


def seam(u, h=0.05, wdt=0.04):
    a, b = SWA_V0, SWA_V1
    rf.face([(u - wdt / 2, a, zc(a) + h), (u + wdt / 2, a, zc(a) + h), (u + wdt / 2, b, zc(b) + h),
             (u - wdt / 2, b, zc(b) + h)], (0, 0, 1), "MAT_MetalRoofBrown")
    for sgn in (-1, 1):
        uu = u + sgn * wdt / 2
        rf.face([(uu, a, zc(a)), (uu, b, zc(b)), (uu, b, zc(b) + h), (uu, a, zc(a) + h)], (sgn, 0, 0),
                "MAT_MetalRoofBrown")


nse = 0
u = SWC_U0 + 0.5
while u < SWC_U1 - 0.2:
    seam(u)
    u += 0.5
    nse += 1
for (a, b) in ((SWA_U0, SWC_U0), (SWC_U1, SWA_U1)):
    rf.box(a, b, SWA_V0 - 0.05, SWA_V0 + 0.3, Z_RIM, Z_RIM + 0.12, PANEL, "FBTLR")
rf.box(SWA_U0 - 0.05, SWA_U0 + 0.3, SWA_V0 + 0.3, SWA_V1, Z_RIM, Z_RIM + 0.12, PANEL, "FBTLR")
emit("R_SWA_RoofSeams", rf, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
COUNT["SWA"] = {"seams": nse, "soffit": SWA_SOFFIT, "grade": round(g_sw, 2)}

# ================================================================== NORTH wing: bright blue panel cladding
NWU0, NWU1, NWV0, NWV1 = NS["NW_U0"], NS["NW_U1"], NS["NW_V0"], NS["NW_V1"]
z0n, _, dzv, _, vr = NS["NW_ROOF"]
z_eave_n = z0n + dzv * (NWV1 - vr)
bl = MB(mapf=GM)
gN = min(guv(u, NWV1 + 1) for u in (NWU0, (NWU0 + NWU1) / 2, NWU1)) - 0.3
CL = 0.05
bl.box(NWU0 - CL, NWU1, NWV1, NWV1 + CL, gN, z_eave_n, BLUE, "FTL")
zw0, zw1 = z0n + dzv * (WW_VN - vr), z_eave_n
bl.face([(NWU0 - CL, WW_VN, gN), (NWU0 - CL, NWV1 + CL, gN), (NWU0 - CL, NWV1 + CL, zw1), (NWU0 - CL, WW_VN, zw0)],
        (-1, 0, 0), BLUE)
bl.face([(NWU0 - CL, WW_VN, zw0), (NWU0 - CL, NWV1 + CL, zw1), (NWU0, NWV1 + CL, zw1), (NWU0, WW_VN, zw0)],
        (0, 0, 1), BLUE)
emit("F_NorthWing_Cladding", bl, Matrix.Identity(4), "FACADE_NORTH")
fl = MB(mapf=GM)                                          # white top flashing + panel joints
fl.box(NWU0 - CL - 0.03, NWU1, NWV1 - 0.3, NWV1 + CL + 0.03, z_eave_n, z_eave_n + 0.12, FRAME, "FBTLR")
for z in (gN + 0.3 + 2.4, gN + 0.3 + 4.8):
    fl.box(NWU0 - CL, NWU1, NWV1 + CL, NWV1 + CL + 0.01, z - 0.02, z + 0.02, RAIL, "FT")
u = NWU0 + 2.4
nj = 0
while u < NWU1 - 0.5:
    fl.box(u - 0.02, u + 0.02, NWV1 + CL, NWV1 + CL + 0.01, gN, z_eave_n, RAIL, "FLR")
    u += 2.4
    nj += 1
emit("F_NorthWing_Joints", fl, Matrix.Identity(4), "WINDOW_DETAIL", collide=False)
# SIGN_2: the long white lettered band across the blue face (Google 3D from the N; wording not legible) (fix 4)
sg2 = MB(mapf=GM)
sg2.box(344.5, 364.5, NWV1 + CL, NWV1 + CL + 0.03, 26.30, 27.30, FRAME, "FTDLR")
emit("SIGN_2", sg2, Matrix.Identity(4), "FACADE_NORTH", collide=False,
     text="(white lettered band on the north wing's blue face; wording not legible in the imagery)")

# ================================================================== COURTYARD faces (surface-mounted windows)
FL = win_mod(WW_W, WW_H, 2, None, gw=0.015, tag="C")
FL1 = win_mod(WW_W, 2.1, 2, 1.5, gw=0.015, tag="C1")
court = [
    ("C_BAR", (NS["CTE_U0"], NS["SB_V1"]), (NS["WW_U1"], NS["SB_V1"]), SILLS, FL, WW_H),      # bar north face
    ("C_WW", (NS["WW_U1"], NS["SB_V1"]), (NS["WW_U1"], NS["CT_V0"]), SILLS, FL, WW_H),       # west wing east face
    ("C_CT", (NS["WW_U1"], NS["CT_V0"]), (NS["CTE_U0"], NS["CT_V0"]), (25.40,), FL1, 2.1),   # court strip south face
    ("C_CTE", (NS["CTE_U0"], NS["CT_V0"]), (NS["CTE_U0"], NS["CTE_V0"]), (25.40,), FL1, 2.1),
]
for nm, p0, p1, sills, mod, hh in court:
    w = Wall(nm, p0, p1, "FACADE_COURT")
    cs, _ = bays(0.3, w.L - 0.3, 3.05)
    for i, sill in enumerate(sills):
        win_row(w, f"R{i + 1}", cs, WW_W, sill, sill + hh, mod, holes=False)
        w.trim.box(0, w.L, 0, 0.04, sill - 0.12, sill, STONE, "FTDLR")
    w.out()
    COUNT[nm] = {"bays": len(cs), "rows": len(sills)}

# ================================================================== ROOFS: bar copings, roof mechanical, other copings
SB_U0, SB_V1 = NS["SB_U0"], NS["SB_V1"]
rc = MB(mapf=GM)
ZE = NS["Z_SB_EDGE"]
rc.box(SB_U0 - 0.05, SB_U0 + 0.35, V_SB0 + D, SB_V1, ZE, ZE + 0.1, STONE, "FBTDLR")            # west
rc.box(SB_U0 - 0.05, U_SB1, SB_V1 - 0.35, SB_V1 + 0.05, ZE, ZE + 0.1, STONE, "FBTDLR")         # north (court)
rc.box(U_SB1 - 0.35, U_SB1 + 0.05, TW_V1, SB_V1 - 0.35, ZE - 0.1, ZE, STONE, "FBTDLR")         # east (over the lobby)
rc.box(U_SB1 - 0.35, U_SB1 + 0.05, V_SB0 + D, TW_V0 + D, ZE, ZE + 0.1, STONE, "FBTDLR")        # notch return
# copings on the lower flat roofs (exposed edges only)
Z_E9, Z_CT = NS["Z_E9"], NS["Z_CT"]
rc.box(NS["E9_U1"] - 0.3, NS["E9_U1"] + 0.03, SB_V1, NS["SEAM_V"], Z_E9, Z_E9 + 0.1, STONE, "FBTDLR")
rc.box(NS["E9_U0"] - 0.03, NS["E9_U0"] + 0.3, -376.5, NS["SEAM_V"], Z_E9, Z_E9 + 0.1, STONE, "FBTDLR")
rc.box(NS["WW_U1"], NS["CTE_U0"], NS["CT_V0"] - 0.03, NS["CT_V0"] + 0.3, Z_CT, Z_CT + 0.1, STONE, "FBTDLR")
rc.box(NS["CTE_U0"] - 0.03, NS["CTE_U0"] + 0.3, NS["CTE_V0"], NS["CT_V0"], NS["Z_CTE"], NS["Z_CTE"] + 0.1, STONE,
       "FBTDLR")
emit("R_Copings", rc, Matrix.Identity(4), "ROOFS")
# rooftop mechanical housing on the bar: louvre bands on its long sides, a door on the east end
hu0, hu1, hv0, hv1, hz = NS["HVAC"]
mh = MB(mapf=GM)
for vv, sgn in ((hv0 - 0.03, -1), (hv1 + 0.03, 1)):
    mh.rect_w(hu0 + 0.4, hu1 - 0.4, NS["Z_SB"] + 0.5, hz - 0.35, vv, sgn, LOUVRE)
    for k in range(6):
        z = NS["Z_SB"] + 0.6 + k * (hz - 0.45 - NS["Z_SB"] - 0.6) / 5
        mh.box(hu0 + 0.4, hu1 - 0.4, min(vv, vv + sgn * 0.06), max(vv, vv + sgn * 0.06), z - 0.02, z + 0.02, LOUVRE,
               "FBT")
mh.face([(hu1 + 0.03, hv0 + 0.6, NS["Z_SB"] + 0.05), (hu1 + 0.03, hv0 + 1.5, NS["Z_SB"] + 0.05),
         (hu1 + 0.03, hv0 + 1.5, NS["Z_SB"] + 2.1), (hu1 + 0.03, hv0 + 0.6, NS["Z_SB"] + 2.1)], (1, 0, 0), RAIL)
mh.box(hu0 - 0.05, hu1 + 0.05, hv0 - 0.05, hv1 + 0.05, hz - 0.12, hz + 0.04, FRAME, "FBTDLR")
emit("R_RoofMech_Louvres", mh, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
# small roof vents on the bar membrane (top-down imagery: a few small boxes)
vn = MB(mapf=GM)
for (u, v) in ((355.0, -390.0), (362.0, -387.0), (368.5, -391.0), (351.0, -383.0)):
    vn.box(u - 0.35, u + 0.35, v - 0.35, v + 0.35, NS["Z_SB"] - 0.05, NS["Z_SB"] + 0.55, PANEL, "FBTLR")
emit("R_Vents", vn, Matrix.Identity(4), "ROOFS")
# N-S expansion-joint curb across the bar roof just east of the mechanical box (Google 3D from S and N) (fix 8)
SB_V0_, SB_IN_, SB_SL = NS["SB_V0"], NS["SB_IN"], NS["SB_SLOPE"]


def z_bar(v):
    lo, hi = SB_V0_ + SB_IN_, SB_V1 - SB_IN_
    if v < lo:
        return min(NS["Z_SB"] + SB_SL * (lo - v), ZE + 0.05)
    if v > hi:
        return min(NS["Z_SB"] + SB_SL * (v - hi), ZE)
    return NS["Z_SB"]


cb = MB(mapf=GM)
CU0, CU1, CH = 351.85, 352.15, 0.20
vs_c = [V_SB0 + D + 0.4, SB_V0_ + SB_IN_, SB_V1 - SB_IN_, SB_V1 - 0.4]
for va, vb in zip(vs_c, vs_c[1:]):
    za, zb = z_bar(va), z_bar(vb)
    cb.face([(CU0, va, za + CH), (CU1, va, za + CH), (CU1, vb, zb + CH), (CU0, vb, zb + CH)], (0, 0, 1),
            "MAT_RoofMembrane")
    for uu, sg in ((CU0, -1), (CU1, 1)):
        cb.face([(uu, va, za - 0.02), (uu, vb, zb - 0.02), (uu, vb, zb + CH), (uu, va, za + CH)], (sg, 0, 0),
                "MAT_RoofMembrane")
for vv, sg in ((vs_c[0], -1), (vs_c[-1], 1)):
    zz = z_bar(vv)
    cb.face([(CU0, vv, zz - 0.02), (CU1, vv, zz - 0.02), (CU1, vv, zz + CH), (CU0, vv, zz + CH)], (0, sg, 0),
            "MAT_RoofMembrane")
emit("R_ExpansionCurb", cb, Matrix.Identity(4), "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------ report + save
tot = 0
per = {}
model = bpy.data.collections[PARENT]
deps = bpy.context.evaluated_depsgraph_get()


def tri_count(o):
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    ev.to_mesh_clear()
    return n


for c in [model] + list(model.children):
    n = sum(tri_count(o) for o in c.objects if o.type == "MESH" and not o.hide_render)
    per[c.name] = (len(c.objects), n)
    tot += n
for o in model.all_objects:
    if o.type == "MESH" and not o.data.uv_layers:
        box_uv(o.data)
used = sorted({s.material.name for o in model.all_objects if o.type == "MESH" for s in o.material_slots if s.material})
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("COUNT", json.dumps(COUNT))
print("MATERIALS", len(used), used)
bpy.ops.wm.save_mainfile()
