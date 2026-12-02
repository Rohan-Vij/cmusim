"""Cohon University Center PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/cohon_uc.blend --python blender/reference/cohon_uc/src/facades.py

Rebuilds COHON_UC > COHON_UC_FACADE_{WEST,NORTH,EAST,SOUTH}, COHON_UC_ROOFS, COHON_UC_DETAIL, applies the massing edits
below and saves the .blend. The block list (rectangles + lidar roof planes, drums) is read from massing.py itself, so
the two scripts never drift apart. Plan numbers are in the building grid G (TH = -16.2, u ESE, v NNE).

Evidence (viewed only, never saved): Street View Jun 2013 / Nov 2017 from the Cut (mid and north end), from Forbes Ave
(the entrance portal and the 2016 addition), from Merson Courtyard, from the track side (gym east wall) and from the
tennis-court walk (south face). See NOTES.md "Facades".

Massing edits (idempotent; each re-run rebuilds them from the massing.py constants):
  - M_NorthTower is the dark-grey entrance PORTAL on Forbes: a 1.3 m canopy slab (lidar top 29.3) on one square pier at
    its west end, open below (Street View Nov 2017). M_NorthTower_Link is the glazed vestibule under it.
  - Material vocabulary: north addition and Forbes band -> MAT_MetalPanelDark; portal, podium-north band, the
    addition's west face and west parapet -> MAT_StonePanelGrey; service canopy -> dark steel edge + MAT_GlassLight
    top; SE clerestory south slope -> MAT_MetalRoof with a MAT_AtriumGlass strip under the ridge; rooftop penthouses /
    gym monitor -> MAT_MetalPanel.
  - Fixes after review (REVIEW.md): M_WestBar and both pavilions become notched prisms (walk-through Cut loggia 3.1 m
    deep; pavilion arcades 2.0 m deep), M_Rotunda becomes a parapet ring around a well with sawtooth louvres,
    the SE clerestory slope is split at v -144.0. Glass always stands GW (0.09 m) off the wall it covers.
  Depth-fight check: src/overlap_check.py (read-only).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/cohon_uc"
PARENT = "COHON_UC"

# ------------------------------------------------------------------ massing constants (read from massing.py)
_src = (HERE / "src/massing.py").read_text(encoding="utf-8")
NS = {"math": math, "np": np}
exec(_src[_src.index("\nTH = "):_src.index("\nref = json.load")], NS)
TH, W, BLOCKS, CYLS, ZBOT = NS["TH"], NS["W"], NS["BLOCKS"], NS["CYLINDERS"], NS["ZBOT"]
ROOF_LIFT, FLAT_LIFT = NS["ROOF_LIFT"], NS["FLAT_LIFT"]
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


def G3(u, v, z):
    return Vector((*W(u, v), z))


_ref = json.load(open(HERE / "ref.json"))
_dem, _dsm = _ref["dem"], _ref["dsm"]


def gz(x, y):
    i = min(max(int(round((x - _dem["x0"]) / _dem["cell"])), 0), _dem["nx"] - 1)
    j = min(max(int(round((y - _dem["y0"]) / _dem["cell"])), 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ blocks
class Blk:
    def __init__(s, name, rect, planes, wm, rm):
        u0, u1, v0, v1 = rect
        s.name, s.wm, s.rm = name, wm, rm
        s.r = (min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1))
        s.P = []
        for (a, b, c) in planes:
            a += ROOF_LIFT if (abs(b) > 0.1 or abs(c) > 0.1) else FLAT_LIFT
            s.P.append((a, b, c))
        s.pitched = any(abs(b) > 0.1 or abs(c) > 0.1 for _, b, c in s.P)

    def h(s, u, v):
        return min(a + b * u + c * v for a, b, c in s.P)

    def has(s, u, v, tol=0.0):
        u0, u1, v0, v1 = s.r
        return u0 - tol <= u <= u1 + tol and v0 - tol <= v <= v1 + tol


class Cyl:
    def __init__(s, name, c, r, zt, wm, rm, seg):
        s.name, s.c, s.rad, s.top, s.wm, s.rm, s.seg = name, c, r, zt + FLAT_LIFT, wm, rm, seg

    def h(s, u, v):
        return s.top

    def has(s, u, v, tol=0.0):
        return math.hypot(u - s.c[0], v - s.c[1]) <= s.rad + tol


BL = [Blk(*b) for b in BLOCKS]
CY = [Cyl(*c) for c in CYLS]
BY = {b.name: b for b in BL + CY}
NOCOVER = {"M_ServiceCanopy", "M_NorthTower"}          # open below (canopy 4.5 m over the court; portal)


def cover(u, v, me=None):
    best = -1e9
    for b in BL + CY:
        if b is me or b.name in NOCOVER:
            continue
        if b.has(u, v):
            best = max(best, b.h(u, v))
    return best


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


mat("MAT_BuffBrick", (0.80, 0.72, 0.56), 0.85)          # pale buff brick (Street View: cream-tan, all elevations)
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)          # pier caps, lintel band, belts, copings, sills
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)            # east-rotunda columns, grey base on the south face
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)          # green-framed windows
mat("MAT_GlassLight", (0.38, 0.50, 0.52), 0.06, 0.3, cull=False)     # 2016 addition, Forbes glass box, canopy
mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)      # entrance doors / vestibules
mat("MAT_AtriumGlass", (0.30, 0.42, 0.45), 0.06, 0.3, cull=False)    # SE clerestory sloped glazing
mat("MAT_SkylightGlass", (0.78, 0.82, 0.85), 0.1, 0.2, cull=False)   # north-addition roof skylights
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)    # dark green window frames (Merson, south face, gym)
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.5, 0.4)    # black steel of the 2016 addition, curtain-wall grids
mat("MAT_MetalPanelDark", (0.30, 0.31, 0.32), 0.5, 0.3) # portal, addition panels, eave fascias + soffits
mat("MAT_MetalPanel", (0.70, 0.71, 0.71), 0.5, 0.3)     # rooftop units, penthouses
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.3)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)
mat("MAT_StonePanelGrey", (0.66, 0.64, 0.60), 0.8)     # light warm-grey square stone panels (Forbes portal, 2016 west face)

# review fix: glass sits at least GW in front of the wall plane it covers (depth precision ~2.4 cm at 200 m)
GW = 0.09


# ------------------------------------------------------------------ mesh builder (local (u, w, z), w outward)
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


def gmb():
    """builder in G coordinates (u, v, z)."""
    return MB(mapf=lambda u, v, z: G3(u, v, z))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNSEW"):
    if "T" in sides: mb.face([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: mb.face([(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)
    if "S" in sides: mb.face([(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: mb.face([(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "W" in sides: mb.face([(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "E" in sides: mb.face([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)


# ------------------------------------------------------------------ collections
KEYS = {"W": "COHON_UC_FACADE_WEST", "N": "COHON_UC_FACADE_NORTH", "E": "COHON_UC_FACADE_EAST",
        "S": "COHON_UC_FACADE_SOUTH", "ROOFS": "COHON_UC_ROOFS", "DETAIL": "COHON_UC_DETAIL"}
COLLS = {}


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


# ------------------------------------------------------------------ wall frames
SIDES = "WNES"
NRM = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}


def side_line(r, side):
    """(p0, p1) in G, left -> right seen from outside (outward normal on the right of the walk)."""
    u0, u1, v0, v1 = r
    return {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
            "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]


class Frame:
    """Wall-local frame from G point p0 to p1: u along the wall (0..L), w outward (right of the walk), z = world Z."""

    def __init__(s, p0, p1, key):
        s.key = key
        s.g0 = p0
        s.L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        s.t = ((p1[0] - p0[0]) / s.L, (p1[1] - p0[1]) / s.L)
        s.n = (s.t[1], -s.t[0])
        a = Vector((*W(*p0), 0))
        b = Vector((*W(*p1), 0))
        t = (b - a) / (b - a).length
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))

    def g(s, u, w=0.0):
        return (s.g0[0] + s.t[0] * u + s.n[0] * w, s.g0[1] + s.t[1] * u + s.n[1] * w)


def rect_frame(b, side):
    p0, p1 = side_line(b.r, side)
    return Frame(p0, p1, side)


def key_of(n):
    """facade collection from an outward G normal."""
    x, y = n
    if abs(x) >= abs(y):
        return "E" if x > 0 else "W"
    return "N" if y > 0 else "S"


def ground_out(fr, u):
    return max(gzu(*fr.g(u, d)) for d in (0.3, 1.0, 2.0))


def profile(b, fr, step=0.25):
    us = np.arange(step / 2, fr.L, step)
    lo, hi = [], []
    for u in us:
        pu, pv = fr.g(u, 0.3)
        lo.append(max(ground_out(fr, u), cover(pu, pv, me=b)))
        hi.append(b.h(*fr.g(u, -0.05)))
    return us, np.array(lo), np.array(hi)


def span_ok(us, lo, hi, a, bb, zlo, zhi):
    m = (us >= a) & (us <= bb)
    if not m.any():
        return False
    return bool(np.all(lo[m] <= zlo) and np.all(hi[m] >= zhi))


def runs_of(pairs):
    out, cur = [], []
    for u, ok in pairs:
        if ok:
            cur.append(u)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def face_floor(fr, us, lo):
    g = [gzu(*fr.g(u, 1.0)) for u in us]
    return round(float(np.median(g)) + 0.1, 2)


def lin_breaks(us, hi, step):
    """indices where hi(u) changes slope (hi is piecewise linear along a wall)."""
    idx = [0]
    for i in range(1, len(us) - 1):
        if abs((hi[i + 1] - hi[i]) - (hi[i] - hi[i - 1])) > 1e-3:
            idx.append(i)
    idx.append(len(us) - 1)
    return idx


# ------------------------------------------------------------------ window modules (shared mesh data)
MODS = {}
DR = 0.14                                    # surround projection = visible reveal (glass at w = 0.02)


def win_module(Ww, H, nv=1, nh=1, glass="MAT_Glass", frame="MAT_WindowFrameGreen", surround=None,
               sill="MAT_CastStone", lintel=False):
    """window in local coords: u centred on 0, z from the sill (0) to the head (H), w outward. Review fix: a plain
    punched opening (no surround): glass GW proud of the wall (never closer, depth fighting), a dark frame box around
    it (w 0..GW+0.05) with nv vertical and nh horizontal bars, cast-stone sill (+ optional lintel)."""
    key = f"FAC_Win_{Ww:.2f}_{H:.2f}_{nv}_{nh}_{glass}_{frame}_{surround}_{lintel}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    a, b = -Ww / 2, Ww / 2
    f = 0.08                                   # frame width
    fw = GW + 0.05                             # frame front
    if surround:                               # optional raised surround, glass still GW in front of the wall
        o0, o1 = a - 0.12, b + 0.12
        mb.box(o0, a - f, 0, fw + 0.06, 0, H, surround, "FLR")
        mb.box(b + f, o1, 0, fw + 0.06, 0, H, surround, "FLR")
        mb.box(o0, o1, 0, fw + 0.06, H + f, H + f + 0.12, surround, "FTDLR")
    mb.rect_w(a, b, 0, H, GW, 1, glass)
    # perimeter frame (outer sides close the gap to the wall)
    mb.box(a - f, a, 0, fw, 0, H + f, frame, "FLR")
    mb.box(b, b + f, 0, fw, 0, H + f, frame, "FLR")
    mb.box(a, b, 0, fw, H, H + f, frame, "FTD")
    for k in range(1, nv + 1):
        um = a + (b - a) * k / (nv + 1)
        mb.box(um - 0.035, um + 0.035, GW, GW + 0.04, 0, H, frame, "FLR")
    for k in range(1, nh + 1):
        zt = H * k / (nh + 1) if nh > 1 else H - min(0.7, H * 0.3)
        mb.box(a, b, GW, GW + 0.04, zt - 0.035, zt + 0.035, frame, "FTD")
    mb.box(a - f - 0.05, b + f + 0.05, 0.0, fw + 0.06, -0.12, 0.0, sill, "FTDLR")
    if lintel:
        mb.box(a - f - 0.05, b + f + 0.05, 0.0, fw + 0.03, H + f, H + f + 0.25, sill, "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


# window kinds: (width, height, vertical bars, horizontal bars)
WK = {"shop": (1.9, 3.0, 1, 1), "punch": (1.3, 2.1, 1, 1), "upper": (1.4, 2.3, 1, 1), "narrow": (0.55, 1.3, 0, 1),
      "tall": (2.6, 6.2, 2, 4), "cler": (3.4, 1.9, 2, 0), "bay4": (2.4, 2.6, 3, 3)}
REPORT = {"windows": {}, "faces": {}}


def window_row(name, fr, us, lo, hi, kind, sill_z, pitch, key, margin=0.6, skip_u=(), lo_above=None, sill_tol=0.3,
               n_max=None, **kw):
    """a row of equal windows centred on the face at pitch, only on exposed spans; runs become arrayed objects."""
    Ww, H, nv, nh = WK[kind]
    L = fr.L
    n = int((L - Ww - 1.2) // pitch) + 1
    if n_max is not None:
        n = min(n, n_max)
    if n <= 0:
        return 0
    cs = [L / 2 + (i - (n - 1) / 2) * pitch for i in range(n)]
    ok = []
    for c in cs:
        a, b = c - Ww / 2 - 0.35, c + Ww / 2 + 0.35
        good = a > 0.3 and b < L - 0.3 and span_ok(us, lo, hi, a, b, sill_z - sill_tol, sill_z + H + margin)
        good = good and not any(q0 < b and q1 > a for q0, q1 in skip_u)
        if good and lo_above is not None:
            m_ = (us >= a) & (us <= b)
            good = bool(np.all(lo[m_] >= lo_above))
        ok.append(good)
    me = win_module(Ww, H, nv, nh, **kw)
    placed, i = 0, 0
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and ok[j + 1]:
            j += 1
        place(f"{name}_{i}", me, fr.M, cs[i], 0, sill_z, key, j - i + 1, pitch)
        placed += j - i + 1
        i = j + 1
    return placed


def belt(mb, us, lo, hi, z0, z1, proud=0.07, m="MAT_CastStone", step=0.25):
    for run in runs_of([(u, l <= z0 - 0.05 and h >= z1 + 0.3) for u, l, h in zip(us, lo, hi)]):
        if len(run) >= 4:
            mb.box(run[0] - step / 2, run[-1] + step / 2, 0, proud, z0, z1, m, "FTDLR")


def coping(mb, us, lo, hi, step=0.25, m="MAT_CastStone"):
    """parapet coping along exposed flat roof edges: follows hi in linear pieces."""
    for run in runs_of([(u, h - l > 0.6) for u, l, h in zip(us, lo, hi)]):
        if len(run) < 3:
            continue
        m_ = (us >= run[0]) & (us <= run[-1])
        uu, hh = us[m_], hi[m_]
        if hh.max() - hh.min() > 0.02:            # sloped top: skip (eave() handles pitched edges)
            continue
        z = float(hh.max())
        mb.box(uu[0] - step / 2, uu[-1] + step / 2, -0.3, 0.08, z - 0.28, z + 0.05, m, "FTDLR")


def eave(mb, us, lo, hi, depth=0.5, drop=0.45, step=0.25):
    """dark metal eave: fascia + soffit under the roof edge, following hi(u) (gables rake)."""
    for run in runs_of([(u, h - l > 1.0) for u, l, h in zip(us, lo, hi)]):
        if len(run) < 3:
            continue
        m_ = (us >= run[0]) & (us <= run[-1])
        uu, hh = us[m_], hi[m_]
        uu = np.concatenate(([uu[0] - step / 2], uu, [uu[-1] + step / 2]))
        hh = np.concatenate(([hh[0] - (hh[1] - hh[0]) / 2], hh, [hh[-1] + (hh[-1] - hh[-2]) / 2]))
        br = lin_breaks(uu, hh, step)
        for i0, i1 in zip(br[:-1], br[1:]):
            a, b, za, zb = uu[i0], uu[i1], hh[i0], hh[i1]
            k = "MAT_MetalPanelDark"
            mb.face([(a, depth, za - drop), (b, depth, zb - drop), (b, depth, zb), (a, depth, za)], (0, 1, 0), k)
            mb.face([(a, 0, za - drop), (b, 0, zb - drop), (b, depth, zb - drop), (a, depth, za - drop)], (0, 0, -1), k)
            mb.face([(a, 0, za), (b, 0, zb), (b, depth, zb), (a, depth, za)], (0, 0, 1), k)
        a, za = uu[0], hh[0]
        b, zb = uu[-1], hh[-1]
        mb.face([(a, 0, za - drop), (a, depth, za - drop), (a, depth, za), (a, 0, za)], (-1, 0, 0), "MAT_MetalPanelDark")
        mb.face([(b, 0, zb - drop), (b, depth, zb - drop), (b, depth, zb), (b, 0, zb)], (1, 0, 0), "MAT_MetalPanelDark")


def glass_wall(name, fr, ua, ub, za, zb, key, glass="MAT_GlassLight", pitch=1.5, rows=(), mull="MAT_MullionDark",
               w=GW, depth=0.1, fins=None):
    """curtain glazing proud of the wall by w with a mullion grid; optional deep fins (pitch, width, depth)."""
    mb = MB()
    if ub - ua < 0.3 or zb - za < 0.3:
        return None
    mb.rect_w(ua, ub, za, zb, w, 1, glass)
    n = max(1, int(round((ub - ua) / pitch)))
    for i in range(n + 1):
        u = ua + (ub - ua) * i / n
        mb.box(u - 0.04, u + 0.04, w, w + depth, za, zb, mull, "FLR")
    for z in list(rows) + [za, zb]:
        mb.box(ua, ub, w, w + depth, z - 0.05, z + 0.05, mull, "FTD")
    if fins:
        fp, fw, fd = fins
        nf = max(1, int(round((ub - ua) / fp)))
        for i in range(nf + 1):
            u = ua + (ub - ua) * i / nf
            mb.box(u - fw / 2, u + fw / 2, 0, fd, za - 0.2, zb + 0.2, mull, "FLRT")
    return emit(name, mb, fr.M, key, collide=False)


def louvre_band(name, fr, ua, ub, za, zb, key):
    mb = MB()
    mb.box(ua, ub, 0, 0.1, za, zb, "MAT_Louvre", "FTDLR")
    z = za + 0.15
    k = 0
    while z < zb - 0.1 and k < 10:
        mb.box(ua, ub, 0.1, 0.14, z, z + 0.05, "MAT_Louvre", "FTD")
        z += 0.3
        k += 1
    return emit(name, mb, fr.M, key, collide=False)


def door(mb, u0, u1, z0, H, w=GW, leaves=2):
    """glazed door set (dark glass, green frames) with a transom light."""
    mb.rect_w(u0, u1, z0, z0 + H + 0.8, w, 1, "MAT_GlassDark")
    for k in range(1, leaves):
        u = u0 + (u1 - u0) * k / leaves
        mb.box(u - 0.05, u + 0.05, w, w + 0.06, z0, z0 + H + 0.8, "MAT_WindowFrameGreen", "FLR")
    # perimeter frame from the wall plane out (no open gap behind the glass)
    mb.box(u0 - 0.1, u0, 0, w + 0.06, z0, z0 + H + 0.9, "MAT_WindowFrameGreen", "FLR")
    mb.box(u1, u1 + 0.1, 0, w + 0.06, z0, z0 + H + 0.9, "MAT_WindowFrameGreen", "FLR")
    mb.box(u0, u1, 0, w + 0.06, z0 + H + 0.8, z0 + H + 0.9, "MAT_WindowFrameGreen", "FTD")
    mb.box(u0, u1, w, w + 0.06, z0 + H - 0.05, z0 + H + 0.05, "MAT_WindowFrameGreen", "FTD")
    # threshold / step down to the paving (review: door sets stood 0.13-0.19 above the DEM)
    mb.box(u0 - 0.2, u1 + 0.2, 0, w + 0.45, z0 - 0.45, z0, "MAT_Concrete", "FTLR")


# ================================================================== massing edits
clear_colls()
mcoll = bpy.data.collections[PARENT + "_MASSING"]


def set_mesh(obj_name, mb):
    o = bpy.data.objects[obj_name]
    me = mb.mesh(obj_name + "_new")
    old = o.data
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = obj_name


# portal on Forbes (Street View Nov 2017): dark-grey canopy slab on one square pier at its west end, open below
NT = BY["M_NorthTower"]
u0, u1, v0, v1 = NT.r
ztop = NT.h(0, 0)
gnt = min(gzu(u, v) for u in (u0, u1) for v in (v0, v1))
pm = gmb()
# review fix (Wikimedia 2016 main-entrance photos): the L-frame and its soffit are light warm-grey stone panels
gbox(pm, u0, u1, v0, v1, ztop - 1.3, ztop, "MAT_StonePanelGrey")
gbox(pm, u0, u0 + 1.2, v1 - 1.2, v1, gnt - 1.0, ztop - 1.3, "MAT_StonePanelGrey", "NSEW")
set_mesh("M_NorthTower", pm)
REPORT["portal"] = dict(soffit=round(ztop - 1.3, 2), top=round(ztop, 2), ground=round(gnt, 2))

# material vocabulary on the massing
MAT_SWAP = {
    "M_NorthAdd": ("MAT_MetalPanelDark", None), "M_NorthAdd_Front": ("MAT_MetalPanelDark", None),
    "M_NorthAdd_FrontBand": ("MAT_MetalPanelDark", None), "M_NorthAdd_WestParapet": ("MAT_StonePanelGrey", None),
    "M_NorthAdd_FrontBox": ("MAT_MetalPanelDark", None),
    "M_Podium_NorthBand": ("MAT_StonePanelGrey", None), "M_NorthTower_Link": ("MAT_GlassDark", None),
    "M_ServiceCanopy": ("MAT_MullionDark", "MAT_GlassLight"),
    "M_MechPenthouse": ("MAT_MetalPanel", None), "M_MechPenthouse_S": ("MAT_MetalPanel", None),
    "M_MechStack": ("MAT_MetalPanel", None), "M_AudEast_Vent": ("MAT_MetalPanel", None),
    "M_Gym_Monitor": ("MAT_MetalPanel", None),
}
for o in mcoll.objects:
    me = o.data
    if o.name in MAT_SWAP and o.name != "M_NorthTower":
        wmat, rmat = MAT_SWAP[o.name]
        if wmat:
            me.materials[0] = bpy.data.materials[wmat]
        if rmat:
            me.materials[1] = bpy.data.materials[rmat]
# SE clerestory: south-facing slope is the glazed clerestory (lidar returns drop out on it)
_cl = bpy.data.objects["M_SouthEast_Clerestory"].data
if "MAT_AtriumGlass" not in [m.name for m in _cl.materials]:
    _cl.materials.append(bpy.data.materials["MAT_AtriumGlass"])
_gi = [m.name for m in _cl.materials].index("MAT_AtriumGlass")
# review fix: only a strip just below the ridge is glazed (v -144.0 .. -142.33, Google obliques; lidar dropout at
# v -142.5); the rest of the south slope (v -146.4 .. -144.0) is standing-seam metal. Split the slope at v -144.0.
CLER_GLASS_V = -144.0
_bm = bmesh.new()
_bm.from_mesh(_cl)
bmesh.ops.bisect_plane(_bm, geom=_bm.verts[:] + _bm.edges[:] + _bm.faces[:], plane_co=G3(0.0, CLER_GLASS_V, 0.0),
                       plane_no=Vector((-S_, C_, 0.0)), dist=1e-4)
_bm.to_mesh(_cl)
_bm.free()
_mr = [m.name for m in _cl.materials].index("MAT_MetalRoof")
for p in _cl.polygons:
    nx, ny = G(p.normal.x, p.normal.y)
    if p.normal.z > 0.3 and ny < -0.2:
        cu_, cv_ = G(p.center.x, p.center.y)
        p.material_index = _gi if cv_ > CLER_GLASS_V else _mr

# 2016 addition, west face (review; Wikimedia 2016 photos): opaque grey stone panels, not a curtain wall
_na = bpy.data.objects["M_NorthAdd"].data
if "MAT_StonePanelGrey" not in [m.name for m in _na.materials]:
    _na.materials.append(bpy.data.materials["MAT_StonePanelGrey"])
_si = [m.name for m in _na.materials].index("MAT_StonePanelGrey")
for p in _na.polygons:
    nx, ny = G(p.normal.x, p.normal.y)
    if nx < -0.9 and abs(p.normal.z) < 0.3:
        p.material_index = _si


# ---- notched solids (review fixes 3 and 6): extrude a (s, z) section along u or v. The notch is the walk-through
# arcade under the upper storeys: the Cut loggia (west bar) and the pavilions' Forbes / south arcades.
def prism(name, axis, a0, a1, sec, wall, roof, soffit="MAT_CastStone", caps=(True, True), extra=()):
    """axis 'v': sec is [(u, z)] extruded along v a0..a1; axis 'u': sec is [(v, z)] extruded along u a0..a1.
    caps: emit the section caps at a0 / a1 (False where a neighbour's coplanar wall closes it).
    extra: [(end, poly, sign)] more faces in the end planes (poly in (s, z), sign = facing along the axis)."""
    def P(s_, a, z):
        return (s_, a, z) if axis == "v" else (a, s_, z)

    def ax(sg):
        return (0, sg, 0) if axis == "v" else (sg, 0, 0)

    n = len(sec)
    area = sum(sec[i][0] * sec[(i + 1) % n][1] - sec[(i + 1) % n][0] * sec[i][1] for i in range(n))
    if area < 0:
        sec = sec[::-1]
    zb = min(z for _, z in sec)
    mb = gmb()
    for i in range(n):
        (s0, z0), (s1, z1) = sec[i], sec[(i + 1) % n]
        ns, nz = (z1 - z0), -(s1 - s0)
        ln = math.hypot(ns, nz)
        ns, nz = ns / ln, nz / ln
        m = roof if nz > 0.3 else (soffit if nz < -0.5 and (z0 + z1) / 2 > zb + 0.5 else wall)
        mb.face([P(s0, a0, z0), P(s1, a0, z1), P(s1, a1, z1), P(s0, a1, z0)], (ns, 0, nz) if axis == "v" else (0, ns, nz), m)
    for k, (a, sg) in enumerate(((a0, -1), (a1, 1))):
        if caps[k]:
            mb.face([P(s_, a, z) for s_, z in sec], ax(sg), wall)
    for k, poly, sg in extra:
        mb.face([P(s_, a0 if k == 0 else a1, z) for s_, z in poly], ax(sg), wall)
    set_mesh(name, mb)


def zbot_of(name):
    return min(v.co.z for v in bpy.data.objects[name].data.vertices)


# west bar: the giant-order loggia. Piers and the upper wall stand on the lidar line (u 289.4; roof edge 289.0, eave
# lip 289.1); the ground storeys sit back on a wall at LOGGIA_BACK (3.1 m deep walk-through arcade, Wikimedia photos).
WB = BY["M_WestBar"]
LOGGIA_BACK = 292.5
_fr = rect_frame(WB, "W")
_us, _lo, _hi = profile(WB, _fr)
F_LOGGIA = face_floor(_fr, _us, _lo)
Z_LOGGIA = F_LOGGIA + 7.6                         # loggia head = underside of the upper wall (soffit, cast stone)
_zt = WB.h(0, 0)
_zb = zbot_of("M_WestBar")
prism("M_WestBar", "v", WB.r[2], WB.r[3],
      [(WB.r[0], Z_LOGGIA), (WB.r[0], _zt), (WB.r[1], _zt), (WB.r[1], _zb), (LOGGIA_BACK, _zb), (LOGGIA_BACK, Z_LOGGIA)],
      "MAT_BuffBrick", "MAT_RoofMembrane", caps=(False, False))   # both ends lie in the pavilions' walls

# pavilions: the long faces (north pavilion N, south pavilion S) have a ground storey recessed PAV_DN behind piers
PAV_DN, PAV_ZN = 2.0, 5.0
PAV = {}
for _name, _sd in (("M_NorthPavilion", "N"), ("M_SouthPavilion", "S")):
    b = BY[_name]
    u0, u1, v0, v1 = b.r
    _fr = rect_frame(b, _sd)
    _us, _lo, _hi = profile(b, _fr)
    F_ = face_floor(_fr, _us, _lo)
    zn = F_ + PAV_ZN
    zb = zbot_of(_name)
    (pa, pb_, pc), (qa, qb, qc) = b.P                    # the two gable planes, both independent of u
    vr = (qa - pa) / (pc - qc)                           # ridge line
    top = [(v0, b.h(u0, v0)), (vr, b.h(u0, vr)), (v1, b.h(u0, v1))]
    if _sd == "N":
        vn = v1 - PAV_DN
        sec = [(v0, zb), (vn, zb), (vn, zn), (v1, zn)] + top[::-1]
        notch = [(vn, zb), (v1, zb), (v1, zn), (vn, zn)]
    else:
        vn = v0 + PAV_DN
        sec = [(v0, zn), (vn, zn), (vn, zb), (v1, zb)] + top[::-1]
        notch = [(v0, zb), (vn, zb), (vn, zn), (v0, zn)]
    full = [(v0, zb), (v1, zb)] + top[::-1]
    # west end: the full gable cap outside plus a face looking into the arcade (the corner pier closes it);
    # east end: the north pavilion abuts the podium's west wall, the south pavilion's arcade opens to the east
    prism(_name, "u", u0, u1, sec, "MAT_BuffBrick", "MAT_MetalRoof", caps=(False, True),
          extra=[(0, full, -1), (0, notch, 1)])
    PAV[_name] = dict(F=F_, zn=zn, vn=vn)

# rotunda over Merson Courtyard (review fix 1): a ring, not a lid. Wall to the rim (34.64), top annulus r 8.5-10.1,
# inner wall down to the well deck; the sawtooth louvres stand on it (ROOF_Rotunda_Louvres).
RO = BY["M_Rotunda"]
RO_RIN, RO_FLOOR = 8.3, 33.0             # ring r 8.3-10.1 (lidar 34.6 in to r ~8.4); well deck 33.0
_cu, _cv = RO.c
_k = RO.seg
_zb = zbot_of("M_Rotunda")
_ring = [(math.cos(2 * math.pi * i / _k), math.sin(2 * math.pi * i / _k)) for i in range(_k)]


def _po(c, s_, r, z):
    return (_cu + r * c, _cv + r * s_, z)


rm_ = gmb()
for i in range(_k):
    (c0, s0), (c1, s1) = _ring[i], _ring[(i + 1) % _k]
    cm_, sm_ = (c0 + c1) / 2, (s0 + s1) / 2
    rm_.face([_po(c0, s0, RO.rad, _zb), _po(c1, s1, RO.rad, _zb), _po(c1, s1, RO.rad, RO.top), _po(c0, s0, RO.rad, RO.top)],
             (cm_, sm_, 0), "MAT_BuffBrick")
    rm_.face([_po(c0, s0, RO_RIN, RO.top), _po(c1, s1, RO_RIN, RO.top), _po(c1, s1, RO.rad, RO.top), _po(c0, s0, RO.rad, RO.top)],
             (0, 0, 1), "MAT_RoofMembrane")
    rm_.face([_po(c0, s0, RO_RIN, RO_FLOOR), _po(c1, s1, RO_RIN, RO_FLOOR), _po(c1, s1, RO_RIN, RO.top), _po(c0, s0, RO_RIN, RO.top)],
             (-cm_, -sm_, 0), "MAT_BuffBrick")
rm_.face([_po(c, s_, RO_RIN, RO_FLOOR) for c, s_ in _ring], (0, 0, 1), "MAT_RoofMembrane")
rm_.face([_po(c, s_, RO.rad, _zb) for c, s_ in _ring], (0, 0, -1), "MAT_BuffBrick")
set_mesh("M_Rotunda", rm_)

for o in mcoll.objects:
    box_uv(o.data)

# ================================================================== elevations
STYLE = {
    # rows: (offset above the face floor, kind); belts: offsets; top: eave | coping
    "court": dict(rows=[(0.7, "shop"), (5.9, "upper")], belts=[5.0], top="coping", pitch=4.0),
    "block": dict(rows=[(0.8, "shop"), (5.9, "upper"), (10.3, "punch")], belts=[5.0, 9.5], top="coping", pitch=4.0),
    "blockeave": dict(rows=[(0.8, "shop"), (5.9, "upper"), (10.3, "punch")], belts=[5.0, 9.5], top="eave", pitch=4.0),
    "gym": dict(top="eave"),
    "seS": dict(top="eave"),
    "loggia": dict(top="eave"),
    "pavend": dict(top="eave"),
    "curtain": dict(top=None),
    "panelwin": dict(top=None),
    "glassbox": dict(top=None),
    "louvre": dict(top=None),
    "glassbay": dict(top=None),
    "pavside": dict(top="eave"),
    "stonewin": dict(top=None),
    "none": dict(top=None),
}
BSTYLE = {
    "M_WestBar": "blockeave", "M_NorthPavilion": "blockeave", "M_SouthPavilion": "blockeave",
    "M_MiddleBlock": "block", "M_MiddleBlock_N": "block", "M_Auditorium": "block", "M_StairBox": "block",
    "M_AudEast": "block", "M_AudEast_S": "block", "M_AudEast_N": "block", "M_AudEast_W": "block",
    "M_Gym": "gym", "M_MidEast": "block", "M_MidEast_S": "block", "M_SouthEast": "block",
    "M_SouthEast_Clerestory": "seS",
    "M_NorthAdd": "panelwin", "M_NorthAdd_Front": "curtain", "M_NorthAdd_FrontBand": "none",
    "M_NorthAdd_WestParapet": "none", "M_Podium_NorthBand": "none",
    "M_MechPenthouse": "louvre", "M_MechPenthouse_S": "louvre", "M_MechStack": "louvre", "M_AudEast_Vent": "louvre",
    "M_Gym_Monitor": "louvre", "M_Gym_EastBay": "glassbay",
    "M_ServiceCanopy": "none", "M_NorthTower": "none", "M_NorthTower_Link": "none", "M_NorthAdd_FrontBox": "none",
}
SIDE_STYLE = {("M_WestBar", "W"): "loggia", ("M_NorthPavilion", "W"): "pavend", ("M_SouthPavilion", "W"): "pavend",
              ("M_Podium_North", "N"): "glassbox", ("M_NorthAdd", "E"): "curtain", ("M_NorthAdd", "W"): "stonewin",
              ("M_NorthAdd_Front", "W"): "none", ("M_Podium_Portal", "S"): "none", ("M_NorthPavilion", "N"): "pavside", ("M_SouthPavilion", "S"): "pavside",
              ("M_SouthEast", "S"): "none", ("M_SouthEast_Clerestory", "E"): "none", ("M_SouthEast_Clerestory", "W"): "none",
              ("M_SouthEast_Clerestory", "N"): "none", ("M_Gym_EastBay", "N"): "none", ("M_Gym_EastBay", "S"): "none"}
# the courtyard wings carry big projecting bay windows on the upper floor near the courtyard mouth (Street View)
BAYWIN = {("M_Podium_CourtW", "E"): 0.25, ("M_Podium_CourtE", "W"): 0.75}


def style_of(b, sd):
    if (b.name, sd) in SIDE_STYLE:
        return SIDE_STYLE[(b.name, sd)]
    if b.name in BSTYLE:
        return BSTYLE[b.name]
    if b.name.startswith("M_Podium"):
        return "court"
    return "block"


SIGNS = []
BLANK = {"M_Auditorium", "M_AudEast_Vent"}            # McConomy Auditorium: windowless brick box


def do_generic(b, sd, fr, us, lo, hi, st, F):
    S = STYLE[st]
    nm = f"FAC_{b.name[2:]}_{sd}"
    cnt = 0
    skip = []
    if (b.name, sd) in BAYWIN:
        uc = fr.L * BAYWIN[(b.name, sd)]
        skip.append((uc - 2.0, uc + 2.0))
    for k, (dz, kind) in enumerate(S["rows"] if b.name not in BLANK else []):
        cnt += window_row(f"{nm}_R{k}", fr, us, lo, hi, kind, F + dz, S["pitch"], sd,
                          margin=0.9 if S["top"] == "eave" else 0.6, skip_u=skip if k == 1 else ())
    # walls that rise above a lower roof (podium 27.8, SE block 30.1): one row of punched windows over that roof
    e = (lo > F + 3.5) & (hi - lo > 3.2)
    if e.any() and b.name not in BLANK:
        zl = float(np.percentile(lo[e], 90))
        cnt += window_row(f"{nm}_RU", fr, us, lo, hi, "punch", zl + 0.7, S["pitch"], sd, margin=0.5, lo_above=F + 3.5)
    mb = MB()
    for dz in S["belts"]:
        belt(mb, us, lo, hi, F + dz, F + dz + 0.3)
    # plinth at grade
    for run in runs_of([(u, abs(l - ground_out(fr, u)) < 0.05 and h > l + 3) for u, l, h in zip(us, lo, hi)]):
        if len(run) >= 4:
            mb.box(run[0] - 0.125, run[-1] + 0.125, 0, 0.05, F - 0.6, F + 0.5, "MAT_CastStone", "FTLR")
    if S["top"] == "coping":
        coping(mb, us, lo, hi)
    emit(nm + "_Bands", mb, fr.M, "DETAIL", collide=False)
    if S["top"] == "eave":
        em = MB()
        eave(em, us, lo, hi)
        emit(nm + "_Eave", em, fr.M, sd, collide=False)
    if (b.name, sd) in BAYWIN:                 # projecting green-framed bay window, upper floor
        uc = fr.L * BAYWIN[(b.name, sd)]
        z0 = F + 5.6
        bw = MB()
        bw.box(uc - 1.6, uc + 1.6, 0, 0.75, z0 - 0.3, z0, "MAT_WindowFrameGreen", "FTDLR")
        bw.box(uc - 1.6, uc + 1.6, 0, 0.75, z0 + 3.0, z0 + 3.3, "MAT_WindowFrameGreen", "FTDLR")
        bw.rect_w(uc - 1.5, uc + 1.5, z0, z0 + 3.0, 0.65, 1, "MAT_Glass")
        for k in range(5):
            u = uc - 1.5 + 0.75 * k
            bw.box(u - 0.05, u + 0.05, 0.65, 0.72, z0, z0 + 3.0, "MAT_WindowFrameGreen", "FLR")
        for z in (z0 + 0.75, z0 + 1.5, z0 + 2.25):
            bw.box(uc - 1.5, uc + 1.5, 0.65, 0.72, z - 0.04, z + 0.04, "MAT_WindowFrameGreen", "FTD")
        for s_ in (-1, 1):
            bw.face([(uc + s_ * 1.6, 0, z0), (uc + s_ * 1.6, 0.75, z0), (uc + s_ * 1.6, 0.75, z0 + 3.0),
                     (uc + s_ * 1.6, 0, z0 + 3.0)], (s_, 0, 0), "MAT_Glass")
        emit(nm + "_BayWindow", bw, fr.M, sd, collide=False)
        cnt += 1
    return cnt


def do_gym(b, sd, fr, us, lo, hi, F):
    """Wiegand Gymnasium (Street View Jun 2013, track side): blank pale brick with recessed blind panels in two tiers,
    a cast-stone sill belt, a clerestory band of 3-light windows between brick pilasters, deep dark eave."""
    nm = f"FAC_Gym_{sd}"
    ze = float(np.median(hi))                           # eave (30.8)
    zc0, zc1 = ze - 2.75, ze - 0.75                     # clerestory lights
    mb = MB()
    belt(mb, us, lo, hi, zc0 - 0.35, zc0, proud=0.12)
    pitch = 7.0
    n = int(fr.L // pitch)
    cs = [fr.L / 2 + (i - (n - 1) / 2) * pitch for i in range(n)]
    panels = 0
    for c in cs:
        for (za, zb) in ((F + 0.9, F + 4.4), (F + 4.9, zc0 - 0.9)):
            a, bb = c - 2.9, c + 2.9
            if zb - za < 1.5 or not span_ok(us, lo, hi, a - 0.3, bb + 0.3, za - 0.2, zb + 0.2):
                continue
            for (p0, p1, q0, q1) in ((a, bb, za, za + 0.22), (a, bb, zb - 0.22, zb), (a, a + 0.22, za, zb), (bb - 0.22, bb, za, zb)):
                mb.box(p0, p1, 0, 0.06, q0, q1, "MAT_BuffBrick", "FTDLR")
            panels += 1
    emit(nm + "_Panels", mb, fr.M, "DETAIL", collide=False)
    # review fix: S and W walls rise ~3 m over the podium (27.84 / 27.89): same clerestory, sill just above the roof
    cnt = window_row(nm + "_Cler", fr, us, lo, hi, "cler", zc0, 4.2, sd, margin=0.5,
                     sill_tol=0.12 if sd in ("S", "W") else 0.3)
    em = MB()
    eave(em, us, lo, hi, depth=0.7, drop=0.5)
    emit(nm + "_Eave", em, fr.M, sd, collide=False)
    REPORT["faces"][nm] = dict(panels=panels)
    return cnt


def do_seS(b, sd, fr, us, lo, hi, F):
    """south face of the SE (Rangos) block (Street View Jun 2013): tall green-framed windows (3 x 5 lights) between
    brick piers on a grey stone base, a stone belt, a row of narrow slit windows above, dark eave."""
    nm = f"FAC_SouthEast_{sd}"
    mb = MB()
    mb.box(0, fr.L, 0, 0.08, F - 0.6, F + 0.95, "MAT_Concrete", "FTLR")
    belt(mb, us, lo, hi, F + 8.2, F + 8.5, proud=0.1)
    emit(nm + "_Bands", mb, fr.M, "DETAIL", collide=False)
    cnt = window_row(nm + "_Tall", fr, us, lo, hi, "tall", F + 1.0, 5.4, sd, margin=1.0, n_max=9)
    cnt += window_row(nm + "_Slit", fr, us, lo, hi, "narrow", F + 9.3, 5.4, sd, margin=0.5, n_max=9)
    em = MB()
    eave(em, us, lo, hi, depth=0.6)
    emit(nm + "_Eave", em, fr.M, sd, collide=False)
    return cnt


def do_loggia(b, sd, fr, us, lo, hi, F):
    """west (Cut) elevation of the long bar (Street View Jun 2013 / Nov 2017; review: Wikimedia photos): a giant-order
    walk-through loggia of 19 two-storey openings. Slender piers stand flush with the upper wall on the lidar line
    (u 289.4); the ground storeys sit back on the wall at LOGGIA_BACK (3.1 m) with the doors, shop windows and a
    second-floor window per bay in deep shadow under a cast-stone soffit (massing prism). Above: a cast-stone lintel
    band, pilaster strips, one 3-light attic group per bay and a dark eave whose lip stays at u 289.1."""
    L = fr.L
    NB = 19
    pitch = L / NB
    PW, PD = 1.4, 1.0                                  # pier width along the face, depth into the arcade
    BWL = -(LOGGIA_BACK - b.r[0])                      # back wall plane (w = -3.1)
    zl = Z_LOGGIA
    ztop = float(np.min(hi))
    pm = MB()                                          # piers (collide: they stand in the walk zone)
    for k in range(NB + 1):
        c = k * pitch
        a, bb = max(c - PW / 2, 0.0), min(c + PW / 2, L)
        sides = "FB" + ("L" if a > 0 else "") + ("R" if bb < L else "")   # end piers abut the pavilion walls
        pm.box(a, bb, -PD, 0, F - 0.4, zl, "MAT_BuffBrick", sides)
    emit("FAC_WestBar_W_Piers", pm, fr.M, "W", collide=True)
    dm = MB()                                          # caps, plinths, lintel band, pilaster strips (detail)
    for k in range(NB + 1):
        c = k * pitch
        a, bb = max(c - PW / 2 - 0.08, 0.0), min(c + PW / 2 + 0.08, L)
        sides = "FB" + ("L" if a > 0 else "") + ("R" if bb < L else "")
        dm.box(a, bb, -PD - 0.08, 0.08, F - 0.4, F + 0.7, "MAT_CastStone", sides + "T")
        dm.box(a, bb, -PD - 0.1, 0.1, zl - 0.45, zl, "MAT_CastStone", sides + "D")
    dm.box(0, L, 0, 0.12, zl, zl + 0.4, "MAT_CastStone", "FTD")
    for k in range(NB + 1):                            # pilaster strips continue up the upper wall
        c = k * pitch
        dm.box(max(c - 0.5, 0), min(c + 0.5, L), 0, 0.08, zl + 0.4, ztop - 0.55, "MAT_BuffBrick", "FTLR")
    emit("FAC_WestBar_W_Trim", dm, fr.M, "DETAIL", collide=False)
    # on the back wall (w = BWL): ground-floor doors / shop windows + a second-floor window per bay
    om = MB(mapf=lambda u, w, z: V(u, w + BWL, z))
    doors = (4, 9, 14)
    for k in range(NB):
        c = (k + 0.5) * pitch
        if k in doors:
            door(om, c - 1.3, c + 1.3, F, 2.5, leaves=2)
        else:
            om.rect_w(c - 1.4, c + 1.4, F + 0.5, F + 3.4, GW, 1, "MAT_Glass")
            for u in (c - 1.45, c, c + 1.45):
                om.box(u - 0.06, u + 0.06, 0, GW + 0.06, F + 0.4, F + 3.5, "MAT_WindowFrameGreen", "FLR")
            for z in (F + 0.45, F + 2.6, F + 3.45):
                om.box(c - 1.4, c + 1.4, 0, GW + 0.06, z - 0.05, z + 0.05, "MAT_WindowFrameGreen", "FTD")
        om.rect_w(c - 0.9, c + 0.9, F + 4.4, F + 6.8, GW, 1, "MAT_Glass")
        for u in (c - 0.95, c, c + 0.95):
            om.box(u - 0.05, u + 0.05, 0, GW + 0.05, F + 4.4, F + 6.8, "MAT_WindowFrameGreen", "FLR")
        om.box(c - 0.9, c + 0.9, 0, GW + 0.05, F + 6.75, F + 6.85, "MAT_WindowFrameGreen", "FTD")
        om.box(c - 1.05, c + 1.05, 0.0, 0.2, F + 4.25, F + 4.4, "MAT_CastStone", "FTD")
    emit("FAC_WestBar_W_Openings", om, fr.M, "W", collide=False)
    # attic: one 3-light group per bay on the upper wall
    me = win_module(3.2, 2.4, 2, 0)
    za = ztop - 0.5 - 0.6 - 2.4
    place("FAC_WestBar_W_Attic", me, fr.M, pitch / 2, 0.0, za, "W", NB, pitch)
    em = MB()
    eave(em, us, np.minimum(lo, zl), hi, depth=b.r[0] - 289.1, drop=0.5)
    emit("FAC_WestBar_W_Eave", em, fr.M, "W", collide=False)
    REPORT["faces"]["loggia"] = dict(bays=NB, pitch=round(pitch, 3), floor=F, head=round(zl, 2), attic_sill=round(za, 2),
                                     back_wall_u=LOGGIA_BACK, depth=round(-BWL, 2))
    return NB * 3


def do_pavside(b, sd, fr, us, lo, hi, F):
    """long face of an end pavilion (review: Wikimedia photos): 4 bays between giant pilaster strips. The ground storey
    sits PAV_DN back behind piers (the south pavilion's is an open arcade), tall multi-light windows with dark frames on
    the second storey, a band of paired windows under a deep bracketed eave."""
    L = fr.L
    pv = PAV[b.name]
    zn = pv["zn"]
    NBAY = 4
    pitch = L / NBAY
    ze = float(np.min(hi))
    nm = f"FAC_{b.name[2:]}_{sd}"
    # piers run the full arcade depth (no back face: the arcade back wall is there). Ends: frame u = 0 is the east
    # end for N (inside the podium's west wall) and the closed west end for S; frame u = L is the closed west end for N
    # and the open east end of the south arcade.
    def pier_sides(a, bb):
        return "F" + ("L" if a > 0 else "") + ("R" if (bb < L or sd == "S") else "")

    pm = MB()
    for k in range(NBAY + 1):
        c = k * pitch
        a, bb = max(c - 0.65, 0.0), min(c + 0.65, L)
        pm.box(a, bb, -PAV_DN, 0, F - 0.4, zn, "MAT_BuffBrick", pier_sides(a, bb))
    emit(nm + "_Piers", pm, fr.M, sd, collide=True)
    dm = MB()
    dm.box(0, L, 0, 0.12, zn, zn + 0.4, "MAT_CastStone", "FTD")            # lintel band over the arcade
    for k in range(NBAY + 1):
        c = k * pitch
        a, bb = max(c - 0.73, 0.0), min(c + 0.73, L)
        if sd == "S" and k == NBAY:                    # open east end of the south arcade: plinth wraps the pier
            bb = L + 0.08
        dm.box(a, bb, -PAV_DN, 0.08, F - 0.4, F + 0.6, "MAT_CastStone", "T" + pier_sides(a, bb))
        dm.box(max(c - 0.5, 0), min(c + 0.5, L), 0, 0.16, zn + 0.4, ze - 0.55, "MAT_BuffBrick", "FTLR")   # giant pilasters
    dm.box(0, L, 0, 0.1, F + 10.0, F + 10.3, "MAT_CastStone", "FTD")       # belt under the window band
    emit(nm + "_Trim", dm, fr.M, "DETAIL", collide=False)
    # back wall of the arcade: doors in the two middle bays, shop windows in the outer bays
    om = MB(mapf=lambda u, w, z: V(u, w - PAV_DN, z))
    for k in range(NBAY):
        c = (k + 0.5) * pitch
        if k in (1, 2):
            door(om, c - 1.3, c + 1.3, F, 2.6, leaves=2)
            om.rect_w(c - 1.3, c + 1.3, F + 3.6, zn - 0.5, GW, 1, "MAT_Glass")
            om.box(c - 1.4, c + 1.4, 0, GW + 0.06, zn - 0.6, zn - 0.5, "MAT_WindowFrameGreen", "FTD")
        else:
            om.rect_w(c - 1.6, c + 1.6, F + 0.6, zn - 0.6, GW, 1, "MAT_Glass")
            for u in (c - 1.65, c - 0.55, c + 0.55, c + 1.65):
                om.box(u - 0.05, u + 0.05, 0, GW + 0.06, F + 0.5, zn - 0.5, "MAT_WindowFrameGreen", "FLR")
            for z in (F + 0.55, F + 3.0, zn - 0.55):
                om.box(c - 1.6, c + 1.6, 0, GW + 0.06, z - 0.05, z + 0.05, "MAT_WindowFrameGreen", "FTD")
    emit(nm + "_Openings", om, fr.M, sd, collide=False)
    # second storey: one tall multi-light window per bay; window band: a pair per bay under the eave
    place(nm + "_Tall", win_module(2.6, 3.6, 2, 3, frame="MAT_MullionDark"), fr.M, pitch / 2, 0, zn + 0.9, sd, NBAY, pitch)
    zb_ = ze - 0.5 - 0.35 - 2.0
    me2 = win_module(1.3, 2.0, 1, 0, frame="MAT_MullionDark")
    place(nm + "_BandA", me2, fr.M, pitch / 2 - 0.85, 0, zb_, sd, NBAY, pitch)
    place(nm + "_BandB", me2, fr.M, pitch / 2 + 0.85, 0, zb_, sd, NBAY, pitch)
    # deep eave on brackets
    em = MB()
    eave(em, us, np.full_like(us, -1e3), hi, depth=0.75, drop=0.5)
    n_br = int(L // 1.4)
    for i in range(n_br):
        u = L / 2 + (i - (n_br - 1) / 2) * 1.4
        em.box(u - 0.09, u + 0.09, 0, 0.6, ze - 0.95, ze - 0.5, "MAT_MetalPanelDark", "FTLR")
    emit(nm + "_Eave", em, fr.M, sd, collide=False)
    REPORT["faces"][nm] = dict(bays=NBAY, floor=F, arcade_head=round(zn, 2), eave=round(ze, 2))
    return NBAY * 3


def do_stonewin(b, sd, fr, us, lo, hi, F):
    """2016 addition, west face (review; Wikimedia 2016 photos): opaque grey stone panels (the massing face is
    MAT_StonePanelGrey) with one large recessed dark-framed window on the upper floor."""
    nm = f"FAC_{b.name[2:]}_{sd}"
    ex = (hi - lo) > 3.0
    if not ex.any():
        return 0
    ua, ub = float(us[ex].min()), float(us[ex].max())
    c = (ua + ub) / 2
    Ww, z0, z1, D = 6.0, F + 4.5, F + 9.1, 0.4
    a, bb = c - Ww / 2, c + Ww / 2
    mb = MB()                                       # deep stone reveal around the opening (0.4 m)
    for (p0, p1, q0, q1) in ((a - 0.5, a, z0 - 0.5, z1 + 0.5), (bb, bb + 0.5, z0 - 0.5, z1 + 0.5),
                             (a, bb, z0 - 0.5, z0), (a, bb, z1, z1 + 0.5)):
        mb.box(p0, p1, 0, D, q0, q1, "MAT_StonePanelGrey", "FTDLR")
    mb.rect_w(a, bb, z0, z1, GW, 1, "MAT_GlassDark")
    for u in np.linspace(a, bb, 4):
        mb.box(u - 0.07, u + 0.07, 0, GW + 0.08, z0, z1, "MAT_MullionDark", "FLR")
    for z in (z0 + 0.07, (z0 + z1) / 2, z1 - 0.07):
        mb.box(a, bb, 0, GW + 0.08, z - 0.07, z + 0.07, "MAT_MullionDark", "FTD")
    mb.box(ua, ub, 0, 0.1, F - 0.5, F + 0.3, "MAT_CastStone", "FTLR")      # plinth
    emit(nm + "_Window", mb, fr.M, sd, collide=False)
    REPORT["faces"][nm] = dict(window=(round(a, 2), round(bb, 2), round(z0, 2), round(z1, 2)))
    return 1


def do_pavend(b, sd, fr, us, lo, hi, F):
    """west gable end of an end pavilion (Street View Nov 2017, north pavilion from the Cut): two broad piers framing a
    recessed slot with the entrance (two slim columns) at grade, a projecting 4 x 4-light glazed bay, a small window
    above it; the pediment in the pier plane with a dark raking eave."""
    L = fr.L
    PW = 2.8
    D = 0.8
    ze = float(min(hi[0], hi[-1]))                      # eave height at the corners
    nm = f"FAC_{b.name[2:]}_W"
    pm = MB()
    pm.box(0, PW, 0, D, F - 0.4, ze - 0.46, "MAT_BuffBrick", "FLR")          # up to the eave soffit (no
    pm.box(L - PW, L, 0, D, F - 0.4, ze - 0.46, "MAT_BuffBrick", "FLR")      # coplanar ends with the eave)
    # pediment / upper slot wall in the pier plane: polygon under the roof line from ze up
    us_ = np.linspace(0, L, 25)
    hz = [b.h(*fr.g(u, -0.05)) for u in us_]
    top = [(u, D, z) for u, z in zip(us_, hz)]
    zslot = F + 12.9                                    # slot head: the wall closes above the small window
    pm.face([(0, D, zslot), (L, D, zslot)] + top[::-1], (0, 1, 0), "MAT_BuffBrick")
    pm.box(PW, L - PW, 0, D, zslot - 0.01, zslot + 0.01, "MAT_BuffBrick", "D")
    emit(nm + "_Piers", pm, fr.M, "W", collide=True)
    om = MB()
    c0, c1 = PW, L - PW
    uc = L / 2
    door(om, c0 + 0.4, c1 - 0.4, F, 2.6, leaves=2)                     # entrance at the slot back
    for u in (c0 + 0.6, c1 - 0.6):                                       # two slim columns
        om.box(u - 0.18, u + 0.18, 0.3, 0.66, F, F + 4.4, "MAT_CastStone", "FBLR")
    om.box(c0, c1, 0, D, F + 4.4, F + 4.8, "MAT_CastStone", "FD")         # head beam over the entrance
    # glazed bay: F+5.2 .. F+10.6, projecting to w 0.6 (front + sides glass, dark frame)
    za, zb = F + 5.2, F + 10.6
    ga, gb = c0 + 0.25, c1 - 0.25
    om.rect_w(ga, gb, za, zb, 0.6, 1, "MAT_GlassLight")
    for s_, u in ((-1, ga), (1, gb)):
        om.face([(u, 0, za), (u, 0.6, za), (u, 0.6, zb), (u, 0, zb)], (s_, 0, 0), "MAT_GlassLight")
    om.box(ga - 0.1, gb + 0.1, 0, 0.7, za - 0.3, za, "MAT_MullionDark", "FTDLR")
    om.box(ga - 0.1, gb + 0.1, 0, 0.7, zb, zb + 0.3, "MAT_MullionDark", "FTDLR")
    for k in range(5):
        u = ga + (gb - ga) * k / 4
        om.box(u - 0.04, u + 0.04, 0.6, 0.66, za, zb, "MAT_MullionDark", "FLR")
    for k in range(1, 4):
        z = za + (zb - za) * k / 4
        om.box(ga, gb, 0.6, 0.66, z - 0.04, z + 0.04, "MAT_MullionDark", "FTD")
    emit(nm + "_Slot", om, fr.M, "W", collide=False)
    place(nm + "_TopWin", win_module(0.7, 1.4, 0, 1), fr.M, uc, D, zslot - 1.9, "W")
    place(nm + "_PedWin", win_module(0.7, 1.1, 0, 0), fr.M, uc, D, ze + 0.25, "W")
    em = MB()
    us2 = np.arange(0.125, L, 0.25)
    hi2 = np.array([b.h(*fr.g(u, -0.05)) for u in us2])
    eave(em, us2, np.full_like(us2, -1e3), hi2, depth=D + 0.5, drop=0.45)
    em.box(0, L, D, D + 0.25, ze - 0.45, ze - 0.1, "MAT_MetalPanelDark", "FTDLR")   # pediment base cornice
    emit(nm + "_Eave", em, fr.M, "W", collide=False)
    return 3


def do_curtain(b, sd, fr, us, lo, hi, F, kind):
    """2016 addition (Machado Silvetti; Street View Nov 2017 from Forbes): two-storey glass box in a black steel frame:
    full-height column fins, a heavy floor band, deep roof fascia, buff stone plinth. Service-court side: dark panels
    with tall glazed strips."""
    nm = f"FAC_{b.name[2:]}_{sd}"
    zt = float(np.min(hi))
    cnt = 0
    for run in runs_of([(u, h - l > 3.0) for u, l, h in zip(us, lo, hi)]):
        if run[-1] - run[0] < 1.5:
            continue
        a, bb = run[0] - 0.125, run[-1] + 0.125
        zl = float(np.max(lo[(us >= run[0]) & (us <= run[-1])]))
        z0 = max(zl, F) + 0.4
        if kind == "curtain":
            glass_wall(f"{nm}_Glass_{int(a)}", fr, a + 0.2, bb - 0.2, z0, zt - 1.1, sd, pitch=1.27,
                       rows=[F + 2.9, F + 5.3, F + 7.6], fins=(3.8, 0.35, 0.45))
            mb = MB()
            mb.box(a, bb, 0, 0.55, F + 4.5, F + 5.3, "MAT_MullionDark", "FTDLR")      # floor band
            mb.box(a, bb, 0, 0.6, zt - 1.1, zt, "MAT_MullionDark", "FTDLR")            # roof fascia
            mb.box(a, bb, 0, 0.12, F - 0.5, z0, "MAT_CastStone", "FTLR")               # plinth
            emit(f"{nm}_Frame_{int(a)}", mb, fr.M, sd, collide=False)
        else:
            n = int((bb - a - 1.0) // 4.5)
            for i in range(n):
                c = a + (bb - a) / 2 + (i - (n - 1) / 2) * 4.5
                glass_wall(f"{nm}_Strip_{int(a)}_{i}", fr, c - 0.9, c + 0.9, z0 + 0.4, zt - 1.4, sd, pitch=0.9,
                           rows=[F + 4.9], glass="MAT_GlassLight")
            mb = MB()
            mb.box(a, bb, 0, 0.3, zt - 0.8, zt, "MAT_MullionDark", "FTDLR")
            emit(f"{nm}_Fascia_{int(a)}", mb, fr.M, sd, collide=False)
        cnt += 1
    return cnt


def do_glassbox(b, sd, fr, us, lo, hi, F):
    """Forbes-side glass box between the north pavilion and the addition (Street View Nov 2017): two-storey curtain wall
    in a dark-grey frame; the band above (M_Podium_NorthBand) is a dark fascia."""
    nm = f"FAC_{b.name[2:]}_{sd}"
    cnt = 0
    for run in runs_of([(u, h - l > 3.0 and l < F + 0.6) for u, l, h in zip(us, lo, hi)]):
        if run[-1] - run[0] < 1.5:
            continue
        m_ = (us >= run[0]) & (us <= run[-1])
        zl = float(np.max(lo[m_]))
        zt = float(np.min(hi[m_]))
        glass_wall(f"{nm}_Glass_{cnt}", fr, run[0] + 0.1, run[-1] - 0.1, max(zl, F) + 0.3, zt - 0.6, sd, pitch=1.5,
                   rows=[F + 3.0, F + 5.0])
        cnt += 1
    return cnt


def do_louvre(b, sd, fr, us, lo, hi):
    cnt = 0
    for run in runs_of([(u, h - l > 1.2) for u, l, h in zip(us, lo, hi)]):
        if run[-1] - run[0] > 1.2:
            m = (us >= run[0]) & (us <= run[-1])
            zl = float(max(lo[m])) + 0.3
            zh = float(min(hi[m])) - 0.3
            if zh - zl > 0.6:
                louvre_band(f"FAC_{b.name[2:]}_{sd}_Louvre", fr, run[0] + 0.3, run[-1] - 0.3, zl, zh, sd)
                cnt += 1
    return cnt


def do_glassbay(b, sd, fr, us, lo, hi, F):
    """gym east entrance bay (Street View Jun 2013): green-framed glazing over the doors."""
    m = hi - lo > 2
    if not m.any():
        return 0
    zl = float(np.max(lo[m]))
    zt = float(np.min(hi[m]))
    glass_wall(f"FAC_GymEastBay_{sd}_Glass", fr, 0.4, fr.L - 0.4, zl + 3.2, zt - 0.7, sd, glass="MAT_Glass",
               pitch=1.15, rows=[zl + 6.5], mull="MAT_WindowFrameGreen")
    mb = MB()
    door(mb, fr.L / 2 - 1.6, fr.L / 2 + 1.6, zl, 2.4, leaves=2)
    mb.box(0.2, fr.L - 0.2, 0, 0.6, zl + 3.35, zl + 3.65, "MAT_CastStone", "FTDLR")
    emit(f"FAC_GymEastBay_{sd}_Door", mb, fr.M, sd, collide=False)
    return 1


FACES = {}
for b in BL:
    for sd in SIDES:
        st = style_of(b, sd)
        if st == "none":
            continue
        fr = rect_frame(b, sd)
        if fr.L < 1.0:
            continue
        us, lo, hi = profile(b, fr)
        if b.name in PAV and sd in "EW":
            pv = PAV[b.name]
            vv = np.array([fr.g(u)[1] for u in us])
            m_ = vv > pv["vn"] if b.name == "M_NorthPavilion" else vv < pv["vn"]
            lo = np.where(m_, np.maximum(lo, pv["zn"]), lo)
        if not np.any(hi - lo > 1.0):
            continue
        F = face_floor(fr, us, lo)
        FACES[(b.name, sd)] = (fr, us, lo, hi, F)
        REPORT["faces"].setdefault("floor", {})[f"{b.name}:{sd}"] = F
        if st in ("court", "block", "blockeave"):
            n = do_generic(b, sd, fr, us, lo, hi, st, F)
        elif st == "gym":
            n = do_gym(b, sd, fr, us, lo, hi, F)
        elif st == "seS":
            n = do_seS(b, sd, fr, us, lo, hi, F) if sd == "S" else 0
        elif st == "loggia":
            n = do_loggia(b, sd, fr, us, lo, hi, F)
        elif st == "pavend":
            n = do_pavend(b, sd, fr, us, lo, hi, F)
        elif st == "pavside":
            n = do_pavside(b, sd, fr, us, lo, hi, F)
        elif st == "stonewin":
            n = do_stonewin(b, sd, fr, us, lo, hi, F)
        elif st in ("curtain", "panelwin"):
            n = do_curtain(b, sd, fr, us, lo, hi, F, st)
        elif st == "glassbox":
            n = do_glassbox(b, sd, fr, us, lo, hi, F)
        elif st == "louvre":
            n = do_louvre(b, sd, fr, us, lo, hi)
        elif st == "glassbay":
            n = do_glassbay(b, sd, fr, us, lo, hi, F) if sd == "E" else 0
        REPORT["windows"][f"{b.name}:{sd}"] = n


# ------------------------------------------------------------------ drums
def facet_frames(cy, r_out=None):
    cu, cv = cy.c
    r = cy.rad if r_out is None else r_out
    k = cy.seg
    pts = [(cu + r * math.cos(2 * math.pi * i / k), cv + r * math.sin(2 * math.pi * i / k)) for i in range(k)]
    out = []
    for i in range(k):
        p0, p1 = pts[i], pts[(i + 1) % k]
        mid = ((p0[0] + p1[0]) / 2 - cu, (p0[1] + p1[1]) / 2 - cv)
        out.append((i, Frame(p0, p1, key_of(mid)), math.degrees(math.atan2(mid[1], mid[0]))))
    return out


def facet_profile(cy, fr):
    us = np.array([fr.L * 0.25, fr.L * 0.5, fr.L * 0.75])
    lo = np.array([max(ground_out(fr, u), cover(*fr.g(u, 0.3), me=cy)) for u in us])
    hi = np.array([cy.top for u in us])
    return us, lo, hi


# Rotunda over Merson Courtyard (Street View Jun 2013 from the courtyard): buff drum with stone bands, small square
# windows ringing the upper drum, a full-height glazed strip on the courtyard axis over the door, a dark metal cornice.
RO = BY["M_Rotunda"]


def emit_facets(prefix, cy, builder, collide=False):
    """build per facet with builder(i, fr, mb) in the facet frame, transform to world, one object per side key."""
    acc = {k: MB(mapf=lambda x, y, z: Vector((x, y, z))) for k in "WNES"}
    for i, fr, ang in facet_frames(cy):
        tmp = MB()
        builder(i, fr, ang, tmp)
        if not tmp.f:
            continue
        a = acc[fr.key]
        for f, mi in zip(tmp.f, tmp.m):
            P = [fr.M @ tmp.v[j] for j in f]
            base = len(a.v)
            a.v += P
            a.f.append(tuple(range(base, base + len(P))))
            a.m.append(a._mi(tmp.mats[mi]))
    for k, a in acc.items():
        emit(f"{prefix}_{k}", a, Matrix.Identity(4), k if collide else "DETAIL" if prefix.endswith("Detail") else k,
             collide=collide)


def rot_builder(i, fr, ang, mb):
    us, lo, hi = facet_profile(RO, fr)
    zl = float(lo.max())
    if RO.top - zl < 0.8:
        return
    mb.box(0, fr.L, 0, 0.5, RO.top - 0.55, RO.top, "MAT_MetalPanelDark", "FTD")
    axis = abs(ang + 90) < 7
    for zb in (RO.top - 3.2, 26.9):
        if zb - 0.1 > zl and not axis:
            mb.box(0, fr.L, 0, 0.08, zb, zb + 0.28, "MAT_CastStone", "FTD")
    if axis:
        z0 = zl + 0.1
        mb.rect_w(0.05, fr.L - 0.05, z0, RO.top - 1.2, GW, 1, "MAT_Glass")
        for u in (0.05, fr.L - 0.05):
            mb.box(u - 0.06, u + 0.06, 0.0, GW + 0.08, z0, RO.top - 1.2, "MAT_WindowFrameGreen", "FLR")
        for z in np.arange(z0 + 1.5, RO.top - 1.2, 1.5):
            mb.box(0.05, fr.L - 0.05, GW, GW + 0.08, z - 0.05, z + 0.05, "MAT_WindowFrameGreen", "FTD")
        return
    if i % 2 == 0:
        za = RO.top - 4.5                               # head 30.2, under the band at 31.44
        if za > zl + 0.4:
            mb.rect_w(fr.L / 2 - 0.45, fr.L / 2 + 0.45, za, za + 1.1, GW, 1, "MAT_Glass")
            mb.box(fr.L / 2 - 0.55, fr.L / 2 + 0.55, 0, GW + 0.06, za - 0.12, za, "MAT_CastStone", "FTD")
            for u in (fr.L / 2 - 0.5, fr.L / 2 + 0.5):
                mb.box(u - 0.05, u + 0.05, 0, GW + 0.05, za, za + 1.1, "MAT_WindowFrameGreen", "FLR")
            mb.box(fr.L / 2 - 0.55, fr.L / 2 + 0.55, 0, GW + 0.05, za + 1.1, za + 1.2, "MAT_WindowFrameGreen", "FTD")
    if zl < 20:
        mb.rect_w(0.15, fr.L - 0.15, zl + 0.6, zl + 3.4, GW, 1, "MAT_Glass")
        mb.box(0.1, fr.L - 0.1, 0.0, GW + 0.07, zl + 3.35, zl + 3.45, "MAT_WindowFrameGreen", "FTD")
        mb.box(0.1, fr.L - 0.1, 0.0, GW + 0.07, zl + 0.5, zl + 0.6, "MAT_WindowFrameGreen", "FTD")


emit_facets("FAC_Rotunda", RO, rot_builder)

# Merson Courtyard portal (M_Podium_Portal, in front of the drum on the courtyard axis): tall glazed entrance strip
PO = BY["M_Podium_Portal"]
fr = rect_frame(PO, "S")
us, lo, hi = profile(PO, fr)
F = face_floor(fr, us, lo)
pm_ = MB()
door(pm_, 0.5, fr.L - 0.5, F, 2.6, leaves=2)
pm_.rect_w(0.5, fr.L - 0.5, F + 3.4, float(np.min(hi)) - 1.0, GW, 1, "MAT_Glass")
for u in np.linspace(0.5, fr.L - 0.5, 4):
    pm_.box(u - 0.05, u + 0.05, 0.0, GW + 0.07, F + 3.4, float(np.min(hi)) - 1.0, "MAT_WindowFrameGreen", "FLR")
for z in np.arange(F + 3.4, float(np.min(hi)) - 0.9, 1.6):
    pm_.box(0.5, fr.L - 0.5, GW, GW + 0.07, z - 0.05, z + 0.05, "MAT_WindowFrameGreen", "FTD")
pm_.box(0, fr.L, 0, 0.1, float(np.min(hi)) - 0.3, float(np.min(hi)) + 0.05, "MAT_CastStone", "FTDLR")
emit("FAC_Portal_S_Entrance", pm_, fr.M, "S", collide=False)
REPORT["merson_door_floor"] = F


# East rotunda (track side, Street View Jun 2013): curved green-framed glazing over a ring of concrete columns, a
# concrete floor band and a dark eave ring; the cupola carries a small conical cap.
ER = BY["M_EastRotunda"]


def erot_builder(i, fr, ang, mb):
    us, lo, hi = facet_profile(ER, fr)
    zl = float(lo.max())
    if ER.top - zl < 2.0:
        return
    zt = ER.top
    F_ = zl
    mb.rect_w(0.0, fr.L, F_ + 0.3, zt - 0.7, GW, 1, "MAT_Glass")
    mb.box(-0.03, 0.03, GW, GW + 0.08, F_ + 0.3, zt - 0.7, "MAT_WindowFrameGreen", "FLR")
    for z in (F_ + 2.6, F_ + 5.4, F_ + 7.6):
        if z < zt - 0.8:
            mb.box(0, fr.L, GW, GW + 0.08, z - 0.05, z + 0.05, "MAT_WindowFrameGreen", "FTD")
    mb.box(0, fr.L, 0, 0.3, F_ - 0.9, F_ + 0.3, "MAT_Concrete", "FT")
    mb.box(0, fr.L, 0, 0.35, F_ + 4.5, F_ + 5.0, "MAT_Concrete", "FTD")
    mb.box(0, fr.L, 0, 0.45, zt - 0.7, zt, "MAT_MetalPanelDark", "FTD")
    if i % 2 == 0:
        mb.box(-0.22, 0.22, 0.05, 0.5, F_ - 0.3, F_ + 4.5, "MAT_Concrete", "FLR")


emit_facets("FAC_EastRotunda", ER, erot_builder)
EC = BY["M_EastRotunda_Cupola"]
cm = gmb()
cu, cv = EC.c
nseg = 16
apex = (cu, cv, EC.top + 0.4)
for i in range(nseg):
    a0, a1 = 2 * math.pi * i / nseg, 2 * math.pi * (i + 1) / nseg
    p0 = (cu + (EC.rad + 0.25) * math.cos(a0), cv + (EC.rad + 0.25) * math.sin(a0), EC.top - 0.1)
    p1 = (cu + (EC.rad + 0.25) * math.cos(a1), cv + (EC.rad + 0.25) * math.sin(a1), EC.top - 0.1)
    cm.face([p0, p1, apex], (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 1), "MAT_MetalRoof")
    cm.face([(cu + EC.rad * math.cos(a0), cv + EC.rad * math.sin(a0), EC.top - 0.1),
             (cu + EC.rad * math.cos(a1), cv + EC.rad * math.sin(a1), EC.top - 0.1), p1, p0], (0, 0, -1), "MAT_MetalRoof")
emit("ROOF_EastRotunda_CupolaCap", cm, Matrix.Identity(4), "ROOFS", collide=False)


def cupola_builder(i, fr, ang, mb):
    us, lo, hi = facet_profile(EC, fr)
    zl = float(lo.max())
    if EC.top - zl < 1.0:
        return
    if i % 2 == 0:
        mb.rect_w(0.15, fr.L - 0.15, zl + 0.4, EC.top - 0.5, GW, 1, "MAT_Glass")
        mb.box(0.1, fr.L - 0.1, 0.0, GW + 0.05, zl + 0.3, zl + 0.4, "MAT_MullionDark", "FTD")


emit_facets("FAC_EastRotundaCupola", EC, cupola_builder)


# ------------------------------------------------------------------ entrance on Forbes: vestibule doors + sign
LK = BY["M_NorthTower_Link"]
fr = rect_frame(LK, "N")
us, lo, hi = profile(LK, fr)
Fz = face_floor(fr, us, lo)
dm = MB()
door(dm, 0.15, fr.L - 0.15, Fz, 2.5, leaves=2)
emit("FAC_ForbesEntrance_Doors", dm, fr.M, "N", collide=False)
sg = gmb()
_, _, lv0, lv1 = LK.r
gbox(sg, 305.6, 310.4, lv1 + 0.02, lv1 + 0.14, Fz + 3.45, Fz + 4.1, "MAT_SignPanel")
so = emit("SIGN_1", sg, Matrix.Identity(4), "N", collide=False)
so["text"] = "Jared L. Cohon University Center"
SIGNS.append(so.name)
REPORT["forbes_entrance"] = dict(floor=Fz, sign_z=(round(Fz + 3.45, 2), round(Fz + 4.1, 2)))

# ------------------------------------------------------------------ Forbes end of the 2016 addition (review fix 2)
# Wikimedia 2016 photos: at the NW Forbes corner a black-steel box with a 2 x 2 grid of large lights on its west face
# is cantilevered over a ground floor recessed ~2 m behind dark columns (M_NorthAdd_FrontBox over the recess).
FB = BY["M_NorthAdd_FrontBox"]
FT = BY["M_NorthAdd_Front"]
zbx = zbot_of("M_NorthAdd_FrontBox")
ztb = FB.h(0, 0)
fr = rect_frame(FB, "W")
L = fr.L
Fn = face_floor(fr, *profile(FB, fr)[:2])
Lv = L - (BY["M_NorthAdd"].r[3] - FB.r[2])            # visible length (frame runs north -> south)
bx = MB()
for ca in (Lv * 0.25, Lv * 0.75):
    for z0, z1 in ((zbx + 0.45, zbx + 2.55), (zbx + 2.85, zbx + 4.95)):
        a, bb = ca - 1.05, ca + 1.05
        bx.rect_w(a, bb, z0, z1, GW, 1, "MAT_GlassDark")
        for (p0, p1, q0, q1) in ((a - 0.12, a, z0 - 0.12, z1 + 0.12), (bb, bb + 0.12, z0 - 0.12, z1 + 0.12),
                                 (a, bb, z0 - 0.12, z0), (a, bb, z1, z1 + 0.12)):
            bx.box(p0, p1, 0, 0.25, q0, q1, "MAT_MullionDark", "FTDLR")
        bx.box(ca - 0.04, ca + 0.04, GW, GW + 0.06, z0, z1, "MAT_MullionDark", "FLR")
emit("FAC_NorthAdd_FrontBox_W_Lights", bx, fr.M, "W", collide=False)
fr = rect_frame(FB, "N")
glass_wall("FAC_NorthAdd_FrontBox_N_Glass", fr, 0.1, fr.L - 0.1, zbx + 0.3, ztb - 1.1, "N", glass="MAT_GlassLight",
           pitch=1.27, rows=[Fn + 7.6], fins=(fr.L - 0.2, 0.35, 0.45))
bx = MB()
bx.box(0, fr.L, 0, 0.6, ztb - 1.1, ztb, "MAT_MullionDark", "FTDLR")             # roof fascia (as the Forbes face)
bx.box(0, fr.L, 0, 0.55, zbx, zbx + 0.3, "MAT_MullionDark", "FDLR")             # box bottom edge
emit("FAC_NorthAdd_FrontBox_N_Frame", bx, fr.M, "N", collide=False)
# dark columns under the box
cl = gmb()
for v in (FB.r[2] + 0.55, FB.r[3] - 0.55):
    u = FB.r[0] + 0.45
    gbox(cl, u - 0.22, u + 0.22, v - 0.22, v + 0.22, gzu(u, v) - 0.3, zbx, "MAT_MullionDark", "NSEW")
emit("FAC_NorthAdd_FrontBox_Columns", cl, Matrix.Identity(4), "N", collide=True)
# recessed ground-floor glazing on the west face of the Forbes block under the box
fr = rect_frame(FT, "W")
us, lo, hi = profile(FT, fr)
Fr = face_floor(fr, us, lo)
gm = MB()
Lv = fr.L - (BY["M_NorthAdd"].r[3] - FT.r[2])         # visible length (v 0.9 .. 5.9)
door(gm, Lv / 2 - 1.2, Lv / 2 + 1.2, Fr, 2.5, leaves=2)
for a, bb in ((0.15, Lv / 2 - 1.45), (Lv / 2 + 1.45, Lv - 0.15)):
    gm.rect_w(a, bb, Fr + 0.1, zbx - 0.3, GW, 1, "MAT_GlassDark")
    for u in (a, bb):
        gm.box(u - 0.06, u + 0.06, 0, GW + 0.08, Fr, zbx - 0.3, "MAT_MullionDark", "FLR")
gm.box(0.1, Lv - 0.1, 0, GW + 0.08, zbx - 0.4, zbx - 0.3, "MAT_MullionDark", "FTD")
emit("FAC_NorthAdd_Front_W_Recess", gm, fr.M, "W", collide=False)
REPORT["forbes_box"] = dict(bottom=round(zbx, 2), top=round(ztb, 2), floor=Fr)

# ------------------------------------------------------------------ service canopy posts (east edge, on the court)
SC = BY["M_ServiceCanopy"]
pp = gmb()
for v in np.linspace(SC.r[2] + 0.6, SC.r[3] - 0.6, 5):
    u = SC.r[1] - 0.4
    g = gzu(u, v)
    gbox(pp, u - 0.14, u + 0.14, v - 0.14, v + 0.14, g - 0.3, 21.85, "MAT_MullionDark", "NSEW")
emit("FAC_ServiceCanopy_Posts", pp, Matrix.Identity(4), "E", collide=True)

# ================================================================== roofs
# standing-seam ribs on the pitched metal roofs (pavilion gables, gym hips, clerestory north slope); glazing bars
# on the clerestory's south (glass) slope
rib = gmb()
gbar = gmb()
RIB_P, RIB_W, RIB_H = 0.6, 0.05, 0.05
nrib = 0


def rib_seg(mb, P, p0, p1, m, wdt, ht):
    global nrib
    a, pb, pc = P
    (u0, v0), (u1, v1) = p0, p1
    L = math.hypot(u1 - u0, v1 - v0)
    if L < 0.6:
        return
    du, dv = (u1 - u0) / L, (v1 - v0) / L
    su, sv = -dv * wdt / 2, du * wdt / 2
    z0, z1 = a + pb * u0 + pc * v0, a + pb * u1 + pc * v1
    A = [(u0 - su, v0 - sv), (u1 - su, v1 - sv)]
    B_ = [(u0 + su, v0 + sv), (u1 + su, v1 + sv)]
    for (pa, pq), sg_ in ((A, -1), (B_, 1)):
        mb.face([(pa[0], pa[1], z0 - 0.01), (pq[0], pq[1], z1 - 0.01), (pq[0], pq[1], z1 + ht), (pa[0], pa[1], z0 + ht)],
                (-dv * sg_, du * sg_, 0), m)
    mb.face([(A[0][0], A[0][1], z0 + ht), (A[1][0], A[1][1], z1 + ht), (B_[1][0], B_[1][1], z1 + ht),
             (B_[0][0], B_[0][1], z0 + ht)], (0, 0, 1), m)
    nrib += 1


for b in BL:
    if not b.pitched or b.rm != "MAT_MetalRoof":
        continue
    u0, u1, v0, v1 = b.r
    for P in b.P:
        a, pb, pc = P
        g = math.hypot(pb, pc)
        if g < 0.05:
            continue
        d = (-pb / g, -pc / g)
        p = (-d[1], d[0])
        glass = b.name == "M_SouthEast_Clerestory" and d[1] < 0
        # clerestory south slope: glazing bars on the glazed strip under the ridge, standing seam below it
        passes = ([(gbar, "MAT_MullionDark", 1.5, 0.06, 0.06, lambda v_: v_ > CLER_GLASS_V + 0.05),
                   (rib, "MAT_MetalRoof", RIB_P, RIB_W, RIB_H, lambda v_: v_ < CLER_GLASS_V - 0.05)] if glass else
                  [(rib, "MAT_MetalRoof", RIB_P, RIB_W, RIB_H, lambda v_: True)])
        for mb_, m_, pitch_, w_, h_, keep_ in passes:
            cu_, cv_ = (u0 + u1) / 2, (v0 + v1) / 2
            R = math.hypot(u1 - u0, v1 - v0) / 2 + 1
            t = -R + pitch_ / 2
            while t < R:
                pts = []
                s_ = -R
                while s_ <= R:
                    uu, vv = cu_ + p[0] * t + d[0] * s_, cv_ + p[1] * t + d[1] * s_
                    ok = b.has(uu, vv, -0.08) and keep_(vv)
                    if ok:
                        zz = a + pb * uu + pc * vv
                        ok = zz <= b.h(uu, vv) + 1e-6
                        if ok:
                            for o in BL + CY:
                                if o is not b and o.name not in NOCOVER and o.has(uu, vv, 0.05) and o.h(uu, vv) > zz - 0.02:
                                    ok = False
                                    break
                    pts.append((uu, vv) if ok else None)
                    s_ += 0.25
                run = []
                for q in pts + [None]:
                    if q is not None:
                        run.append(q)
                    elif run:
                        rib_seg(mb_, P, run[0], run[-1], m_, w_, h_)
                        run = []
                t += pitch_
emit("ROOF_SeamRibs", rib, Matrix.Identity(4), "DETAIL", collide=False)
emit("ROOF_ClerestoryGlazingBars", gbar, Matrix.Identity(4), "DETAIL", collide=False)

# rotunda roof (review fix 1; lidar radial / v-binned profiles, Google top-down): a recessed well inside the parapet
# ring (massing M_Rotunda, deck 33.0) holding seven parallel sawtooth louvre strips along u at a 2.0 m pitch in v: a
# steep glazed face 33.0 -> 34.3 facing -v (south-south-west, toward the courtyard) and a metal slope 34.3 -> 33.0
# over 1.9 m in +v, clipped to the ring's inner face. Not collidable.
fm = gmb()
cu, cv = RO.c
LV_R, LV_LO, LV_HI = RO_RIN - 0.05, RO_FLOOR, 34.3


def chord(dv):
    return math.sqrt(max(LV_R * LV_R - dv * dv, 0.0))


nlv = 0
for r in (-8.0, -6.0, -4.0, -2.0, 0.0, 2.0, 4.0):
    vs = [r + 1.9 * k / 4 for k in range(5)]
    vs = [v_ for v_ in vs if abs(v_) < LV_R - 0.05]
    if len(vs) < 2 or abs(r) >= LV_R - 0.05:
        continue
    zs = [LV_HI - (LV_HI - LV_LO) * (v_ - r) / 1.9 for v_ in vs]
    c0 = chord(r)
    fm.face([(cu - c0, cv + r, LV_LO), (cu + c0, cv + r, LV_LO), (cu + c0, cv + r, LV_HI), (cu - c0, cv + r, LV_HI)],
            (0, -1, 0), "MAT_SkylightGlass")                                              # glazed steep face
    for k in range(len(vs) - 1):
        va, vb, za, zb = vs[k], vs[k + 1], zs[k], zs[k + 1]
        ca, cb = chord(va), chord(vb)
        fm.face([(cu - ca, cv + va, za), (cu + ca, cv + va, za), (cu + cb, cv + vb, zb), (cu - cb, cv + vb, zb)],
                (0, 1.9, LV_HI - LV_LO), "MAT_MetalRoof")                                 # metal back slope
        for sg in (-1, 1):                                                                # strip ends at the chord
            fm.face([(cu + sg * ca, cv + va, LV_LO), (cu + sg * cb, cv + vb, LV_LO), (cu + sg * cb, cv + vb, zb),
                     (cu + sg * ca, cv + va, za)], (sg, 0, 0), "MAT_MetalRoof")
    nlv += 1
emit("ROOF_Rotunda_Louvres", fm, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["rotunda_louvres"] = nlv

# north addition: row of seven square skylights (DSM clusters 0.8 m above the roof at u 332.4 ... 359.8, v -9.4..-5.2)
sk = gmb()
NA = BY["M_NorthAdd"]
zr = NA.h(0, 0)
for uc in np.linspace(332.4, 359.2, 7):
    vc, hs = -7.3, 1.1
    gbox(sk, uc - hs, uc + hs, vc - hs, vc + hs, zr - 0.05, zr + 0.35, "MAT_MullionDark", "NSEW")
    for (a, b), n in ((((-1, -1), (1, -1)), (0, -1, 1)), (((1, -1), (1, 1)), (1, 0, 1)), (((1, 1), (-1, 1)), (0, 1, 1)),
                      (((-1, 1), (-1, -1)), (-1, 0, 1))):
        sk.face([(uc + a[0] * hs, vc + a[1] * hs, zr + 0.35), (uc + b[0] * hs, vc + b[1] * hs, zr + 0.35), (uc, vc, zr + 0.8)],
                n, "MAT_SkylightGlass")
emit("ROOF_NorthAdd_Skylights", sk, Matrix.Identity(4), "ROOFS", collide=False)

# west-bar roof: three hipped glass skylights (Google top-down; the DSM clusters were taken for plant before)
SKY_WB = [(300.0, -91.0), (299.5, -111.0), (300.0, -116.0)]
sw = gmb()
zr = WB.h(0, 0)
for uc, vc in SKY_WB:
    hs = 1.75
    gbox(sw, uc - hs, uc + hs, vc - hs, vc + hs, zr - 0.05, zr + 0.35, "MAT_MullionDark", "NSEW")
    for (a, b), n in ((((-1, -1), (1, -1)), (0, -1, 1)), (((1, -1), (1, 1)), (1, 0, 1)), (((1, 1), (-1, 1)), (0, 1, 1)),
                      (((-1, 1), (-1, -1)), (-1, 0, 1))):
        sw.face([(uc + a[0] * hs, vc + a[1] * hs, zr + 0.35), (uc + b[0] * hs, vc + b[1] * hs, zr + 0.35),
                 (uc, vc, 32.8)], n, "MAT_SkylightGlass")
emit("ROOF_WestBar_Skylights", sw, Matrix.Identity(4), "ROOFS", collide=False)

# rooftop mechanical (review fix 4): the lidar DSM sampled on the building grid G at 1 m, flat roofs only, 0.6-4.5 m
# above the roof, 1.5 m clear of the roof edges, and never within 1.5 m of a taller block or drum (those cells are DSM
# mixed pixels along the taller wall, not plant). A 4-neighbour is required (isolated tree cells drop out); boxes are
# runs along u in grid G.
FLAT = [b for b in BL if not b.pitched and b.rm == "MAT_RoofMembrane" and (b.r[1] - b.r[0]) > 3 and (b.r[3] - b.r[2]) > 3]
nx, ny, cs_ = _dsm["nx"], _dsm["ny"], _dsm["cell"]


def dsm_at(u, v):
    x, y = W(u, v)
    i, j = int(round((x - _dsm["x0"]) / cs_)), int(round((y - _dsm["y0"]) / cs_))
    if 0 <= i < nx and 0 <= j < ny:
        return _dsm["z"][j * nx + i]
    return None


def h_near(t, u, v):
    if isinstance(t, Cyl):
        return t.top
    u0, u1, v0, v1 = t.r
    return t.h(min(max(u, u0), u1), min(max(v, v0), v1))


ALL = [o for o in BL + CY if o.name not in NOCOVER]
cells = {}
dropped_wall = 0
for iu in range(int(min(b.r[0] for b in FLAT)), int(max(b.r[1] for b in FLAT)) + 1):
    for iv in range(int(min(b.r[2] for b in FLAT)) - 1, int(max(b.r[3] for b in FLAT)) + 1):
        u, v = iu + 0.5, iv + 0.5
        tops = [o for o in ALL if o.has(u, v)]
        if not tops:
            continue
        o = max(tops, key=lambda q: q.h(u, v))
        if o not in FLAT or not o.has(u, v, -1.5) or o.name == "M_NorthAdd":            # skylights there, not plant
            continue
        if o.name == "M_WestBar" and any(abs(u - a) < 2.6 and abs(v - b) < 2.6 for a, b in SKY_WB):
            continue
        z = dsm_at(u, v)
        if z is None:
            continue
        zr_ = o.h(u, v)
        dz = z - zr_
        if not 0.6 <= dz <= 4.5:
            continue
        if any(t is not o and t.has(u, v, 1.5) and h_near(t, u, v) > zr_ + 0.5 for t in ALL):
            dropped_wall += 1
            continue
        cells[(iu, iv)] = (z, zr_)
cells = {k: v for k, v in cells.items()
         if any((k[0] + di, k[1] + dj) in cells for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
mech = gmb()
used = set()
nbox = 0
for (iu, iv) in sorted(cells, key=lambda k: (k[1], k[0])):
    if (iu, iv) in used:
        continue
    zt, zb = cells[(iu, iv)]
    k = iu
    while (k + 1, iv) in cells and (k + 1, iv) not in used and abs(cells[(k + 1, iv)][0] - zt) < 0.5 \
            and abs(cells[(k + 1, iv)][1] - zb) < 0.05:
        k += 1
    for q in range(iu, k + 1):
        used.add((q, iv))
    ztop = max(cells[(q, iv)][0] for q in range(iu, k + 1)) - 0.05
    gbox(mech, iu + 0.05, k + 0.95, iv + 0.05, iv + 0.95, zb - 0.05, ztop, "MAT_MetalPanel", "TNSEW")
    nbox += 1
emit("ROOF_MechUnits", mech, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["mech_cells"] = len(cells)
REPORT["mech_boxes"] = nbox
REPORT["mech_dropped_by_taller_wall"] = dropped_wall
REPORT["ribs"] = nrib

coll("DETAIL")["cm_collide"] = 0

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in [PARENT + "_MASSING"] + list(KEYS.values()):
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
print("REPORT", json.dumps(REPORT, default=str))
bpy.ops.wm.save_mainfile()
