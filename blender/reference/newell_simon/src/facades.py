"""Newell-Simon Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/facades.py

Rebuilds NEWELL_SIMON > NEWELL_SIMON_FACADE_{NORTH,SOUTH,EAST,WEST}, NEWELL_SIMON_ROOFS and
NEWELL_SIMON_BRIDGE_DETAIL, then saves the .blend. Same method as Hamburg Hall's facades.py (the sister Bureau of
Mines building): every wall is a frame in the plan grid G (u along the face, w outward, z = world Z); w = 0 is the
lidar-true massing line. Massing edits (guarded by the custom property "fac_done", so they run once per massing
build): the skinned faces of the bar / pavilion prisms are pushed in by the skin depth D so openings get real
reveals; the infill end walls become glass; the roof solids' undersides become soffit.

Facade facts (imagery, see NOTES.md "Facades"):
  * 6 storeys at ~3.67 m: floors -8.50, -4.83, -1.17, 2.50, 6.17, 9.83 (top floor under the 13.5 soffit).
  * Lower storeys: split-face (rock-faced) block, light grey-beige, with smooth cast-stone bands at every sill and head
    line; paired narrow windows (green frames). A heavier cast-stone band at 5.75-6.05 marks the change to brick.
  * Upper two storeys: buff brick, one 1.7 m four-light window per bay (green frames), eave brackets above.
  * Bays: 5.0 m on the south face (6 west + 5 east of the Wean bridge), 4.6 m on the pavilions, 4.2 m either side
    of the north entrance, two pairs of windows on every hipped end.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]        # the checkout this script lives in
TH = -15.6
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.30
PARENT = "NEWELL_SIMON"
PFX = "NEWELL_SIMON_"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/newell_simon/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ materials (names shared with other heroes)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, alpha)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat("MAT_Glass", (0.10, 0.14, 0.16), 0.08, 0.2, cull=False)          # dark sash / curtain-wall glass
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)                 # dark green window frames (as Hamburg Hall)
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)                           # eave soffit + rafter brackets (as Hamburg)
mat("MAT_SplitFaceBlock", (0.66, 0.63, 0.57), 0.95)                  # rock-faced block base storeys
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.7)                        # smooth bands, sills (Tepper name)
mat("MAT_WhiteSteel", (0.86, 0.86, 0.84), 0.4, 0.1)                  # curtain-wall / skybridge / lunette frames
mat("MAT_SteelTeal", (0.13, 0.26, 0.26), 0.45, 0.5)                  # Wean bridge truss (dark teal-green steel)
mat("MAT_SkylightVaultGlass", (0.16, 0.22, 0.26), 0.05, 0.2, cull=False)   # east-infill barrel skylight
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.4)                      # louvred intake grilles (south base)
for n in ("MAT_BuffBrick", "MAT_CopperRoof", "MAT_MetalPanel", "MAT_RoofMembrane"):
    assert n in bpy.data.materials, n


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

    def cyl(s, u, w, r, z0, z1, m, seg=8, caps=False, bottom=False):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)
        if bottom:
            s.face([(p[0], p[1], z0) for p in pts], (0, 0, -1), m)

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
        box_uv(bm)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def box_uv(bm):
    """Box-projected UVs in object space, 1 unit = 1 m."""
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def arc_pts(um, zs, r, a0, a1, n):
    return [(um + r * math.cos(a0 + (a1 - a0) * i / n), zs + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def skin(mb, ua, ub, z0, z1, holes, d=D, m="MAT_BuffBrick", top_cap=None, end_caps=(True, True)):
    """Masonry skin between ua..ub, z0..z1, outer face w=0, d thick, rectangular holes (u0,u1,za,zb[,opts]).
    Only holes fully inside the u and z range are cut."""
    H = []
    for h in holes:
        o = h[4] if len(h) > 4 else {}
        if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4 and h[2] >= z0 - 1e-4 and h[3] <= z1 + 1e-4:
            H.append((h[0], h[1], h[2], h[3], o))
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
        mb.rect_z(a, b, 0, -d, za, 1, o.get("sill", "MAT_CastStone"))
        mb.rect_z(a, b, 0, -d, zb, -1, o.get("head", m))
    if top_cap:
        mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


# ------------------------------------------------------------------ walls (G-frame rect faces)
class Wall:
    def __init__(s, name, rect, side):
        u0, u1, v0, v1 = rect
        s.name, s.side, s.rect = name, side, rect
        p0, p1 = {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
                  "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()
        s.trim = MB()
        zz = [s.grade_at(min(k + 0.5, s.L)) for k in range(int(s.L) + 1)]
        s.zmin = min(zz)
        # skin bottom: lowest ground along the whole face, its corners and 1.5 m beyond them, minus 1 m
        # (review fix 5: the pavilion skins stopped above grade at their inner corners)
        ze = [s.grade_at(-1.5 + 0.5 * k, w) for k in range(int((s.L + 3.0) / 0.5) + 1) for w in (0.3, 1.5)]
        s.zbot = min(zz + ze) - 1.0

    def grade_at(s, u, w=1.5):
        p = s.M @ V(u, w, 0)
        return gz(p.x, p.y)

    def u(s, g):
        u0, u1, v0, v1 = s.rect
        return {"N": u1 - g, "S": g - u0, "E": g - v0, "W": v1 - g}[s.side]

    def urange(s, g0, g1):
        a, b = s.u(g0), s.u(g1)
        return (min(a, b), max(a, b))


COLLS = {}


def coll(key):
    name = PFX + ("FACADE_" + key if key in ("NORTH", "SOUTH", "EAST", "WEST") else key)
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


OWN = ("FACADE_", "ROOFS", "BRIDGE_DETAIL")


def clear_colls():
    for k in ("NORTH", "SOUTH", "EAST", "WEST"):          # early runs used NEWELL_SIMON_<SIDE>
        c = bpy.data.collections.get(PFX + k)
        if c is not None:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and any(c.name[len(PFX):].startswith(k) for k in OWN):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, nocollide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if nocollide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ shared modules (linked mesh data)
MODS = {}


def strip_v(mb, u0, u1, z0, z1, wf, wb, m):
    mb.box(u0, u1, wb, wf, z0, z1, m, "FTDLR")


def win_module(Wd, H, cols=2, rows=2, gw=-0.20, fw=0.08, frame="MAT_WindowFrameGreen", glass="MAT_Glass",
               sill=True, tag=""):
    """Window unit in hole-local coords: u 0..Wd, z 0..H. Glass at w=gw, frame/mullions proud by 0.07,
    cast-stone sill nose outside the wall face."""
    key = f"FAC_Win_{Wd:.2f}x{H:.2f}_{cols}x{rows}{tag}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    wf, wb = gw + 0.07, gw
    mb.rect_w(0, Wd, 0, H, gw, 1, glass)
    strip_v(mb, 0, Wd, H - fw, H, wf, wb, frame)
    strip_v(mb, 0, fw, 0, H, wf, wb, frame)
    strip_v(mb, Wd - fw, Wd, 0, H, wf, wb, frame)
    strip_v(mb, 0, Wd, 0, fw, wf, wb, frame)
    for i in range(1, cols):
        u = Wd * i / cols
        strip_v(mb, u - 0.035, u + 0.035, fw, H - fw, wf, wb, frame)
    for j in range(1, rows):
        z = H * j / rows
        strip_v(mb, fw, Wd - fw, z - 0.035, z + 0.035, wf, wb, frame)
    if sill:
        mb.box(-0.06, Wd + 0.06, 0.0, 0.06, -0.10, 0.02, "MAT_CastStone", "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def bracket_module(depth):
    key = f"FAC_Bracket_{depth:.2f}"
    if key not in MODS:
        mb = MB()
        mb.box(0, 0.12, 0, depth, -0.28, 0, "MAT_Soffit", "FDLR")
        mb.box(0, 0.12, 0, 0.30, -0.55, -0.28, "MAT_Soffit", "FDLR")
        MODS[key] = mb.mesh(key)
    return MODS[key]


def place(name, me, wall_M, u, w, z, key, count=1, pitch=0.0, nocollide=False):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = wall_M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if nocollide:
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


def window_row(wall, key, tag, us, Wd, z0, H, cols, rows, holes, min_clear=0.25):
    """us: wall-u centres. Drops windows whose sill is not min_clear above the local grade."""
    us = sorted(u for u in us if z0 > wall.grade_at(u) + min_clear)
    if not us:
        return 0
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, z0, z0 + H))
    me = win_module(Wd, H, cols, rows)
    for k, run in enumerate(runs_of(us)):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"FAC_{wall.name}_{tag}_{k}", me, wall.M, run[0] - Wd / 2, 0.0, z0, key, len(run), pitch)
    return len(us)


# ------------------------------------------------------------------ plan (from massing.py: eave rect inset by 1.65)
NB = (4.2, 71.7, -172.55, -155.45)          # north bar walls
PW = (4.2, 21.1, -172.55, -151.5)           # west pavilion (shares the bar's W end)
PE = (54.8, 71.7, -172.55, -151.5)          # east pavilion
NEND = (4.2, 71.7, -172.55, -151.5)         # north bar + pavilions, for the hipped end faces
SB = (10.3, 71.75, -201.97, -181.9)         # south bar walls
IW = (11.0, 21.3, -181.9, -172.55)          # west infill (glass W wall at u 11.0)
IE = (37.9, 71.70, -181.9, -172.55)         # east infill (glass E wall at u 71.7)
TOP_N = 13.90 - 0.35 + 0.01                 # skin tops (fascia bottom + 1 cm)
TOP_S = 13.85 - 0.35 + 0.01
OVH = 1.65

FLOORS = [-8.50, -4.83, -1.17, 2.50, 6.17, 9.83]
BASE_FLOORS = FLOORS[:4]
TRANS = 6.05                                # top of the cast-stone band where block base meets brick
TRANS_LAP = 0.02                            # ... the band laps the brick by this, so it hides the block / brick joint
BASE_SILL, BASE_H, BASE_W, BASE_GAP = 0.95, 1.50, 0.75, 0.50
UP_ROWS = [(7.00, 2.30), (10.70, 1.90)]     # (sill, height) of the two brick storeys
UP_W = 1.70
END_OFF = (-6.0, -3.5, 3.5, 6.0)            # window columns on the hipped ends, off the face centre
# round-arched opening at yard level on the north bar's west end, in the window column next to the west infill
# (Google 3D west oblique, review fix 6). The base windows under its crown are dropped here; fixes.py builds it.
ARCH_NW = dict(vc=-168.0, half=1.45, height=4.2)


def base_pairs(c):
    h = (BASE_W + BASE_GAP) / 2
    return (c - h, c + h)


def bands(w, ua, ub, floors, gap=None, ub_pad=0.05):
    """Smooth cast-stone sill and head bands on the block base + the base/brick transition band.
    gap (u0, u1, ztop): sill and head bands below ztop stop either side of u0..u1 (an opening such as the arch).
    ub_pad: how far the transition band runs past ub (round the corner; negative where another part stands there)."""
    for F in floors:
        for z0, z1 in ((F + BASE_SILL - 0.18, F + BASE_SILL), (F + BASE_SILL + BASE_H, F + BASE_SILL + BASE_H + 0.15)):
            if z1 > w.zmin + 0.2 and z1 < TRANS - 0.3:
                for a, b in ((ua, gap[0]), (gap[1], ub)) if gap and z1 < gap[2] else ((ua, ub),):
                    w.trim.box(a, b, 0, 0.035, max(z0, w.zbot), z1, "MAT_CastStone", "FTD")
    w.trim.box(ua - 0.05, ub + ub_pad, 0, 0.06, TRANS - 0.30, TRANS + TRANS_LAP, "MAT_CastStone", "FTDLR")


def downspouts(w, us, top):
    for u in us:
        w.trim.cyl(u, 0.12, 0.075, w.zbot + 0.5, top, "MAT_CopperRoof", seg=6)


def brackets(wall, key, ranges, soffit_z, ovh=OVH, spacing=0.9):
    me = bracket_module(ovh - 0.15)
    for k, (a, b) in enumerate(ranges):
        a, b = a + 0.4, b - 0.4
        n = int((b - a - 0.12) / spacing) + 1
        if n < 1:
            continue
        span = (n - 1) * spacing + 0.12
        place(f"FAC_{wall.name}_Brackets_{k}", me, wall.M, a + (b - a - span) / 2, 0, soffit_z, key, n, spacing,
              nocollide=True)


def masonry_face(w, key, ua, ub, top, cols_base, cols_up, end_caps=(True, True), up_skip=(), extra_holes=(),
                 base_skip=(), band_gap=None, band_pad=0.05):
    """Block base (zbot..TRANS) + brick (TRANS..top) with base window pairs and brick windows."""
    holes = list(extra_holes)
    n = 0
    for i, F in enumerate(BASE_FLOORS):
        us = [u for c in cols_base if (i, round(c, 2)) not in base_skip for u in base_pairs(c)]
        n += window_row(w, key, f"B{i}", us, BASE_W, F + BASE_SILL, BASE_H, 1, 2, holes)
    for i, (s, h) in enumerate(UP_ROWS):
        us = [c for c in cols_up if (i, round(c, 2)) not in up_skip]
        n += window_row(w, key, f"U{i}", us, UP_W, s, h, 2, 2, holes)
    skin(w.mb, ua, ub, w.zbot, TRANS, holes, m="MAT_SplitFaceBlock", end_caps=end_caps)
    skin(w.mb, ua, ub, TRANS, top, holes, m="MAT_BuffBrick", end_caps=end_caps)
    bands(w, ua, ub, BASE_FLOORS, band_gap, band_pad)
    return n


def finish(w, key):
    emit(f"FAC_{w.name}_Skin", w.mb, w.M, key)
    emit(f"FAC_{w.name}_Trim", w.trim, w.M, key)


# ------------------------------------------------------------------ massing edits (once per massing build)
def inset_prism(name, rect, sides, d=D):
    o = bpy.data.objects.get(name)
    if o is None or o.get("fac_done"):
        return
    u0, u1, v0, v1 = rect
    for v in o.data.vertices:
        gu, gv = G(v.co.x, v.co.y)
        if "N" in sides and abs(gv - v1) < 0.05: gv -= d
        if "S" in sides and abs(gv - v0) < 0.05: gv += d
        if "E" in sides and abs(gu - u1) < 0.05: gu -= d
        if "W" in sides and abs(gu - u0) < 0.05: gu += d
        v.co.x, v.co.y = W(gu, gv)
    o.data.update()
    o["fac_done"] = 1


def face_material(name, pick, matname):
    o = bpy.data.objects.get(name)
    if o is None or o.get("fac_mat_done"):
        return
    me = o.data
    if matname not in me.materials:
        me.materials.append(bpy.data.materials[matname])
    mi = list(me.materials).index(bpy.data.materials[matname])
    for p in me.polygons:
        c = p.center
        if pick(G(c.x, c.y), p.normal):
            p.material_index = mi
    o["fac_mat_done"] = 1


def massing_edits():
    inset_prism("M_NorthBar", NB, "NSWE")       # S: the west-notch skin (fix 4)
    # S: the pavilion prism runs through to the bar's south face, so its uncut brick wall lay on the west-notch skin
    # (block base, brick, windows) within the glb's position step and flickered through it
    inset_prism("M_NorthPavilionW", PW, "NSWE")
    inset_prism("M_NorthPavilionE", PE, "NWE")
    inset_prism("M_SouthBar", SB, "SWE")
    # infill end walls are glass curtain walls (Google 3D, W and E obliques)
    face_material("M_InfillWest", lambda g, n: abs(g[0] - IW[0]) < 0.05, "MAT_Glass")
    face_material("M_InfillEast", lambda g, n: abs(g[0] - IE[1]) < 0.05, "MAT_Glass")
    sl = bpy.data.objects.get("M_InfillEast_Roof")
    if sl is not None and not sl.get("fac_done"):
        for v in sl.data.vertices:
            if v.co.z > 14.2:
                v.co.z = 13.95          # skylight spring line (raw lidar section, see SKY below)
        sl.data.update()
        sl["z_top"] = 13.95
        sl["fac_done"] = 1
    for o in bpy.data.collections[PFX + "MASSING"].objects:
        if o.name.endswith("_Roof") and o.name.startswith("M_") and o.name != "M_InfillEast_Roof" \
                and not o.get("fac_done"):
            me = o.data
            if "MAT_Soffit" not in me.materials:
                me.materials.append(bpy.data.materials["MAT_Soffit"])
            si = list(me.materials).index(bpy.data.materials["MAT_Soffit"])
            for p in me.polygons:
                if p.normal.z < -0.9:
                    p.material_index = si
            o["fac_done"] = 1


# ================================================================== build
clear_colls()
massing_edits()
COUNT = {}

# ---------------- SOUTH: south bar south face (Hamerschlag Drive side; Street View Sep 2023, photosphere Sep 2016)
w = Wall("SouthBarS", SB, "S")
BR_U = (40.8, 46.0)                                # Wean bridge walls (G u)
cols = [13.05 + 5.0 * i for i in range(6)] + [48.6 + 5.0 * i for i in range(5)]
us = [w.u(c) for c in cols]
COUNT["S"] = masonry_face(w, "SOUTH", 0, w.L, TOP_S, us, us, end_caps=(False, False))   # convex corners: no caps (fix 9)
# louvred intake grilles low in the block base either side of the bridge (Street View)
for gc in (39.6, 47.2):
    uc = w.u(gc)
    zl = max(w.grade_at(uc), w.zbot)                # the grille stops under the lowest sill band and window sills
    w.trim.box(uc - 0.9, uc + 0.9, 0, 0.05, zl + 0.3, min(zl + 2.3, FLOORS[0] + BASE_SILL - 0.18), "MAT_Louvre", "FTDLR")
downspouts(w, [w.u(g) for g in (10.9, 40.5, 46.3, 71.15)], TOP_S - 0.3)
finish(w, "SOUTH")
brackets(w, "SOUTH", [(0 - OVH, w.u(BR_U[0]) - 0.2), (w.u(BR_U[1]) + 0.2, w.L + OVH)], TOP_S - 0.01)

# ---------------- NORTH: pavilion fronts, bar front either side of the entrance, entrance bay
for nm, R, c in (("PavWN", PW, 12.65), ("PavEN", PE, 63.25)):
    w = Wall(nm, R, "N")
    us = [w.u(c + k * 4.6) for k in (-1, 0, 1)]
    COUNT[nm] = masonry_face(w, "NORTH", 0, w.L, TOP_N, us, us, end_caps=(False, False))
    downspouts(w, [0.5, w.L - 0.5], TOP_N - 0.3)
    finish(w, "NORTH")
    brackets(w, "NORTH", [(-OVH, w.L + OVH)], TOP_N - 0.01)
# pavilion inner side faces (3.95 m): one brick window per storey, no base windows (plaza / planting in front)
for nm, R, side in (("PavWE", (4.2, 21.1, -155.45, -151.5), "E"), ("PavEW", (54.8, 71.7, -155.45, -151.5), "W")):
    w = Wall(nm, R, side)
    COUNT[nm] = masonry_face(w, "NORTH", 0, w.L, TOP_N, [], [w.L / 2], end_caps=(False, False))
    finish(w, "NORTH")
    brackets(w, "NORTH", [(0, w.L + OVH)] if side == "E" else [(-OVH, w.L)], TOP_N - 0.01)

# bar north face between the pavilions (u 21.1..54.8), entrance bay u 34.3..40.9 under the lunette dormer
w = Wall("NorthBarN", NB, "N")
ua, ub = w.urange(54.8, 21.1)
ENT = (35.0, 40.2)                                  # glazed entrance bay (G u), doors at the plaza level
PLAZA = 4.20
ENT_TOP = 13.05
eu0, eu1 = w.urange(*ENT)
cols = [23.4, 27.6, 31.8, 43.65, 47.85, 52.05]
us = [w.u(c) for c in cols]
holes = [(eu0, eu1, PLAZA, ENT_TOP)]
n = 0
for i, (s, h) in enumerate(UP_ROWS):
    n += window_row(w, "NORTH", f"U{i}", us, UP_W, s, h, 2, 2, holes)
# base storeys only away from the ramp (u 27..33) and the entrance deck (u 33.6..41.2, fixes.py); the areaways
# in front of the other bays are open down to -3..-4.8 (lidar), so rows B1..B3 show there (review fix 7).
# window_row drops any window whose sill is not 0.25 m above the local grade.
lo = [u for c in cols if not (26.0 < c < 42.0) for u in base_pairs(w.u(c))]
for i, F in enumerate(BASE_FLOORS[1:], start=1):
    n += window_row(w, "NORTH", f"B{i}", lo, BASE_W, F + BASE_SILL, BASE_H, 1, 2, holes)
COUNT["NorthBarN"] = n + 1
# the entrance hole spans both skin zones: skin around it in pieces, then build its reveal once
holes_b = [h for h in holes if h[3] <= TRANS + 1e-4]
holes_u = [h for h in holes if h[2] >= TRANS - 1e-4]
skin(w.mb, ua, eu0, w.zbot, TRANS, holes_b, m="MAT_SplitFaceBlock", end_caps=(False, False))
skin(w.mb, eu1, ub, w.zbot, TRANS, holes_b, m="MAT_SplitFaceBlock", end_caps=(False, False))
skin(w.mb, eu0, eu1, w.zbot, PLAZA, [], m="MAT_SplitFaceBlock", end_caps=(False, False))
skin(w.mb, ua, eu0, TRANS, ENT_TOP, holes_u, end_caps=(False, False))
skin(w.mb, eu1, ub, TRANS, ENT_TOP, holes_u, end_caps=(False, False))
skin(w.mb, ua, ub, ENT_TOP, TOP_N, holes_u, end_caps=(False, False))
# entrance reveal (0.3 deep, white-steel lined) and the plaza threshold
w.mb.face([(eu0, 0, PLAZA), (eu0, -D, PLAZA), (eu0, -D, ENT_TOP), (eu0, 0, ENT_TOP)], (1, 0, 0), "MAT_WhiteSteel")
w.mb.face([(eu1, 0, PLAZA), (eu1, -D, PLAZA), (eu1, -D, ENT_TOP), (eu1, 0, ENT_TOP)], (-1, 0, 0), "MAT_WhiteSteel")
w.mb.rect_z(eu0, eu1, 0, -D, ENT_TOP, -1, "MAT_WhiteSteel")
w.trim.box(eu0 - 0.6, eu1 + 0.6, 0, 1.2, PLAZA - 0.25, PLAZA, "MAT_CastStone", "FTLR")       # threshold slab
bands(w, ua, eu0, BASE_FLOORS[1:])
bands(w, eu1, ub, BASE_FLOORS[1:])
downspouts(w, [ua + 0.4, ub - 0.4], TOP_N - 0.3)
finish(w, "NORTH")
# entrance curtain wall: 4 bays x 6 lights; doors in the two middle bays (glass at the plaza)
place("FAC_NorthEntrance_Glazing", win_module(eu1 - eu0, ENT_TOP - PLAZA, 4, 6, frame="MAT_WhiteSteel", sill=False,
                                              tag="_ent"), w.M, eu0, 0.0, PLAZA, "NORTH")
mb = MB()
dm = (eu0 + eu1) / 2
for uu in (dm - 1.3, dm - 0.05, dm + 0.05, dm + 1.3):           # door stiles + push bars
    mb.box(uu - 0.04, uu + 0.04, -0.13, -0.08, PLAZA, PLAZA + 2.4, "MAT_WhiteSteel", "FLR")
mb.box(dm - 1.3, dm + 1.3, -0.13, -0.08, PLAZA + 2.35, PLAZA + 2.45, "MAT_WhiteSteel", "FTD")
emit("FAC_NorthEntrance_Doors", mb, w.M, "NORTH", nocollide=True)
brackets(w, "NORTH", [(ua, eu0 - 0.6), (eu1 + 0.6, ub)], TOP_N - 0.01)

# ---------------- WEST: hipped ends + the open notch between the bars + west infill curtain wall
for nm, R, key in (("NorthEndW", NEND, "WEST"), ("SouthEndW", SB, "WEST"), ("NorthEndE", NEND, "EAST"),
                   ("SouthEndE", SB, "EAST")):
    side = nm[-1]
    w = Wall(nm, R, side)
    c = (R[2] + R[3]) / 2
    us = [w.u(c + o) for o in END_OFF]
    skip = ()
    if nm == "NorthEndE":
        # the Gates skybridge lands at v -171.2..-167.0, z 9.0..14.05: no brick windows in that column
        skip = {(i, round(w.u(c + END_OFF[0]), 2)) for i in (0, 1)}
    top = TOP_N if R is NEND else TOP_S
    # end caps only where no other skin meets the corner (review fix 9: coplanar caps at convex corners)
    caps = {"NorthEndW": (False, False), "NorthEndE": (True, False),
            "SouthEndW": (True, False), "SouthEndE": (False, True)}[nm]
    bskip, bgap = (), None
    if nm == "NorthEndW":
        ac = w.u(ARCH_NW["vc"])
        crown = w.grade_at(ac, 0.5) + ARCH_NW["height"]
        bskip = {(i, round(ac, 2)) for i, F in enumerate(BASE_FLOORS) if F + BASE_SILL < crown + 0.3}
        # the bands stop inside the arch's voussoir ring / jamb piers (fixes.py), not across its glass
        bgap = (ac - ARCH_NW["half"] - 0.25, ac + ARCH_NW["half"] + 0.25, crown)
    COUNT[nm] = masonry_face(w, key, 0, w.L, top, us, us, up_skip=skip, end_caps=caps, base_skip=bskip,
                             band_gap=bgap)
    downspouts(w, [0.5, w.L - 0.5], top - 0.3)
    finish(w, key)
    brackets(w, key, [(-OVH, w.L + OVH)], top - 0.01)

# north bar south face in the west notch (u 4.2..11.0): one window column; the rest is behind the infills
w = Wall("NorthBarS_Notch", NB, "S")
ua, ub = w.urange(4.2, 11.0)
# the transition band ends against the corner mullion of the west infill (0.14 m proud of u 11.0)
COUNT["Notch"] = masonry_face(w, "WEST", ua, ub, TOP_N, [w.u(7.6)], [w.u(7.6)], end_caps=(False, True), band_pad=-0.14)
finish(w, "WEST")
brackets(w, "WEST", [(ua - OVH + 0.4, ub)], TOP_N - 0.01)


def curtain(nm, R, side, key, top, ncol, rowh, base_dark=None, base_solid=None):
    """Glass curtain-wall grid on a massing face whose polygon is already glass: white frame + mullions + transoms."""
    w = Wall(nm, R, side)
    mb = MB()
    z0 = w.zmin
    if base_solid is not None:          # solid block base storey under the glass (Google 3D west oblique)
        mb.box(0, w.L, 0, 0.08, w.zbot, base_solid, "MAT_SplitFaceBlock", "FLR")      # top: the cast stone
        mb.box(-0.05, w.L + 0.05, 0, 0.12, base_solid - 0.30, base_solid, "MAT_CastStone", "FTDLR")
        z0 = base_solid
    mb.box(0, w.L, 0, 0.14, top - 0.45, top, "MAT_WhiteSteel", "FTD")                 # head / roof edge
    for i in range(ncol + 1):
        u = w.L * i / ncol
        mb.box(u - 0.07, u + 0.07, 0, 0.14, z0, top - 0.45, "MAT_WhiteSteel", "FLR")
    z = z0 + rowh
    while z < top - 0.6:
        mb.box(0, w.L, 0, 0.10, z - 0.04, z + 0.04, "MAT_WhiteSteel", "FTD")
        z += rowh
    if base_dark:
        mb.box(0, w.L, 0, 0.05, z0 - 1.0, base_dark, "MAT_MetalPanel", "FT")
    emit(f"FAC_{nm}_CurtainWall", mb, w.M, key, nocollide=True)


curtain("InfillW", IW, "W", "WEST", 13.85, 6, 1.83, base_solid=-1.0)
curtain("InfillE", IE, "E", "EAST", 13.90, 5, 1.83)

# ---------------- ROOFS: lunette dormers, east-infill barrel skylight, exhaust stack caps
def lunette(nm, u0, u1, vend, sgn, zs, zr, z0, key="ROOFS"):
    """White trim + radial mullions on the glazed half-round end of a barrel dormer (end plane v = vend, facing sgn)."""
    um, a, b = (u0 + u1) / 2, (u1 - u0) / 2, zr - zs

    def mp(u, w_, z):
        x, y = W(u, vend + sgn * w_)
        return Vector((x, y, z))
    mb = MB(mp)
    N = 12
    P = [(um + a * math.cos(math.pi * i / N), zs + b * math.sin(math.pi * i / N)) for i in range(N + 1)]
    Q = [(um + (a - 0.22) * math.cos(math.pi * i / N), zs + (b - 0.18) * math.sin(math.pi * i / N)) for i in range(N + 1)]
    for i in range(N):                       # arched trim ring
        mb.face([(P[i][0], 0.06, P[i][1]), (P[i + 1][0], 0.06, P[i + 1][1]), (Q[i + 1][0], 0.06, Q[i + 1][1]),
                 (Q[i][0], 0.06, Q[i][1])], (0, 1, 0), "MAT_WhiteSteel")
    mb.box(u0, u1, 0, 0.10, zs - 0.08, zs + 0.08, "MAT_WhiteSteel", "FTD")             # transom at the spring
    mb.box(u0, u1, 0, 0.10, z0, z0 + 0.25, "MAT_WhiteSteel", "FTD")                    # sill
    for k in (1, 2, 3):                      # radials
        ang = math.pi * k / 4
        c, s = math.cos(ang), math.sin(ang)
        t = 0.05
        pts = [(um - s * t, zs + c * t), (um + c * (a - 0.2) - s * t, zs + s * (b - 0.15) + c * t),
               (um + c * (a - 0.2) + s * t, zs + s * (b - 0.15) - c * t), (um + s * t, zs - c * t)]
        mb.face([(p[0], 0.05, p[1]) for p in pts], (0, 1, 0), "MAT_WhiteSteel")
    for f in (1 / 3, 2 / 3):                 # mullions below the spring
        u = u0 + (u1 - u0) * f
        mb.box(u - 0.05, u + 0.05, 0, 0.10, z0 + 0.25, zs - 0.08, "MAT_WhiteSteel", "FLR")
    emit(nm, mb, Matrix.Identity(4), key, nocollide=True)


lunette("FAC_DormerNorth_Lunette", 33.8, 41.4, -153.6, +1, 15.6, 16.85, 13.4)
lunette("FAC_DormerBridge_Lunette", 39.2, 47.6, -204.3, -1, 15.9, 17.55, 13.4)


def gmap(u, v, z):
    x, y = W(u, v)
    return Vector((x, y, z))


# east-infill glazed barrel skylight. The raw lidar points across the "14.25 deck" (u 47..70) are a very low vault:
# 13.9 at v -179.5 / -175.0 rising to 14.30 at v -177.3 (returns off the glass and its grid), so the skylight IS the
# slab top. The massing slab top (flat 14.25) is lowered to the spring line 13.95 (massing_edits) and the skylight is
# a shallow glass vault 13.95 -> 14.30 on it, with white ribs every 1.5 m and edge curbs.
SKY = dict(u0=41.0, u1=73.0, v0=-179.45, v1=-174.75, zs=13.95, zr=14.30)
mb = MB(lambda u, w_, z: gmap(u, w_, z))
vm, va = (SKY["v0"] + SKY["v1"]) / 2, (SKY["v1"] - SKY["v0"]) / 2
NS = 8
prof = [(vm + va * math.cos(math.pi * i / NS), SKY["zs"] + (SKY["zr"] - SKY["zs"]) * math.sin(math.pi * i / NS))
        for i in range(NS + 1)]
for i in range(NS):
    (va_, za), (vb_, zb) = prof[i], prof[i + 1]
    mb.face([(SKY["u0"], va_, za), (SKY["u1"], va_, za), (SKY["u1"], vb_, zb), (SKY["u0"], vb_, zb)],
            (0, (va_ + vb_) / 2 - vm, (za + zb) / 2 - SKY["zs"] + 0.01), "MAT_SkylightVaultGlass")
for uu in (SKY["u0"], SKY["u1"]):            # glazed end lunettes
    mb.face([(uu, p[0], p[1]) for p in prof], (1 if uu == SKY["u1"] else -1, 0, 0), "MAT_SkylightVaultGlass")
emit("FAC_Roof_SkylightVault", mb, Matrix.Identity(4), "ROOFS")
mb = MB(lambda u, w_, z: gmap(u, w_, z))
k = 0
u = SKY["u0"]
while u <= SKY["u1"] + 1e-6:
    for i in range(NS):
        (va_, za), (vb_, zb) = prof[i], prof[i + 1]
        mb.face([(u - 0.05, va_, za + 0.04), (u + 0.05, va_, za + 0.04), (u + 0.05, vb_, zb + 0.04),
                 (u - 0.05, vb_, zb + 0.04)], (0, (va_ + vb_) / 2 - vm, (za + zb) / 2 - SKY["zs"] + 0.01),
                "MAT_WhiteSteel")
    u += 1.5
mb.box(SKY["u0"], SKY["u1"], SKY["v0"], SKY["v0"] + 0.15, SKY["zs"] - 0.05, SKY["zs"] + 0.08, "MAT_WhiteSteel", "FBT")
mb.box(SKY["u0"], SKY["u1"], SKY["v1"] - 0.15, SKY["v1"], SKY["zs"] - 0.05, SKY["zs"] + 0.08, "MAT_WhiteSteel", "FBT")
emit("FAC_Roof_SkylightRibs", mb, Matrix.Identity(4), "ROOFS", nocollide=True)

# mushroom-capped exhaust ventilators: a wider cap ring at the top of each lidar stack
STACKS = [((38.0, -169.85), 18.71), ((41.3, -169.85), 18.70),
          ((39.0, -185.0), 18.80), ((42.6, -185.0), 18.80), ((46.35, -185.0), 18.80), ((50.0, -185.0), 18.80)]
cap = MB()
cap.cyl(0, 0, 1.25, -0.45, 0.0, "MAT_MetalPanel", seg=10, caps=True, bottom=True)
cap.cyl(0, 0, 1.05, -0.75, -0.45, "MAT_Soffit", seg=10)
cap_me = cap.mesh("FAC_StackCap")
for i, ((u, v), top) in enumerate(STACKS):
    ob = bpy.data.objects.new(f"FAC_Roof_StackCap_{i + 1:02d}", cap_me)
    coll("ROOFS").objects.link(ob)
    ob.matrix_world = Matrix.Translation(gmap(u, v, top + 0.01))

# ---------------- BRIDGES (detail, no collision)
# Wean bridge: glazed steel Warren truss (dark teal) on each side + two steel columns (photosphere Sep 2016)
BW = dict(u0=40.8, u1=46.0, v0=-228.6, v1=-201.95, zb=8.95, zt=12.70)
mb = MB(lambda u, w_, z: gmap(u, w_, z))
for uu, sg in ((BW["u0"], -1), (BW["u1"], 1)):
    a, b = uu, uu + sg * 0.18
    lo_, hi_ = min(a, b), max(a, b)
    for z0, z1 in ((BW["zb"], BW["zb"] + 0.35), (BW["zt"] - 0.35, BW["zt"])):            # chords
        mb.box(lo_, hi_, BW["v0"], BW["v1"], z0, z1, "MAT_SteelTeal", "TD" + ("R" if sg > 0 else "L"))
    n = 8
    L = BW["v1"] - BW["v0"]
    for i in range(n + 1):                                                                  # verticals
        v = BW["v0"] + L * i / n
        mb.box(lo_, hi_, v - 0.12, v + 0.12, BW["zb"] + 0.35, BW["zt"] - 0.35, "MAT_SteelTeal",
               ("R" if sg > 0 else "L") + "FB")
    for i in range(n):                                                                      # diagonals
        va_, vb_ = BW["v0"] + L * i / n, BW["v0"] + L * (i + 1) / n
        za, zb = (BW["zb"] + 0.35, BW["zt"] - 0.35) if i % 2 == 0 else (BW["zt"] - 0.35, BW["zb"] + 0.35)
        t = 0.12
        uf = hi_ if sg > 0 else lo_
        mb.face([(uf, va_ - t, za), (uf, va_ + t, za), (uf, vb_ + t, zb), (uf, vb_ - t, zb)], (sg, 0, 0), "MAT_SteelTeal")
ob = emit("FAC_BridgeWean_Truss", mb, Matrix.Identity(4), "BRIDGE_DETAIL", nocollide=True)
mb = MB(lambda u, w_, z: gmap(u, w_, z))
for uu in (BW["u0"] + 0.4, BW["u1"] - 0.4):
    vv = -216.0
    x, y = W(uu, vv)
    g = gz(x, y)
    mb.cyl(uu, vv, 0.22, g - 0.5, BW["zb"], "MAT_SteelTeal", seg=8)
mb.box(BW["u0"], BW["u1"], -216.3, -215.7, BW["zb"] - 0.45, BW["zb"], "MAT_SteelTeal", "FBTDLR")
emit("FAC_BridgeWean_Columns", mb, Matrix.Identity(4), "BRIDGE_DETAIL")

# Gates skybridge: white frame (fascia, sill beam, mullions every 1.5 m) on the glass sides
SG = dict(u0=71.70, u1=85.8, v0=-171.2, v1=-167.0, zb=9.0, zt=14.05)
mb = MB(lambda u, w_, z: gmap(u, w_, z))
for vv, sg in ((SG["v0"], -1), (SG["v1"], 1)):
    a, b = vv, vv + sg * 0.12
    lo_, hi_ = min(a, b), max(a, b)
    mb.box(SG["u0"], SG["u1"], lo_, hi_, SG["zt"] - 0.7, SG["zt"], "MAT_WhiteSteel", "TD" + ("F" if sg > 0 else "B"))
    mb.box(SG["u0"], SG["u1"], lo_, hi_, SG["zb"], SG["zb"] + 0.6, "MAT_WhiteSteel", "TD" + ("F" if sg > 0 else "B"))
    u = SG["u0"] + 1.5
    while u < SG["u1"] - 0.2:
        mb.box(u - 0.06, u + 0.06, lo_, hi_, SG["zb"] + 0.6, SG["zt"] - 0.7, "MAT_WhiteSteel", "LR" + ("F" if sg > 0 else "B"))
        u += 1.5
emit("FAC_SkybridgeGates_Frame", mb, Matrix.Identity(4), "BRIDGE_DETAIL", nocollide=True)

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for c in [bpy.data.collections[PFX + "MASSING"]] + list(COLLS.values()):
    n = 0
    for o in c.objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[c.name] = (len(c.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("WINDOWS", COUNT)
bpy.ops.wm.save_mainfile()
