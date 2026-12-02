"""Smith Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/facades.py

Rebuilds SMITH_HALL > SMITH_HALL_FACADE_{SOUTH,NORTH,WEST,EAST}, SMITH_HALL_ROOFS, SMITH_HALL_DETAIL
and saves the .blend. Plan numbers are in the building grid G (TH = 2.5 deg), the same as massing.py.
Each wall is a frame (u along the wall, w outward, z up); w = 0 is the lidar wall line.

Massing edits (idempotent: geometry is rebuilt from the constants on every run):
  - M_MainBlock is rebuilt inset by the skin depth D = 0.30 on all four sides, with the south entrance
    vestibule (2.4 x 1.6 m, 3.0 m high) cut out of it, so the recessed door is walkable and visible;
  - materials renamed to the shared hero vocabulary: MAT_BuffBrick (Hamburg's brick), MAT_CopperRoof
    (Hamburg's green standing-seam colour), fascia/gutter MAT_DarkBronze, eave soffit MAT_Soffit,
    ventilator housings MAT_VentWhite.
Street-level evidence (Google Street View Sep 2023 from the south path, Jul 2007 from the west lane,
Dec 2012 photosphere on the south path; viewed only, never saved): TWO storeys (not three), pale buff brick,
dark-green 3-light windows with a transom and cast-stone sills, narrow single windows at both ends of the
long faces, a recessed white vestibule entrance on the south face (4th bay from the west) with globe sconces
and a dark "Smith Hall / 4802 Forbes Ave." panel, a service door with a ramp at the south end of the west wall,
dark-bronze downspouts. See NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
PARENT = "SMITH_HALL"
TH = 2.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.30                      # brick skin depth (window reveal)

# ---- from massing.py (lidar)
EAVE = dict(u0=-36.60, u1=19.42, v0=-124.18, v1=-104.46)
WALL = (-35.50, 18.32, -123.10, -105.60)          # u0, u1, v0, v1
ROOF_LIFT = 0.05
Z_EAVE = 12.70 + ROOF_LIFT
Z_SOFFIT = Z_EAVE - 0.25
Z_RIDGE = 15.97 + ROOF_LIFT
RIDGE = dict(u0=-27.72, u1=10.59, v=-114.34)


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/smith_hall/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


# names/colours shared with the other heroes (Hamburg Hall is the same campus group)
mat("MAT_BuffBrick", (0.80, 0.72, 0.56), 0.85)                     # pale buff brick (Street View 2023: near-cream)
mat("MAT_CopperRoof", (0.08, 0.30, 0.22), 0.45, 0.5)               # green standing-seam metal (Hamburg's reviewed colour)
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)                         # eave soffit
mat("MAT_DarkBronze", (0.11, 0.095, 0.08), 0.5, 0.3)               # gutter/fascia, downspouts
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)                     # window sills, chimney cap
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)        # old dark sash glass (as Hamburg)
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)               # dark green window frames
mat("MAT_DoorGreen", (0.12, 0.24, 0.19), 0.5)                      # green metal doors
mat("MAT_Plaster", (0.86, 0.85, 0.81), 0.9)                        # white vestibule reveals / ceiling
mat("MAT_QuarryTile", (0.42, 0.16, 0.11), 0.8)                     # red tile vestibule floor
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)
mat("MAT_SignMaroon", (0.45, 0.10, 0.12), 0.5)                     # CMU red logo tag
mat("MAT_LampGlobe", (0.90, 0.90, 0.86), 0.3)
mat("MAT_VentWhite", (0.80, 0.80, 0.78), 0.5, 0.3)                 # louvred ventilator housings (imagery: white)
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.3)
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)
# pass 4 (review fixes)
mat("MAT_BuffBrickSoldier", (0.70, 0.61, 0.46), 0.88)              # soldier-bond spandrel panels (a shade darker, W pano 2020)
mat("MAT_FlueSteel", (0.56, 0.57, 0.57), 0.45, 0.6)                # round galvanised flue (N obliques)
mat("MAT_VentBronze", (0.20, 0.14, 0.09), 0.55, 0.3)               # the two brown ridge housings (Google top-down)
mat("MAT_SignGreen", (0.04, 0.24, 0.13), 0.5)                      # CMU wayfinding sign green


# ------------------------------------------------------------------ mesh builder (wall-local (u, w, z))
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

    def cyl(s, u, w, r, z0, z1, m, seg=8, caps=(False, False)):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if caps[0]:
            s.face([(p[0], p[1], z0) for p in pts], (0, 0, -1), m)
        if caps[1]:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)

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
        box_uv(me)
        me.update()
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m, in the mesh's local frame."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


# ------------------------------------------------------------------ collections
COLLS = {}
KEYS = {"SOUTH": "SMITH_HALL_FACADE_SOUTH", "NORTH": "SMITH_HALL_FACADE_NORTH", "WEST": "SMITH_HALL_FACADE_WEST",
        "EAST": "SMITH_HALL_FACADE_EAST", "ROOFS": "SMITH_HALL_ROOFS", "DETAIL": "SMITH_HALL_DETAIL"}


def coll(key):
    name = KEYS[key]
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    for name in KEYS.values():
        c = bpy.data.collections.get(name)
        if c is not None:
            for o in list(c.objects):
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


def place(name, me, M, u, w, z, key, count=1, pitch=0.0, collide=False):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ walls
class Wall:
    def __init__(s, name, side):
        u0, u1, v0, v1 = WALL
        s.name, s.side = name, side
        p0, p1 = {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
                  "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.trim, s.det = MB(), MB(), MB()
        zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.5, 0)
            zz.append(gz(p.x, p.y))
        s.zz = zz
        s.zmin = min(zz)
        s.grade = sorted(zz)[len(zz) // 2]
        s.zbot = s.zmin - 1.0

    def g_at(s, u, out=1.5):
        p = s.M @ V(u, out, 0)
        return gz(p.x, p.y)


def skin(mb, ua, ub, z0, z1, holes, d=D, m="MAT_BuffBrick"):
    """Brick skin, outer face w=0, d thick, rectangular holes (u0,u1,za,zb,opts) with reveals.
    A hole with opts {"panel": mat} is not an opening: it is a flush face of another material (spandrel panel)."""
    zs = sorted({z0, z1} | {h[2] for h in holes} | {h[3] for h in holes})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in holes if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for h in holes:
        a, b, za, zb = h[:4]
        o = h[4] if len(h) > 4 else {}
        if o.get("panel"):
            mb.rect_w(a, b, za, zb, 0.0, 1, o["panel"])
            continue
        jm = o.get("jamb", m)
        dd = o.get("depth", d)
        mb.face([(a, 0, za), (a, -dd, za), (a, -dd, zb), (a, 0, zb)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -dd, za), (b, -dd, zb), (b, 0, zb)], (-1, 0, 0), jm)
        if o.get("sill", "MAT_CastStone"):
            mb.rect_z(a, b, 0, -dd, za, 1, o.get("sill", "MAT_CastStone"))
        mb.rect_z(a, b, 0, -dd, zb, -1, o.get("head", m))
    mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


# ------------------------------------------------------------------ window modules (linked mesh data)
GW = -0.20      # glass plane (reveal depth from the brick face)


def win_module(Wd, H, cols):
    """Window in hole-local coords u 0..Wd, z 0..H. cols = list of light widths as fractions (sum 1);
    a transom 0.55 m below the head across all lights; frame bars 0.07 proud of the glass; cast-stone sill nose."""
    key = f"FAC_Win_{Wd:.2f}x{H:.2f}_{len(cols)}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    g, F = "MAT_Glass", "MAT_WindowFrameGreen"
    wf, wb = GW + 0.07, GW
    fw = 0.08
    mb.rect_w(0, Wd, 0, H, GW, 1, g)

    def bar(u0, u1, z0, z1, wfront=wf):
        mb.box(u0, u1, wb, wfront, z0, z1, F, "FTDLR")
    bar(0, Wd, H - fw, H)
    bar(0, Wd, 0, fw)
    bar(0, fw, fw, H - fw)
    bar(Wd - fw, Wd, fw, H - fw)
    acc = 0.0
    for c in cols[:-1]:
        acc += c
        u = Wd * acc
        bar(u - 0.035, u + 0.035, fw, H - fw, wf - 0.01)
    zt = H - 0.55
    bar(fw, Wd - fw, zt - 0.04, zt + 0.04, wf - 0.01)
    mb.box(-0.06, Wd + 0.06, 0.0, 0.05, -0.10, 0.0, "MAT_CastStone", "FTDLR")   # sill nose
    me = mb.mesh(key)
    MODS[key] = me
    return me


WIDE = dict(Wd=2.30, cols=[0.25, 0.5, 0.25])     # narrow casement | wide fixed | narrow casement
NARROW = dict(Wd=0.90, cols=[1.0])
WIN_H = 2.45                                      # review #6: h/w 1.07-1.1 in the 2020 W / 2023 S panos (was 2.30)
ROWS = dict(lo=1.15, up=5.20)                     # sill heights above the building DATUM (two storeys, 4.05 floor-to-floor)

# long faces: narrow window 1.6 m from each corner, 14 wide bays of 3.40 m between (3.10 .. 50.70)
LONG_BAY = 3.40
LONG_N = 14
LONG_START = 3.10
ENTRANCE_BAY = 3                                   # 4th bay from the west on the south face
END_PITCH = 3.35                                   # review #1/#2: end walls = narrow | 4 wide bays at 3.35 | narrow (2020 W pano)
NAR_IN = 1.6                                       # narrow-window centre from each corner (all faces)


def long_centres(L):
    return [LONG_START + LONG_BAY * (k + 0.5) for k in range(LONG_N)]


def end_centres(L):
    return [END_PITCH * (k + 0.5) + (L - 4 * END_PITCH) / 2 for k in range(4)]


def spandrels(us, Wd, holes):
    """review #8: soldier-bond spandrel panel between the lower head and the upper sill of every wide bay."""
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, DATUM + ROWS["lo"] + WIN_H, DATUM + ROWS["up"], {"panel": "MAT_BuffBrickSoldier"}))


def window_row(w, key, tag, us, spec, z0, holes):
    Wd = spec["Wd"]
    us = sorted(us)
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, z0, z0 + WIN_H, {}))
    me = win_module(Wd, WIN_H, spec["cols"])
    runs, cur = [], [us[0]]
    for u in us[1:]:
        if len(cur) == 1 or abs((u - cur[-1]) - (cur[1] - cur[0])) < 1e-3:
            cur.append(u)
        else:
            runs.append(cur)
            cur = [u]
    runs.append(cur)
    for k, run in enumerate(runs):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"FAC_{w.name}_{tag}_{k}", me, w.M, run[0] - Wd / 2, 0, z0, key, len(run), pitch)


def downspouts(w, us, over):
    """vertical pipe on the wall, gooseneck under the soffit out to the gutter at the eave line (review #12),
    shoe at grade. over = eave overhang of this wall (gutter sits 0.01..0.14 inside the eave line)."""
    zg0 = Z_EAVE - 0.25 - 0.14 + 0.10
    zl0, zl1 = Z_SOFFIT - 0.30, Z_SOFFIT - 0.18
    for u in us:
        w.det.box(u - 0.06, u + 0.06, 0.0, 0.11, w.zbot + 0.6, zl0, "MAT_DarkBronze", "FTLR")
        w.det.box(u - 0.06, u + 0.06, 0.0, over - 0.05, zl0, zl1, "MAT_DarkBronze", "FTDLR")
        w.det.box(u - 0.05, u + 0.05, over - 0.13, over - 0.04, zl1, zg0 + 0.02, "MAT_DarkBronze", "FBLR")
        w.det.box(u - 0.06, u + 0.06, 0.0, 0.30, w.g_at(u, 0.2) + 0.05, w.g_at(u, 0.2) + 0.30, "MAT_DarkBronze", "FTLR")


# ------------------------------------------------------------------ massing edits
def ground_min_wall():
    o = bpy.data.objects["M_MainBlock"]
    return min((o.matrix_world @ v.co).z for v in o.data.vertices)


VEST = None   # (u0, u1, depth, z0, z1) on the south face, set below


def rebuild_main_block(z0):
    o = bpy.data.objects["M_MainBlock"]
    u0, u1, v0, v1 = WALL
    u0, u1, v0, v1 = u0 + D, u1 - D, v0 + D, v1 - D
    bm = bmesh.new()
    ring = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, Z_SOFFIT + 0.05)) for x, y in ring]
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    me = bpy.data.meshes.new("M_MainBlock_tmp")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials["MAT_BuffBrick"])
    me.materials.append(bpy.data.materials["MAT_Plaster"])
    old = o.data
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    # vestibule notch (boolean with a cutter carrying MAT_Plaster -> the notch faces are plaster)
    a, b, dep, za, zb = VEST
    cu0, cu1 = WALL[0] + a, WALL[0] + b
    cv0, cv1 = WALL[2] - 0.5, WALL[2] + dep
    cb = bmesh.new()
    r = [W(cu0, cv0), W(cu1, cv0), W(cu1, cv1), W(cu0, cv1)]
    lo = [cb.verts.new((x, y, za)) for x, y in r]
    hi = [cb.verts.new((x, y, zb)) for x, y in r]
    cb.faces.new(lo[::-1])
    cb.faces.new(hi)
    for i in range(4):
        cb.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    cme = bpy.data.meshes.new("CUT_Vest")
    cb.to_mesh(cme)
    cb.free()
    cme.materials.append(bpy.data.materials["MAT_Plaster"])
    cut = bpy.data.objects.new("CUT_Vest", cme)
    bpy.context.scene.collection.objects.link(cut)
    md = o.modifiers.new("Vest", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.object = cut
    md.solver = "EXACT"
    md.material_mode = "TRANSFER"
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.remove(md)
    tmp = o.data
    o.data = new
    new.name = "M_MainBlock"
    if tmp.users == 0:
        bpy.data.meshes.remove(tmp)
    bpy.data.objects.remove(cut, do_unlink=True)
    bpy.data.meshes.remove(cme)
    # vestibule floor = red quarry tile
    qi = list(new.materials).index(bpy.data.materials["MAT_Plaster"])
    if "MAT_QuarryTile" not in new.materials:
        new.materials.append(bpy.data.materials["MAT_QuarryTile"])
    ti = list(new.materials).index(bpy.data.materials["MAT_QuarryTile"])
    for p in new.polygons:
        if p.material_index == qi and p.normal.z > 0.9:
            p.material_index = ti
    box_uv(new)
    o["cm_part"] = "massing"


def swap_mat(o, old, new):
    me = o.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name == old:
            me.materials[i] = bpy.data.materials[new]


def massing_edits(z0):
    rebuild_main_block(z0)
    hr = bpy.data.objects["M_HipRoof"]
    me = hr.data
    swap_mat(hr, "MAT_MetalRoof", "MAT_CopperRoof")
    swap_mat(hr, "MAT_Trim", "MAT_DarkBronze")       # fascia = the dark gutter line seen at street level
    if "MAT_Soffit" not in [m.name for m in me.materials]:
        me.materials.append(bpy.data.materials["MAT_Soffit"])
    si = [m.name for m in me.materials].index("MAT_Soffit")
    for p in me.polygons:
        if p.normal.z < -0.9:
            p.material_index = si
    box_uv(me)
    for o in bpy.data.collections["SMITH_HALL_MASSING"].objects:
        swap_mat(o, "MAT_MetalPanel", "MAT_VentWhite")
        swap_mat(o, "MAT_Brick", "MAT_BuffBrick")
        if o.name != "M_HipRoof" and o.name != "M_MainBlock":
            box_uv(o.data)
    for n in ("MAT_Brick", "MAT_MetalRoof", "MAT_Trim", "MAT_MetalPanel"):
        m = bpy.data.materials.get(n)
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)


# ================================================================== build
clear_colls()
Z0 = ground_min_wall()
SIGNS = []
REPORT = {}
# review #11: one building datum for every window row on all four faces (floors are level inside).
# It is the mean of the four walls' median grades (S 3.92, N 4.01, W 3.99, E 4.04 -> 3.99).
_g = {s: Wall(s, s).grade for s in "SNWE"}
DATUM = round(sum(_g.values()) / 4, 2)
REPORT["grades"] = {k: round(v, 2) for k, v in _g.items()}
REPORT["DATUM"] = DATUM
Z_LO, Z_UP = DATUM + ROWS["lo"], DATUM + ROWS["up"]


def sloped_bar(mb, u0, u1, w0, w1, z0, z1, m):
    """bar whose bottom runs from (u0, z0) to (u1, z1), 0.05 high, w0..w1 deep (ramp handrail)."""
    h = 0.05
    mb.face([(u0, w1, z0), (u1, w1, z1), (u1, w1, z1 + h), (u0, w1, z0 + h)], (0, 1, 0), m)
    mb.face([(u0, w0, z0), (u1, w0, z1), (u1, w0, z1 + h), (u0, w0, z0 + h)], (0, -1, 0), m)
    mb.face([(u0, w0, z0 + h), (u1, w0, z1 + h), (u1, w1, z1 + h), (u0, w1, z0 + h)], (0, 0, 1), m)
    mb.face([(u0, w0, z0), (u1, w0, z1), (u1, w1, z1), (u0, w1, z0)], (0, 0, -1), m)


def slab(mb, u0, u1, w1, zb, zt0, zt1, m):
    """solid against the wall (w 0..w1) from zb up to a top that slopes from zt0 at u0 to zt1 at u1."""
    mb.face([(u0, 0, zt0), (u1, 0, zt1), (u1, w1, zt1), (u0, w1, zt0)], (0, 0, 1), m)
    mb.face([(u0, w1, zb), (u1, w1, zb), (u1, w1, zt1), (u0, w1, zt0)], (0, 1, 0), m)
    mb.face([(u0, 0, zb), (u0, w1, zb), (u0, w1, zt0), (u0, 0, zt0)], (-1, 0, 0), m)
    mb.face([(u1, 0, zb), (u1, w1, zb), (u1, w1, zt1), (u1, 0, zt1)], (1, 0, 0), m)


# ---------------- south (main) face: west -> east
w = Wall("S", "S")
REPORT["S_grade"] = (round(w.zmin, 2), round(w.grade, 2))
holes = []
cs = long_centres(w.L)
ent_u = cs[ENTRANCE_BAY]
VEST = (ent_u - 1.2, ent_u + 1.2, 1.6, None, None)
g_ent = round(max(w.g_at(ent_u + du, 1.0) for du in (-1.0, 0.0, 1.0)), 2)
z_floor = g_ent + 0.05
VEST = (ent_u - 1.2, ent_u + 1.2, 1.6, z_floor, z_floor + 3.0)
REPORT["S_entrance"] = dict(u_local=round(ent_u, 2), floor=z_floor)
for tag, zs in (("Lo", Z_LO), ("Up", Z_UP)):
    us = [u for k, u in enumerate(cs) if not (tag == "Lo" and k == ENTRANCE_BAY)]
    window_row(w, "SOUTH", f"Win{tag}", us, WIDE, zs, holes)
    window_row(w, "SOUTH", f"Nar{tag}", [NAR_IN, w.L - NAR_IN], NARROW, zs, holes)
spandrels(cs, WIDE["Wd"], holes)
# review #7: the skin-depth floor strip of the vestibule mouth is quarry tile (was None -> 0.30 m slot)
holes.append((VEST[0], VEST[1], VEST[3], VEST[4], {"depth": D, "jamb": "MAT_Plaster", "head": "MAT_Plaster", "sill": "MAT_QuarryTile"}))
skin(w.mb, 0, w.L, w.zbot, Z_SOFFIT, holes)
downspouts(w, [2.85, VEST[1] + 0.45, 37.1, w.L - 2.85], WALL[2] - EAVE["v0"])
# vestibule back wall (review #9, 2023 pano): glazed sidelight WEST, door leaf with a vision panel EAST
dep = VEST[2]
a, b = VEST[0], VEST[1]
vb = MB()
vb.box(a + 0.55, a + 1.03, -dep, -dep + 0.03, z_floor + 0.05, z_floor + 2.20, "MAT_Glass", "F")     # sidelight glass
vb.box(a + 1.03, a + 1.10, -dep, -dep + 0.06, z_floor, z_floor + 2.28, "MAT_DoorGreen", "FLR")      # frame mullion
vb.box(a + 1.10, a + 2.10, -dep, -dep + 0.04, z_floor, z_floor + 2.20, "MAT_DoorGreen", "FTDLR")      # door leaf
vb.box(a + 1.48, a + 1.78, -dep, -dep + 0.048, z_floor + 1.25, z_floor + 1.95, "MAT_Glass", "F")    # vision panel
vb.box(a + 0.50, a + 2.15, -dep, -dep + 0.06, z_floor + 2.20, z_floor + 2.28, "MAT_DoorGreen", "FTD")  # head
vb.box(a + 2.10, a + 2.15, -dep, -dep + 0.06, z_floor, z_floor + 2.20, "MAT_DoorGreen", "FL")
vb.box(a + 0.50, a + 0.55, -dep, -dep + 0.06, z_floor, z_floor + 2.20, "MAT_DoorGreen", "FR")
vb.box(a + 1.22, a + 1.27, -dep + 0.04, -dep + 0.10, z_floor + 0.95, z_floor + 1.10, "MAT_RailSteel", "FTDLR")  # pull
emit("FAC_S_EntranceDoor", vb, w.M, "SOUTH", collide=False)
for uu in (a - 0.35, b + 0.35):            # globe wall sconces either side of the opening
    w.det.box(uu - 0.04, uu + 0.04, 0.0, 0.22, z_floor + 2.62, z_floor + 2.70, "MAT_WindowFrameGreen", "FTDLR")
    w.det.cyl(uu, 0.28, 0.15, z_floor + 2.45, z_floor + 2.80, "MAT_LampGlobe", seg=8, caps=(True, True))
# SIGN_1: dark panel left (west) of the opening: "Smith Hall / 4802 Forbes Ave." + CMU red tag
sg = MB()
su0, su1 = a - 1.55, a - 0.45
sz0, sz1 = z_floor + 1.30, z_floor + 1.80
sg.box(su0, su1, 0.0, 0.03, sz0, sz1, "MAT_SignPanel", "FTDLR")
sob = emit("SIGN_1", sg, w.M, "SOUTH", collide=False)
sob["text"] = "Smith Hall\n4802 Forbes Ave.\nCarnegie Mellon University"
SIGNS.append(sob.name)
w.det.box(su1 - 0.19, su1 - 0.04, 0.03, 0.035, sz1 - 0.18, sz1 - 0.04, "MAT_SignMaroon", "F")
emit("FAC_S_Skin", w.mb, w.M, "SOUTH")
emit("FAC_S_Detail", w.det, w.M, "DETAIL", collide=False)
WS = w

# ---------------- north (courtyard) face: east -> west (local u from the NE corner)
# review #3: courtyard door with a light surround in the lower row, bay k = 2 from the NE corner (Google 3D, h 180)
w = Wall("N", "N")
REPORT["N_grade"] = (round(w.zmin, 2), round(w.grade, 2))
holes = []
cs = long_centres(w.L)
N_DOOR_BAY = 2
nd_u = cs[N_DOOR_BAY]
g_nd = round(max(w.g_at(nd_u + du, 1.0) for du in (-0.8, 0.0, 0.8)), 2)
z_nd = g_nd + 0.05
ND_W, ND_H = 1.80, 2.40
REPORT["N_door"] = dict(u_local=round(nd_u, 2), sill=round(z_nd, 2), world=[round(c, 2) for c in (w.M @ V(nd_u, 0, 0))[:2]])
for tag, zs in (("Lo", Z_LO), ("Up", Z_UP)):
    us = [u for k, u in enumerate(cs) if not (tag == "Lo" and k == N_DOOR_BAY)]
    window_row(w, "NORTH", f"Win{tag}", us, WIDE, zs, holes)
    window_row(w, "NORTH", f"Nar{tag}", [NAR_IN, w.L - NAR_IN], NARROW, zs, holes)
spandrels(cs, WIDE["Wd"], holes)
holes.append((nd_u - ND_W / 2, nd_u + ND_W / 2, z_nd, z_nd + ND_H, {"sill": "MAT_Concrete"}))
skin(w.mb, 0, w.L, w.zbot, Z_SOFFIT, holes)
downspouts(w, [2.85, 16.7, 37.1, w.L - 2.85], EAVE["v1"] - WALL[3])
nd = MB()
u0d, u1d = nd_u - ND_W / 2, nd_u + ND_W / 2
nd.rect_w(u0d, u1d, z_nd, z_nd + ND_H, -0.20, 1, "MAT_DoorGreen")                                   # pair of leaves
nd.box(nd_u - 0.03, nd_u + 0.03, -0.20, -0.17, z_nd, z_nd + ND_H, "MAT_DoorGreen", "FLR")           # meeting stiles
for du in (-0.18, 0.13):
    nd.box(nd_u + du, nd_u + du + 0.05, -0.20, -0.14, z_nd + 0.95, z_nd + 1.10, "MAT_RailSteel", "FTDLR")
for uv0 in (u0d + 0.25, nd_u + 0.25):                                                                  # vision panels
    nd.rect_w(uv0, uv0 + 0.40, z_nd + 1.30, z_nd + 2.05, -0.192, 1, "MAT_Glass")
emit("FAC_N_Door", nd, w.M, "NORTH", collide=False)
# cast-stone surround, 0.25 wide, 5 cm proud
sw = 0.25
w.det.box(u0d - sw, u0d, 0.0, 0.05, z_nd, z_nd + ND_H, "MAT_CastStone", "FLR")
w.det.box(u1d, u1d + sw, 0.0, 0.05, z_nd, z_nd + ND_H, "MAT_CastStone", "FLR")
w.det.box(u0d - sw, u1d + sw, 0.0, 0.05, z_nd + ND_H, z_nd + ND_H + 0.30, "MAT_CastStone", "FTDLR")
emit("FAC_N_Skin", w.mb, w.M, "NORTH")
emit("FAC_N_Detail", w.det, w.M, "DETAIL", collide=False)

# ---------------- west end (service lane): local u from the NW corner (review #1, Nov 2020 W pano):
# upper  narrow | wide | wide | wide | wide | narrow ; lower narrow | wide | wide | wide | DOOR | narrow  (N -> S)
w = Wall("W", "W")
REPORT["W_grade"] = (round(w.zmin, 2), round(w.grade, 2), [round(z, 2) for z in w.zz])
holes = []
ec = end_centres(w.L)
door_u = ec[3]
g_door = round(w.g_at(door_u, 1.0), 2)
z_door = g_door + 0.03                    # review #5: flush at grade (was a 0.26 m landing block)
window_row(w, "WEST", "WinLo", ec[:3], WIDE, Z_LO, holes)
window_row(w, "WEST", "WinUp", ec, WIDE, Z_UP, holes)
for tag, zs in (("Lo", Z_LO), ("Up", Z_UP)):
    window_row(w, "WEST", f"Nar{tag}", [NAR_IN, w.L - NAR_IN], NARROW, zs, holes)
spandrels(ec, WIDE["Wd"], holes)
holes.append((door_u - 0.55, door_u + 0.55, z_door, z_door + 2.30, {"sill": "MAT_Concrete"}))
skin(w.mb, 0, w.L, w.zbot, Z_SOFFIT, holes)
db = MB()
db.box(door_u - 0.50, door_u + 0.50, -0.22, -0.18, z_door, z_door + 2.25, "MAT_DoorGreen", "FTDLR")
db.box(door_u - 0.36, door_u - 0.30, -0.18, -0.12, z_door + 0.95, z_door + 1.05, "MAT_RailSteel", "FTDLR")
emit("FAC_W_ServiceDoor", db, w.M, "WEST", collide=False)
# flush concrete pad at the door, then a walk ramp sloping south along the wall to the SW corner;
# pipe rail on the ramp's outer edge, following the slope
pu0, pu1 = door_u - 0.9, door_u + 0.9
z_end = round(w.g_at(w.L - 0.3, 0.75), 2) + 0.03
REPORT["W_door"] = dict(u_local=round(door_u, 2), grade=g_door, sill=round(z_door, 2), ramp_end=z_end,
                        world=[round(c, 2) for c in (w.M @ V(door_u, 0, 0))[:2]])
land = MB()
slab(land, pu0, pu1, 1.5, w.zbot + 0.5, z_door, z_door, "MAT_Concrete")
slab(land, pu1, w.L, 1.5, w.zbot + 0.5, z_door, z_end, "MAT_Concrete")
emit("FAC_W_Landing", land, w.M, "WEST")
rl = w.det


def ramp_z(u):
    return z_door + (z_end - z_door) * (u - pu1) / (w.L - pu1)


for uu in (pu1 + 0.05, (pu1 + w.L) / 2, w.L - 0.15):
    rl.cyl(uu, 1.42, 0.025, ramp_z(uu), ramp_z(uu) + 0.95, "MAT_RailSteel", seg=6)
sloped_bar(rl, pu1 + 0.05, w.L - 0.15, 1.395, 1.445, ramp_z(pu1 + 0.05) + 0.92, ramp_z(w.L - 0.15) + 0.92, "MAT_RailSteel")
# review #14: SIGN_2 wayfinding sign right (south) of the lower S narrow window; floodlight under the W eave
sg = MB()
s0, s1 = w.L - 1.02, w.L - 0.42
sg.box(s0, s1, 0.0, 0.03, Z_LO + 0.55, Z_LO + 1.20, "MAT_SignGreen", "FTDLR")
sob = emit("SIGN_2", sg, w.M, "WEST", collide=False)
sob["text"] = "Hamburg Hall\n♿ Accessible Entrance ←"
SIGNS.append(sob.name)
fu = ec[0]
rl.box(fu - 0.04, fu + 0.04, 0.0, 0.14, Z_SOFFIT - 0.42, Z_SOFFIT - 0.36, "MAT_DarkBronze", "FTDLR")     # arm
rl.box(fu - 0.13, fu + 0.13, 0.14, 0.34, Z_SOFFIT - 0.50, Z_SOFFIT - 0.32, "MAT_DarkBronze", "FBTLR")   # head
rl.rect_z(fu - 0.11, fu + 0.11, 0.16, 0.32, Z_SOFFIT - 0.50, -1, "MAT_LampGlobe")                        # lens
emit("FAC_W_Skin", w.mb, w.M, "WEST")
emit("FAC_W_Detail", w.det, w.M, "DETAIL", collide=False)

# ---------------- east end (path toward Hamburg's east wing): review #2, same 6-across layout as the W end, no door
w = Wall("E", "E")
REPORT["E_grade"] = (round(w.zmin, 2), round(w.grade, 2))
holes = []
ec = end_centres(w.L)
for tag, zs in (("Lo", Z_LO), ("Up", Z_UP)):
    window_row(w, "EAST", f"Win{tag}", ec, WIDE, zs, holes)
    window_row(w, "EAST", f"Nar{tag}", [NAR_IN, w.L - NAR_IN], NARROW, zs, holes)
spandrels(ec, WIDE["Wd"], holes)
skin(w.mb, 0, w.L, w.zbot, Z_SOFFIT, holes)
emit("FAC_E_Skin", w.mb, w.M, "EAST")

# review #4: the "brick chimney" is a round metal flue -> drop the massing box (ROOF_Flue is built below)
_ch = bpy.data.objects.get("M_Chimney")
if _ch is not None:
    _me = _ch.data
    bpy.data.objects.remove(_ch, do_unlink=True)
    if _me.users == 0:
        bpy.data.meshes.remove(_me)

# massing after the walls (needs VEST)
massing_edits(Z0)
# review #10: the W and E ridge housings are dark brown in the Google top-down (the others white)
BRONZE_VENTS = ("M_RidgeVent_W", "M_RidgeVent_E")
for _n in BRONZE_VENTS:
    if bpy.data.objects.get(_n) is not None:
        swap_mat(bpy.data.objects[_n], "MAT_VentWhite", "MAT_VentBronze")

# ---------------- roofs: standing-seam ribs, gutters, ventilator louvres/caps, chimney cap
SLOPE_S = (Z_RIDGE - Z_EAVE) / (RIDGE["v"] - EAVE["v0"])
SLOPE_N = (Z_RIDGE - Z_EAVE) / (EAVE["v1"] - RIDGE["v"])
SLOPE_W = (Z_RIDGE - Z_EAVE) / (RIDGE["u0"] - EAVE["u0"])
SLOPE_E = (Z_RIDGE - Z_EAVE) / (EAVE["u1"] - RIDGE["u1"])


def roof_z(u, v):
    """Height of the hip roof surface over G point (u, v) (min of the four planes)."""
    return min(Z_EAVE + (v - EAVE["v0"]) * SLOPE_S, Z_EAVE + (EAVE["v1"] - v) * SLOPE_N,
               Z_EAVE + (u - EAVE["u0"]) * SLOPE_W, Z_EAVE + (EAVE["u1"] - u) * SLOPE_E)


def G3(u, v, z):
    return Vector((*W(u, v), z))


rib = MB(mapf=lambda u, v, z: G3(u, v, z))
RIB_P, RIB_W, RIB_H = 0.46, 0.035, 0.035


def rib_run(p0, p1, side_dir):
    """rib from p0 to p1 (G points), 3 visible quads (two flanks + top), riding on the roof surface."""
    (u0, v0), (u1, v1) = p0, p1
    du, dv = side_dir
    h = RIB_W / 2
    z0, z1 = roof_z(u0, v0), roof_z(u1, v1)
    A = [(u0 - du * h, v0 - dv * h), (u1 - du * h, v1 - dv * h)]
    B = [(u0 + du * h, v0 + dv * h), (u1 + du * h, v1 + dv * h)]
    for (pa, pb), sgn in ((A, -1), (B, 1)):
        rib.face([(pa[0], pa[1], z0 - 0.01), (pb[0], pb[1], z1 - 0.01), (pb[0], pb[1], z1 + RIB_H), (pa[0], pa[1], z0 + RIB_H)],
                 (du * sgn, dv * sgn, 0), "MAT_CopperRoof")
    rib.face([(A[0][0], A[0][1], z0 + RIB_H), (A[1][0], A[1][1], z1 + RIB_H), (B[1][0], B[1][1], z1 + RIB_H), (B[0][0], B[0][1], z0 + RIB_H)],
             (0, 0, 1), "MAT_CopperRoof")


E_, R_ = EAVE, RIDGE
inset = 0.06
# long slopes: ribs along v from the eave to the ridge / hip line
u = E_["u0"] + RIB_P
while u < E_["u1"] - RIB_P / 2:
    if u <= R_["u0"]:
        t = (u - E_["u0"]) / (R_["u0"] - E_["u0"])
    elif u >= R_["u1"]:
        t = (E_["u1"] - u) / (E_["u1"] - R_["u1"])
    else:
        t = 1.0
    vs = E_["v0"] + t * (R_["v"] - E_["v0"])
    vn = E_["v1"] - t * (E_["v1"] - R_["v"])
    if t > 0.05:
        rib_run((u, E_["v0"] + inset), (u, vs - 0.03), (1, 0))
        rib_run((u, E_["v1"] - inset), (u, vn + 0.03), (1, 0))
    u += RIB_P
# hip ends: ribs along u from the eave to the hip lines
v = E_["v0"] + RIB_P
while v < E_["v1"] - RIB_P / 2:
    if v <= R_["v"]:
        t = (v - E_["v0"]) / (R_["v"] - E_["v0"])
    else:
        t = (E_["v1"] - v) / (E_["v1"] - R_["v"])
    uw = E_["u0"] + t * (R_["u0"] - E_["u0"])
    ue = E_["u1"] - t * (E_["u1"] - R_["u1"])
    if t > 0.05:
        rib_run((E_["u0"] + inset, v), (uw - 0.03, v), (0, 1))
        rib_run((E_["u1"] - inset, v), (ue + 0.03, v), (0, 1))
    v += RIB_P
emit("ROOF_SeamRibs", rib, Matrix.Identity(4), "DETAIL", collide=False)

# gutters: half-box along the four eave edges, just inside the eave line (lidar extent untouched)
gt = MB(mapf=lambda u, v, z: G3(u, v, z))
GW_, GH = 0.14, 0.14
zg0, zg1 = Z_EAVE - 0.25 - GH + 0.10, Z_EAVE - 0.08
for (pa, pb, nrm) in (((E_["u0"], E_["v0"]), (E_["u1"], E_["v0"]), (0, -1, 0)), ((E_["u1"], E_["v1"]), (E_["u0"], E_["v1"]), (0, 1, 0)),
                      ((E_["u1"], E_["v0"]), (E_["u1"], E_["v1"]), (1, 0, 0)), ((E_["u0"], E_["v1"]), (E_["u0"], E_["v0"]), (-1, 0, 0))):
    (ua, va), (ub, vb) = pa, pb
    off = (-nrm[0] * 0.01, -nrm[1] * 0.01)
    oi = (-nrm[0] * GW_, -nrm[1] * GW_)
    q = [(ua + off[0], va + off[1]), (ub + off[0], vb + off[1])]
    qi = [(ua + oi[0], va + oi[1]), (ub + oi[0], vb + oi[1])]
    gt.face([(q[0][0], q[0][1], zg0), (q[1][0], q[1][1], zg0), (q[1][0], q[1][1], zg1), (q[0][0], q[0][1], zg1)], nrm, "MAT_DarkBronze")
    gt.face([(q[0][0], q[0][1], zg0), (q[1][0], q[1][1], zg0), (qi[1][0], qi[1][1], zg0), (qi[0][0], qi[0][1], zg0)], (0, 0, -1), "MAT_DarkBronze")
emit("ROOF_Gutters", gt, Matrix.Identity(4), "ROOFS", collide=False)

# ventilator housings: louvre panels on all four faces + overhanging flat cap (massing boxes stay the volume)
vt = MB(mapf=lambda u, v, z: G3(u, v, z))
VENTS = [("M_RoofVent_SW1", (-28.02, -26.02, -117.46, -115.63), 16.47), ("M_RoofVent_SW2", (-23.26, -21.86, -117.42, -115.66), 16.44),
         ("M_RoofVent_SE", (2.47, 4.53, -117.43, -115.73), 16.47), ("M_RoofVent_NW", (-21.20, -19.30, -113.40, -112.20), 16.86),
         ("M_RoofVent_NC", (-2.40, -0.45, -113.40, -112.20), 16.80), ("M_RidgeVent_W", (-24.40, -19.40, -114.75, -113.90), 16.45),
         ("M_RidgeVent_C", (-2.50, -0.40, -114.75, -113.90), 16.45), ("M_RidgeVent_E", (4.40, 7.40, -114.85, -113.85), 16.55)]
for name, (u0, u1, v0, v1), top in VENTS:
    zb = max(roof_z(u0, v0), roof_z(u1, v0), roof_z(u0, v1), roof_z(u1, v1)) + 0.10
    zt = top - 0.18
    if zt - zb > 0.15:
        e = 0.03                                   # review #13: 3 cm off the box faces (was 1.2 cm, shimmered)
        vt.face([(u0 + 0.08, v0 - e, zb), (u1 - 0.08, v0 - e, zb), (u1 - 0.08, v0 - e, zt), (u0 + 0.08, v0 - e, zt)], (0, -1, 0), "MAT_Louvre")
        vt.face([(u0 + 0.08, v1 + e, zb), (u1 - 0.08, v1 + e, zb), (u1 - 0.08, v1 + e, zt), (u0 + 0.08, v1 + e, zt)], (0, 1, 0), "MAT_Louvre")
        vt.face([(u0 - e, v0 + 0.08, zb), (u0 - e, v1 - 0.08, zb), (u0 - e, v1 - 0.08, zt), (u0 - e, v0 + 0.08, zt)], (-1, 0, 0), "MAT_Louvre")
        vt.face([(u1 + e, v0 + 0.08, zb), (u1 + e, v1 - 0.08, zb), (u1 + e, v1 - 0.08, zt), (u1 + e, v0 + 0.08, zt)], (1, 0, 0), "MAT_Louvre")
    c = 0.08                                       # cap slab, 8 cm overhang, top = lidar top
    cm = "MAT_VentBronze" if name in BRONZE_VENTS else "MAT_VentWhite"
    cz0, cz1 = top - 0.08, top
    P = [(u0 - c, v0 - c), (u1 + c, v0 - c), (u1 + c, v1 + c), (u0 - c, v1 + c)]
    vt.face([(p[0], p[1], cz1) for p in P], (0, 0, 1), cm)
    vt.face([(p[0], p[1], cz0) for p in P], (0, 0, -1), cm)
    for i in range(4):
        pa, pb = P[i], P[(i + 1) % 4]
        mid = ((pa[0] + pb[0]) / 2 - (u0 + u1) / 2, (pa[1] + pb[1]) / 2 - (v0 + v1) / 2, 0)
        vt.face([(pa[0], pa[1], cz0), (pb[0], pb[1], cz0), (pb[0], pb[1], cz1), (pa[0], pa[1], cz1)], mid, cm)
emit("ROOF_VentLouvres", vt, Matrix.Identity(4), "ROOFS", collide=False)

# review #4: round galvanised flue with a dark cap ring (N obliques), replacing the brick stack + cast-stone cap.
# Centre = the lidar cluster centre; the cap top is the lidar top 16.59, the pipe stops 2 cm below it (no coplanar tops).
ch = MB(mapf=lambda u, v, z: G3(u, v, z))
fu_, fv_, ftop = (-16.10 + -14.97) / 2, (-106.52 + -105.40) / 2, 16.59
ch.cyl(fu_, fv_, 0.40, 12.60, ftop - 0.02, "MAT_FlueSteel", seg=12)
ch.cyl(fu_, fv_, 0.46, ftop - 0.16, ftop, "MAT_DarkBronze", seg=12, caps=(True, True))
emit("ROOF_Flue", ch, Matrix.Identity(4), "ROOFS", collide=False)

# small-part collections never collide
coll("DETAIL")["cm_collide"] = 0

# box-projected UVs (1 unit = 1 m) on every mesh of the model, massing included
_seen = set()


def _walk(c):
    yield c
    for ch_ in c.children:
        yield from _walk(ch_)


for _c in _walk(bpy.data.collections[PARENT]):
    for _o in _c.objects:
        if _o.type == "MESH" and _o.data.name not in _seen:
            _seen.add(_o.data.name)
            box_uv(_o.data)

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in ["SMITH_HALL_MASSING"] + list(KEYS.values()):
    c = bpy.data.collections.get(cn)
    if c is None:
        continue
    n = 0
    for o in c.objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[cn] = (len(c.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("SIGNS", SIGNS)
print("REPORT", json.dumps(REPORT))
bpy.ops.wm.save_mainfile()
