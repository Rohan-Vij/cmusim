# Ruskin Hall (University of Pittsburgh, OSM way/154400675): facades and roofs (PASS 2). Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/ruskin_hall.blend \
#       --python blender/reference/ruskin_hall/src/facades.py
# 1. re-execs massing.py in-process (rebuilds RUSKIN_HALL_MASSING, no save), 2. rebuilds every other child collection
# of RUSKIN_HALL, 3. box UVs, 4. lidar check, save.
#
# Method (as fairfax_apartments): every vertical face of every massing volume is clipped against the others; each
# exposed band gets a skin OFF proud of the massing with recessed openings, so the massing stays the shadow / collider
# source and the roof fit is unchanged. Walls may be skewed (the 1925 annex is on its own grid), so the wall frame is
# general: s along a->b, w outward (right of a->b in a CCW ring), z = world Z.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, N Bellefield Ave, pano VZWhgMY2nfPkEAVdOQpJJg (40.4471363, -79.9521848) headings 228-290:
#     annex front (2-storey limestone base, iron balconettes on the 1st floor, recessed single door right of centre,
#     balustrade panels on the base cornice), annex S return, S wing face along the drive (paired + single sashes,
#     a two-bay dark service opening near the east end).
#   Street View Nov 2024, N Bellefield Ave, pano iw_ZHlLgoLUOLc_lpz7IWQ heading 305: annex S face over the lot trailer.
#   Street View Aug 2021, Ruskin Ave, pano FgaDyBo2faD5Af8y8DxtMg (40.4467943, -79.9532471) headings 46 / 62: the W
#     court, main entrance in the spine (stone porch with a balustraded balcony, steps), round-arched ground-floor
#     windows in the limestone base, base cornice with balustrade panels, 7 brick floors, main cornice, attic storey
#     with balustrade panels; 9 window rows (ground + 7 + attic) on the N wing W end.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "ruskin_hall", "RUSKIN_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__ruskin_facades__"}
exec(open(SRC + "massing.py").read().replace("bpy.ops.wm.save_mainfile()", "pass"), MS)   # fresh massing, no save
Wf, ST = MS["W"], MS["ST"]
LIFT = MS["LIFT"]
PAR_TOP = MS["PARAPET"] + LIFT                      # 41.97 parapet coping (massing ring top)
PAR_W = MS["PAR_W"]
ccw = MS["ccw"]

OFF, G_W = 0.10, 0.02                               # skin plane / glass plane, w outward of the massing wall
BRICK, STONE, MEMB = "MAT_BrickBuff", "MAT_Limestone", "MAT_RoofMembraneDark"
GLASS, BRONZE, WHITE, METAL = "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel"

# ---- storeys (Street View: ground storey in the limestone base, base cornice at the 2nd floor, 2nd-8th floors in brick,
# main cornice, attic storey; light-well roof 18.0 = one storey up confirms the 2nd floor level).
F1 = 14.30                                          # main floor (court landing; ~0.65 m above the court walk)
BC = (18.00, 18.40)                                 # base cornice (stone, projects 0.22)
FLOORS = [18.00 + 2.95 * k for k in range(7)]       # floors 2..8
MC = (38.30, 38.72)                                 # main cornice under the attic storey (projects 0.35)
R_BASE = (12.35, 13.75)                             # raised-basement row (only where the grade falls away: S, E, annex)
R_F1 = (14.95, 17.45)                               # ground floor (round-arched in the W court; flat-headed elsewhere)
R_F1F = (14.95, 16.95)
R_UP = [(f + 0.85, f + 2.55) for f in FLOORS]
R_AT = (39.20, 40.75)                               # attic storey (balustrade panels on the cornice under each window)
ROWS_UPPER = R_UP + [R_AT]

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*Wf(u, v))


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
MCOLL = bpy.data.collections[TOP + "_MASSING"]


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                 # doors, balconettes, grilles, lanterns (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                       # white painted sashes (shared)
mat(METAL, (0.70, 0.71, 0.71), 0.5, 0.3)                  # rooftop units, roof doors (shared)
mat(STONE, (0.78, 0.74, 0.66), 0.8)                       # limestone base, cornices, coping (shared value)
assert all(n in bpy.data.materials for n in (BRICK, MEMB))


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
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def quad_w(s, a, b, za0, zb0, za1, zb1, w, m):
        if b - a > 1e-4 and (za1 - za0 > 1e-4 or zb1 - zb0 > 1e-4):
            s.face([(a, w, za0), (b, w, zb0), (b, w, zb1), (a, w, za1)], (0, 1, 0), m)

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
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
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
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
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


def put(mb, name, cname, M=None, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ================================================================== volumes, in plan (u, v)
def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


ROOF_W, ROOF_E = MS["ROOF_W"] + LIFT, MS["ROOF_E"] + LIFT
VOLS = [dict(name="BodyW", ring=ccw(MS["BODY_W"]), z=ROOF_W, kind="body"),
        dict(name="BodyE", ring=ccw(MS["BODY_E"]), z=ROOF_E, kind="body"),
        dict(name="Lightwell", ring=ccw(rect(MS["SPINE_E"], MS["NOTCH_E"], MS["NOTCH_S"], MS["SE_N"])),
             z=MS["LIGHTWELL"] + LIFT, kind="low")]
UNITS = {"M_PH_SpineUnit", "M_PH_NorthUnit", "M_PH_NorthUnit2", "M_PH_SouthVent", "M_PH_SouthVent2"}   # light units
# review: the 3D obliques show these as light-grey metal (SouthMid a long louvred unit, SouthW a white box, the North and
# Annex overruns grey units on brick machine rooms); NorthBase / AnnexBase stay brick
GREY_TOP = {"M_PH_SouthMid", "M_PH_SouthW", "M_PH_North", "M_PH_Annex"}
UNITS |= GREY_TOP
for nm, u0, u1, v0, v1, tp in MS["PH_BOXES"]:
    VOLS.append(dict(name=nm[2:], ring=ccw(rect(u0, u1, v0, v1)), z=tp + LIFT,
                     kind="unit" if nm in UNITS else "ph"))
for nm, s0, s1, t0, t1, tp in MS["PH_ANNEX"]:
    VOLS.append(dict(name=nm[2:], ring=ccw([ST(s0, t0), ST(s1, t0), ST(s1, t1), ST(s0, t1)]), z=tp + LIFT,
                     kind="unit" if nm in UNITS else "ph"))
# metal tops on the grey units (massing objects were just rebuilt by massing.py)
for nm in GREY_TOP:
    me = bpy.data.objects[nm].data
    if METAL not in me.materials:
        me.materials.append(bpy.data.materials[METAL])
    mi = list(me.materials).index(bpy.data.materials[METAL])
    for p in me.polygons:
        if p.normal.z > 0.98:
            p.material_index = mi


def in_ring(u, v, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > v) != (y2 > v) and u < (x2 - x1) * (v - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def cover_at(u, v, me):
    best = None
    for vol in VOLS:
        if vol is me or not in_ring(u, v, vol["ring"]):
            continue
        if best is None or vol["z"] > best["z"]:
            best = vol
    return best


class Wall:
    """One vertical face of a massing volume, a -> b in plan (u, v); outward = right of a->b (CCW ring)."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        s.a, s.b = ring[k], ring[(k + 1) % len(ring)]
        (ua, va), (ub, vb) = s.a, s.b
        du, dv = ub - ua, vb - va
        L = math.hypot(du, dv)
        s.du, s.dv = du / L, dv / L
        s.nu, s.nv = s.dv, -s.du
        s.skew = min(abs(s.du), abs(s.dv)) > 0.05             # annex walls (second grid) and the joins
        s.side = "E" if s.nu > 0.6 else "W" if s.nu < -0.6 else "N" if s.nv > 0.6 else "S"
        s.name = f"{vol['name']}_{s.side}{k}"
        s.p0 = Vector((*Wf(*s.a), 0.0))
        s.p1 = Vector((*Wf(*s.b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.scuts = set()
        s.zg = min(gz_uv(*s.uv(s.L * f, 1.0)) for f in (0, 0.25, 0.5, 0.75, 1.0)) - 0.30
        s.segs = s._segments()

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_of(s, u, v):
        return (u - s.a[0]) * s.du + (v - s.a[1]) * s.dv

    def xy(s, sv, w=0.0):
        return Wf(*s.uv(sv, w))

    def ground(s, s0=0.0, s1=None, w=1.0, fn=min):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 1.0) + 1)
        return fn(gz(*s.xy(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))

    def _segments(s):
        cuts = {0.0, s.L}
        for vol in VOLS:
            if vol is s.vol:
                continue
            for (u, v) in vol["ring"]:
                if abs((u - s.a[0]) * s.nu + (v - s.a[1]) * s.nv) < 0.05:
                    sq = s.s_of(u, v)
                    if 0 < sq < s.L:
                        cuts.add(sq)
        cuts = sorted(cuts)
        out = []
        own = s.vol["z"]
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-4:
                continue
            cv = cover_at(*s.uv((a + b) / 2, 0.05), s.vol)
            bot = max(s.zg, cv["z"]) if cv is not None else s.zg
            if s.vol["kind"] in ("ph", "unit"):
                bot = max(bot, ROOF_E)                       # penthouses stand on the roof (never skin the light well)
            tp = own
            if s.vol["kind"] == "body" and (cv is None or cv["z"] < own - 1.0):
                tp = PAR_TOP                                     # outline wall: the skin covers the parapet
            if tp - bot < 0.02:
                continue
            if out and abs(out[-1][1] - a) < 1e-6 and abs(out[-1][2] - bot) < 1e-4 and abs(out[-1][3] - tp) < 1e-4:
                out[-1][1] = b
                continue
            out.append([a, b, bot, tp])
        return out

    def band(s, sv):
        for a, b, bo, tp in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                return bo, tp
        return None

    def fits(s, a, b, z0, z1, below=0.25, above=0.30):
        n = max(2, int((b - a) / 0.3) + 1)
        for k in range(n):
            bd = s.band(a + (b - a) * k / (n - 1))
            if bd is None or bd[0] > z0 - below or bd[1] < z1 + above:
                return False
        return True


# ------------------------------------------------------------------ skin with holes, material per (s, z) cell
def build_skin(W, m_of, zcuts=()):
    segs = [list(sg) for sg in W.segs]
    if not segs:
        return
    if abs(segs[0][0]) < 1e-6:
        segs[0][0] = -ext_a(W, OFF)
    if abs(segs[-1][1] - W.L) < 1e-6:
        segs[-1][1] = W.L + ext_b(W, OFF)
    H = W.holes
    sc_cuts = set()
    for (a, b, za, zb) in H:
        sc_cuts |= {a, b}
    for a0, b0, bo, tp in segs:
        cuts = sorted({a0, b0} | {c for c in sc_cuts if a0 < c < b0} | {c for c in W.scuts if a0 < c < b0})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-5:
                continue
            mid = (a + b) / 2
            hs = sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2])
            solids, z = [], bo
            for h in hs:
                if h[2] > z:
                    solids.append((z, h[2]))
                z = max(z, h[3])
            if tp > z:
                solids.append((z, tp))
            for z0, z1 in solids:
                zs = [z0] + sorted(c for c in zcuts if z0 < c < z1) + [z1]
                for za, zb in zip(zs, zs[1:]):
                    W.mb.quad_w(a, b, za, za, zb, zb, OFF, m_of(W, mid, (za + zb) / 2))
    for (a, b, za, zb) in H:
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ windows
KIND = {"single": (0.95, 1, 0.0), "pair": (1.95, 2, 0.15), "narrow": (0.70, 1, 0.0), "arch": (1.50, 1, 0.0)}


def sash(W, a, b, za, zh):
    """white painted double-hung sash: head and sill rails and the meeting rail (the reveal shows the stiles)"""
    w1 = G_W + 0.035
    zm = za + (zh - za) * 0.55
    W.db.rect_w(a, b, za, za + 0.07, w1, 1, WHITE)
    W.db.rect_w(a, b, zh - 0.07, zh, w1, 1, WHITE)
    W.db.rect_w(a, b, zm - 0.04, zm + 0.04, w1 + 0.01, 1, WHITE)


def window(W, sc, kind, row, mull_m=BRICK, sill=True):
    width, n, mw = KIND[kind]
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    sw = (width - (n - 1) * mw) / n
    for i in range(n):
        x0 = a + i * (sw + mw)
        sash(W, x0, x0 + sw, za, zh)
        if i < n - 1:
            W.mb.box(x0 + sw, x0 + sw + mw, G_W, OFF, za, zh, mull_m, "FLR")
    if sill:
        W.mb.box(a - 0.06, b + 0.06, 0.0, OFF + 0.05, za - 0.09, za + 0.01, STONE, "FT")


def arch_window(W, sc, row, grille=True):
    """round-arched ground-floor window of the court base: rectangular hole, stone spandrels fill the arch corners"""
    width = KIND["arch"][0]
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    r = width / 2
    zs = zh - r
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    sash(W, a + 0.05, b - 0.05, za, zs)
    for sg in (-1, 1):
        pts = [(sc + sg * r, G_W + 0.01, zs), (sc + sg * r, G_W + 0.01, zh), (sc, G_W + 0.01, zh)]
        for k in range(1, 4):
            ang = math.pi / 2 * k / 4
            pts.append((sc + sg * r * math.sin(ang), G_W + 0.01, zs + r * math.cos(ang)))
        W.mb.face(pts, (0, 1, 0), STONE)
    # keystone and sill
    W.mb.box(sc - 0.16, sc + 0.16, OFF, OFF + 0.06, zh - 0.30, zh + 0.12, STONE, "FTLR")
    W.mb.box(a - 0.08, b + 0.08, 0.0, OFF + 0.06, za - 0.10, za + 0.01, STONE, "FT")
    if grille:                                       # basement window behind a black iron railing (Street View)
        g = W.ground(sc - 0.8, sc + 0.8, w=1.0, fn=max)
        bz0, bz1 = za - 0.95, za - 0.35
        clash = any(h[0] < b and h[1] > a and h[2] < za - 0.2 for h in W.holes[:-1])
        if g + 0.15 < bz0 < g + 1.2 and not clash:
            W.holes.append((a + 0.1, b - 0.1, bz0, bz1))
            W.mb.rect_w(a + 0.1, b - 0.1, bz0, bz1, G_W, 1, GLASS)
            W.db.rect_w(a + 0.1, b - 0.1, bz0 + 0.27, bz0 + 0.33, G_W + 0.03, 1, BRONZE)    # bar across the pane
            gl = W.ground(sc - 0.8, sc + 0.8, w=0.6, fn=min)
            rw, r0, r1 = OFF + 0.45, a - 0.05, b + 0.05
            zt = g + 0.80
            d = W.db
            for z0r, z1r in ((gl + 0.08, gl + 0.12), (zt - 0.42, zt - 0.38), (zt - 0.04, zt)):   # 3 rails
                d.box(r0, r1, rw - 0.02, rw + 0.02, z0r, z1r, BRONZE, "FTDB")
                for x in (r0, r1 - 0.03):                                       # side returns to the wall
                    d.box(x, x + 0.03, OFF, rw - 0.02, z0r, z1r, BRONZE, "TDLR")
            n = max(2, int((r1 - r0) / 0.15))
            for k in range(n + 1):                                              # posts every ~0.15 m
                x = r0 + 0.015 + (r1 - r0 - 0.03) * k / n
                d.box(x - 0.012, x + 0.012, rw - 0.012, rw + 0.012, gl - 0.05, zt, BRONZE,
                      "FBLR" if k in (0, n) else "FB")


def balustrade(W, a, b, z0, z1, d=0.10):
    """balustrade panel (stone rails, balusters over a shaded backing) on a cornice, under a window"""
    W.db.rect_w(a, b, z0, z1, OFF + 0.02, 1, STONE)                    # backing
    W.db.box(a - 0.04, b + 0.04, OFF, OFF + d, z1 - 0.09, z1, STONE, "FTLR")   # hand rail
    n = max(3, int((b - a) / 0.22))
    for k in range(n):
        x = a + (b - a) * (k + 0.5) / n
        W.db.box(x - 0.045, x + 0.045, OFF + 0.02, OFF + d - 0.02, z0, z1 - 0.09, STONE, "FLR")


def balconette(W, a, b, z0):
    """black iron balconette at a sill (annex front 1st floor)"""
    d = W.db
    d.box(a, b, OFF, OFF + 0.30, z0 - 0.06, z0, BRONZE, "FTD")
    d.box(a, b, OFF + 0.27, OFF + 0.30, z0 + 0.82, z0 + 0.88, BRONZE, "FTD")
    n = int((b - a) / 0.13)
    for k in range(n + 1):                                             # open iron bars
        x = a + 0.03 + (b - a - 0.06) * k / n
        d.box(x - 0.012, x + 0.012, OFF + 0.27, OFF + 0.29, z0, z0 + 0.82, BRONZE, "FLR")
    for x in (a, b - 0.03):                                            # returns to the wall
        d.box(x, x + 0.03, OFF, OFF + 0.30, z0 + 0.82, z0 + 0.88, BRONZE, "TLR")


def lantern(W, sc, z):
    d = W.db
    d.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.30, z + 0.55, z + 0.60, BRONZE, "FTDLR")
    d.box(sc - 0.13, sc + 0.13, OFF + 0.17, OFF + 0.43, z, z + 0.42, BRONZE, "FTDLR")
    d.box(sc - 0.10, sc + 0.10, OFF + 0.44, OFF + 0.445, z + 0.06, z + 0.36, WHITE, "F")


def door(W, sc, width, zs, height, transom=0.50, recess=0.0):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    wg = G_W - recess
    W.mb.rect_w(a, b, zs, zt, wg, 1, GLASS)
    if recess > 0:                                  # deeper reveal: jambs and soffit back to the door plane
        W.mb.rect_s(a, wg, G_W, zs, zt, 1, STONE)
        W.mb.rect_s(b, wg, G_W, zs, zt, -1, STONE)
        W.mb.rect_z(a, b, wg, G_W, zt, -1, STONE)
        W.mb.rect_z(a, b, wg, G_W + 0.001, zs, 1, STONE)
    fw = 0.08
    for x0, x1 in ((a, a + fw), (b - fw, b)) + (((sc - 0.04, sc + 0.04),) if width > 1.3 else ()):
        W.db.rect_w(x0, x1, zs, zt - transom, wg + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zt - transom - 0.07, zt - transom, wg + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zt - fw, zt, wg + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zs, zs + 0.20, wg + 0.04, 1, BRONZE)
    return zs, zt


# ------------------------------------------------------------------ classify the walls
def is_court_w(W):
    """the W (Ruskin Ave) side: both wing W end faces, the W court faces and the spine W face: limestone base"""
    um = (W.a[0] + W.b[0]) / 2
    return W.vol["kind"] == "body" and not W.skew and um < MS["SPINE_W"] + 0.1


def is_annex(W):
    return W.vol["kind"] == "body" and W.skew


WALLS = []
for vol in VOLS:
    for k in range(len(vol["ring"])):
        Wl = Wall(vol, k)
        if Wl.segs:
            Wl.stone_base = is_court_w(Wl) or is_annex(Wl)
            Wl.plinth = min(Wl.zg + 0.30 + 0.70, F1) if vol["kind"] == "body" else min(Wl.zg + 0.6, vol["z"])
            WALLS.append(Wl)


# collinear joints (review defect 6): where another exposed wall continues this one on the same line, the skin, cornice
# and coping must stop at the shared vertex (no overlap on one plane) and both walls take the lower plinth
def _continues(W, W2, P):
    if W2 is W or abs(W.du * W2.du + W.dv * W2.dv) < 0.99:
        return False
    if abs((W2.a[0] - W.a[0]) * W.nu + (W2.a[1] - W.a[1]) * W.nv) > 0.05:
        return False
    if W.nu * W2.nu + W.nv * W2.nv < 0:
        return False                                # back to back, not a continuation
    for Q, sq in ((W2.a, 0.01), (W2.b, W2.L - 0.01)):
        if math.hypot(Q[0] - P[0], Q[1] - P[1]) < 0.05 and W2.band(sq) is not None:
            return True
    return False


for Wl in WALLS:
    Wl.straight_a = [W2 for W2 in WALLS if _continues(Wl, W2, Wl.a)]
    Wl.straight_b = [W2 for W2 in WALLS if _continues(Wl, W2, Wl.b)]
for Wl in WALLS:
    for W2 in Wl.straight_a + Wl.straight_b:
        p = min(Wl.plinth, W2.plinth)
        Wl.plinth = W2.plinth = p


def ext_a(W, d):
    return 0.0 if W.straight_a else d


def ext_b(W, d):
    return 0.0 if W.straight_b else d


def m_body(W, sv, z):
    if W.stone_base and z < BC[0] + 1e-6:
        return STONE
    if z < W.plinth:
        return STONE
    return BRICK


def m_ph(W, sv, z):
    return METAL if W.vol["kind"] == "unit" else BRICK


def find(vname, pred):
    out = [W for W in WALLS if W.vol["name"] == vname and pred(W)]
    assert len(out) == 1, (vname, [W.name for W in out])
    return out[0]


DONE = set()
SP_W = MS["SPINE_W"]
V_ENT = (MS["SW_N"] + MS["NW_S"]) / 2               # 596.375: spine W face centre, main entrance axis

# ================================================================== main entrance (W court, spine W face)
# Street View (Ruskin Ave, pano FgaDyBo2 heading 46): a limestone porch bay in the spine's base with a balustraded
# balcony on top at the 2nd floor; glazed double doors with a transom; steps up from the court walk to the landing;
# the 2nd-floor windows over it carry pedimented stone hoods.
W = find("BodyW", lambda W: not W.skew and abs(W.a[0] - SP_W) < 0.01 and abs(W.b[0] - SP_W) < 0.01)
SPW = W
sv_e = W.s_of(SP_W, V_ENT)
ZL = F1                                             # door sill / landing 14.30
zg_e = W.ground(sv_e - 2.0, sv_e + 2.0, w=3.5, fn=min)
PB_HW, PB_D = 2.55, 0.45                            # porch bay half width (~5.1 m wide, review), projection
door(W, sv_e, 2.00, ZL, 3.05, transom=0.70)
for x in (sv_e - 1.75, sv_e + 1.75):                # narrow side lights
    window(W, x, "narrow", (ZL + 0.55, 17.10), sill=False)
W.scuts |= {sv_e - PB_HW, sv_e + PB_HW}
# porch bay: front face with the door / side-light holes, returns, balcony slab and balustrade
pa, pb = sv_e - PB_HW, sv_e + PB_HW
wf = OFF + PB_D
holes = [(sv_e - 1.00, sv_e + 1.00, ZL, ZL + 3.05), (sv_e - 2.10, sv_e - 1.40, ZL + 0.55, 17.10),
         (sv_e + 1.40, sv_e + 2.10, ZL + 0.55, 17.10)]
xs = sorted({pa, pb} | {h[0] for h in holes} | {h[1] for h in holes})
for x0, x1 in zip(xs, xs[1:]):
    mid = (x0 + x1) / 2
    hz = [h for h in holes if h[0] <= mid <= h[1]]
    z = zg_e - 0.3
    for h in sorted(hz, key=lambda h: h[2]):
        W.mb.rect_w(x0, x1, z, h[2], wf, 1, STONE)
        z = h[3]
    W.mb.rect_w(x0, x1, z, BC[0], wf, 1, STONE)
for h in holes:                                     # porch reveals (between the porch face and the wall skin)
    W.mb.rect_s(h[0], OFF, wf, h[2], h[3], 1, STONE)
    W.mb.rect_s(h[1], OFF, wf, h[2], h[3], -1, STONE)
    W.mb.rect_z(h[0], h[1], OFF, wf, h[3], -1, STONE)
W.mb.rect_s(pa, OFF, wf, zg_e - 0.3, BC[0], -1, STONE)
W.mb.rect_s(pb, OFF, wf, zg_e - 0.3, BC[0], 1, STONE)
# door surround: pilasters and entablature on the porch face
for x in (sv_e - 1.22, sv_e + 1.22):
    W.mb.box(x - 0.16, x + 0.16, wf, wf + 0.10, ZL, ZL + 3.30, STONE, "FLR")
W.mb.box(sv_e - 1.50, sv_e + 1.50, wf, wf + 0.16, ZL + 3.30, ZL + 3.60, STONE, "FTDLR")
# balcony slab + balustrade
BAL_D = 0.95
W.mb.box(pa - 0.10, pb + 0.10, OFF, OFF + BAL_D, BC[0], BC[1], STONE, "FTDLR")
bz0, bz1 = BC[1], BC[1] + 0.90
x0, x1, w0 = pa - 0.05, pb + 0.05, OFF + BAL_D - 0.12
W.db.box(x0, x1, w0, OFF + BAL_D - 0.02, bz1 - 0.10, bz1, STONE, "FTDLR")
n = int((x1 - x0) / 0.24)
for k in range(n):
    x = x0 + (x1 - x0) * (k + 0.5) / n
    W.db.box(x - 0.05, x + 0.05, w0 + 0.02, OFF + BAL_D - 0.04, bz0, bz1 - 0.10, STONE, "FLR")
for x in (pa - 0.05, pb - 0.13):                    # end posts
    W.mb.box(x, x + 0.18, OFF + BAL_D - 0.18, OFF + BAL_D, bz0, bz1 + 0.05, STONE, "FTLR")
for x in (pa - 0.05, pb - 0.13):                    # side rails back to the wall
    W.db.box(x, x + 0.18, OFF, OFF + BAL_D - 0.18, bz1 - 0.10, bz1, STONE, "TLR")
# landing (14.30) and steps down to the court walk, all collide
LAND_D = 2.10
W.mb.box(sv_e - 2.2, sv_e + 2.2, OFF, wf + LAND_D, zg_e - 0.4, ZL, STONE, "FTLR")
nst = max(1, math.ceil((ZL - zg_e) / 0.17))
rise = (ZL - zg_e) / nst
for k in range(1, nst + 1):
    zt = ZL - rise * k
    if zt <= zg_e + 0.02:
        break
    w0 = wf + LAND_D + 0.32 * (k - 1)
    W.mb.box(sv_e - 2.0, sv_e + 2.0, w0, w0 + 0.32, zg_e - 0.4, zt, STONE, "FTLR")
for x in (sv_e - (PB_HW + 0.35), sv_e + (PB_HW + 0.35)):   # on the wall just outside the porch returns
    lantern(W, x, 16.40)
ENTRANCES = [("Main entrance, glazed double doors with transom", "W court walk from Ruskin Ave",
              W.uv(sv_e, wf), ZL, zg_e)]

# windows of the spine W face (review, SV Aug 2021): two singles at +-1.1 over the porch (curved carved hoods on the
# 2nd floor), 3-light windows at +-4.0, singles at +-6.8 and +-8.6; ground floor: round-arched windows at +-4.0 / +-7.8
# with a bronze louvre between them at +-5.7; balustrade panels on the cornices under each column
KIND["triple"] = (2.50, 3, 0.12)
SPINE_COLS = [(sg * d, kd) for d, kd in ((1.1, "single"), (4.0, "triple"), (6.8, "single"), (8.6, "single"))
              for sg in (-1, 1)]
for d in (-7.8, -4.0, 4.0, 7.8):
    arch_window(W, sv_e + d, R_F1)
for d in (-5.7, 5.7):                               # bronze louvre in the base
    x = sv_e + d
    W.holes.append((x - 0.35, x + 0.35, 16.30, 16.90))
    W.mb.rect_w(x - 0.35, x + 0.35, 16.30, 16.90, G_W, 1, BRONZE)
    for k in range(5):
        zl = 16.36 + 0.11 * k
        W.db.box(x - 0.33, x + 0.33, G_W, G_W + 0.05, zl, zl + 0.03, BRONZE, "FT")
for d, kd in SPINE_COLS:
    x = sv_e + d
    for row in ROWS_UPPER:
        window(W, x, kd, row)
    wd = KIND[kd][0]
    for row, cz in ((R_UP[0], BC[1]), (R_AT, MC[1])):
        if not (abs(d) < PB_HW + 0.5 and row is R_UP[0]):       # the porch balcony is under the centre pair
            balustrade(W, x - wd / 2, x + wd / 2, cz, row[0] - 0.08)
for d in (-1.1, 1.1):                               # segmental stone hoods (1.3 m wide, rise ~0.35)
    x = sv_e + d
    zh = R_UP[0][1]
    hw, z0, z1, rise, dp = 0.65, zh + 0.05, zh + 0.20, 0.35, OFF + 0.14
    arc = [(x - hw + 2 * hw * k / 8, z1 + rise * (1 - ((k - 4) / 4) ** 2)) for k in range(9)]
    W.mb.face([(x - hw, dp, z0), (x + hw, dp, z0)] + [(px, dp, pz) for px, pz in reversed(arc)], (0, 1, 0), STONE)
    W.mb.face([(x - hw, OFF, z0), (x + hw, OFF, z0), (x + hw, dp, z0), (x - hw, dp, z0)], (0, 0, -1), STONE)
    W.mb.face([(x - hw, OFF, z0), (x - hw, dp, z0), (x - hw, dp, z1), (x - hw, OFF, z1)], (-1, 0, 0), STONE)
    W.mb.face([(x + hw, OFF, z0), (x + hw, dp, z0), (x + hw, dp, z1), (x + hw, OFF, z1)], (1, 0, 0), STONE)
    for (pa_, za_), (pb_, zb_) in zip(arc, arc[1:]):
        W.mb.face([(pa_, OFF, za_), (pb_, OFF, zb_), (pb_, dp, zb_), (pa_, dp, za_)], (0, 0, 1), STONE)
build_skin(W, m_body, zcuts=(BC[0],))
DONE.add(W.name)

# ================================================================== annex front (N Bellefield Ave)
# Street View (pano VZWhgMY2): 2-storey limestone base: a raised-basement row at sidewalk level, the 1st floor with
# black iron balconettes, base cornice with balustrade panels under the 2nd-floor windows; 6 windows a row; a recessed
# single glazed door (t ~421) with a stone surround and a small plaque.
A_S0, A_S1, A_T0, A_T1 = MS["A_S0"], MS["A_S1"], MS["A_T0"], MS["A_T1"]
_pf = ST(A_S1, 420.0)                               # a point on the front


def _on_front(W):
    return W.skew and abs((_pf[0] - W.a[0]) * W.nu + (_pf[1] - W.a[1]) * W.nv) < 0.05 and 0 < W.s_of(*_pf) < W.L


W = find("BodyE", _on_front)
AXF = W
AX_COLS = [W.L * (k + 0.5) / 6 for k in range(6)]
R_AXB = (12.90, 14.40)                              # annex ground row: heads level with the door head (review, SV)
sd = AX_COLS[3]                                     # the door sits right under column 4 (SV Nov 2024)
zd = round(W.ground(sd - 0.8, sd + 0.8, w=1.0, fn=max) + 0.12, 2)
door(W, sd, 1.20, zd, 2.45, transom=0.55)          # the massing wall is the door plane
W.mb.box(sd - 1.00, sd - 0.60, OFF, OFF + 0.14, zd, zd + 2.58, STONE, "FLR")      # architrave + cornice (kept under
W.mb.box(sd + 0.60, sd + 1.00, OFF, OFF + 0.14, zd, zd + 2.58, STONE, "FLR")      # the 1st-floor sill above it)
W.mb.box(sd - 1.15, sd + 1.15, OFF, OFF + 0.24, zd + 2.58, min(zd + 2.86, R_F1F[0] - 0.12), STONE, "FTDLR")
W.db.box(sd + 1.12, sd + 1.48, OFF, OFF + 0.03, zd + 1.35, zd + 1.75, BRONZE, "FTDLR")   # plaque
lantern(W, sd - 1.45, zd + 2.20)
zg_a = W.ground(sd - 1.2, sd + 1.2, w=2.0, fn=min)
W.mb.box(sd - 1.20, sd + 1.20, OFF, OFF + 1.50, zg_a - 0.30, zd, STONE, "FTLR")     # entrance landing (collides)
ENTRANCES.append(("Annex door, single glazed leaf in a recessed stone surround", "N Bellefield Ave sidewalk",
                  W.uv(sd, OFF + 1.5), zd, zg_a))
for x in AX_COLS:
    if abs(x - sd) > 1.4 and W.ground(x - 0.6, x + 0.6, w=0.6, fn=max) < R_AXB[0] - 0.3:
        window(W, x, "single", R_AXB, mull_m=STONE)
    window(W, x, "single", R_F1F, mull_m=STONE)
    balconette(W, x - 0.62, x + 0.62, R_F1F[0])
    for row in ROWS_UPPER:
        window(W, x, "single", row)
    balustrade(W, x - 0.55, x + 0.55, BC[1], R_UP[0][0] - 0.08)
    balustrade(W, x - 0.55, x + 0.55, MC[1], R_AT[0] - 0.08)
build_skin(W, m_body, zcuts=(BC[0], W.plinth))
DONE.add(W.name)

# ================================================================== S wing south face: the service opening (2 bays,
# dark, with bollards) ~10 m W of the annex corner (pano VZWhgMY2 heading 228)
SW = find("BodyE", lambda W: not W.skew and W.side == "S")
for uc in (-274.6, -271.6):
    sv = SW.s_of(uc, MS["S_WALL"])
    g = SW.ground(sv - 1.3, sv + 1.3, w=1.0, fn=min)
    SW.holes.append((sv - 1.25, sv + 1.25, g - 0.3, 14.10))
    SW.mb.rect_w(sv - 1.25, sv + 1.25, g - 0.3, 14.10, G_W, 1, BRONZE)      # dark opening on the massing face
    SW.mb.box(sv - 1.40, sv + 1.40, OFF, OFF + 0.06, 14.10, 14.40, STONE, "FTD")     # lintel
SERVICE = [SW.uv(SW.s_of(-273.1, MS["S_WALL"]), 0.5)]


# ================================================================== every other face: window rhythm
def auto_windows(W, rows, spacing=3.0, margin=0.9, pattern=("pair", "single"), f1=None):
    """columns at an even spacing along each clear run; alternating pairs and singles (Street View along the drive)"""
    run, runs = None, []
    n = max(2, int(W.L / 0.25) + 1)
    for k in range(n):
        sv = W.L * k / (n - 1)
        bd = W.band(sv)
        ok = bd is not None and bd[1] > R_UP[0][1] + 0.3
        if ok and run is None:
            run = sv
        if (not ok or k == n - 1) and run is not None:
            runs.append((run, sv if ok else W.L * (k - 1) / (n - 1)))
            run = None
    cols = []
    for A, B in runs:
        span = B - A - 2 * margin - 1.95
        if span < -1e-6:
            continue
        cnt = int(span / spacing + 1e-6) + 1
        step = span / (cnt - 1) if cnt > 1 else 0
        for j in range(cnt):
            cols.append((A + margin + 1.95 / 2 + (j * step if cnt > 1 else span / 2), pattern[j % len(pattern)]))
    for sc, kd in cols:
        width = KIND[kd][0]
        for row in rows + ([f1] if f1 else []):
            if not W.fits(sc - width / 2, sc + width / 2, *row):
                continue
            if W.ground(sc - width / 2 - 0.2, sc + width / 2 + 0.2, w=0.6, fn=max) > row[0] - 0.30:
                continue
            if any(h[0] - 0.3 < sc + width / 2 and h[1] + 0.3 > sc - width / 2 and h[2] < row[1] + 0.3
                   and h[3] > row[0] - 0.3 for h in W.holes):
                continue
            if row is R_F1:
                arch_window(W, sc, R_F1)
            else:
                window(W, sc, kd, row)
        if W.stone_base and W.fits(sc - width / 2, sc + width / 2, *R_UP[0]):
            balustrade(W, sc - width / 2, sc + width / 2, BC[1], R_UP[0][0] - 0.08)
        if W.fits(sc - width / 2, sc + width / 2, *R_AT):
            balustrade(W, sc - width / 2, sc + width / 2, MC[1], R_AT[0] - 0.08)
    return cols


for W in WALLS:
    if W.name in DONE:
        continue
    kind = W.vol["kind"]
    if kind == "body":
        rows = [R_BASE] + ROWS_UPPER
        if is_court_w(W):
            auto_windows(W, rows, spacing=3.2, pattern=("single",), f1=R_F1)
        elif is_annex(W):
            auto_windows(W, rows, spacing=2.9, pattern=("single",), f1=R_F1F)
        else:
            auto_windows(W, rows, spacing=3.0, pattern=("pair", "single"), f1=R_F1F)
        build_skin(W, m_body, zcuts=(BC[0], W.plinth))
    elif kind == "low":
        if W.side == "N":                           # light-well foot seen from the E court: ground-floor windows
            for f in (0.3, 0.7):
                sc = W.L * f
                if W.fits(sc - 0.5, sc + 0.5, *R_F1F, above=0.2):
                    window(W, sc, "single", R_F1F)
        build_skin(W, m_body, zcuts=(W.plinth,))
    else:
        build_skin(W, m_ph)
    DONE.add(W.name)

# a steel door onto the roof in each big penthouse that stands on the roof (its longest S or W face)
for W in WALLS:
    if W.vol["kind"] == "ph" and W.L > 2.8 and W.vol["name"] in ("PH_Spine", "PH_Notch") and W.side in ("S", "W") and \
            not any(W2.vol is W.vol and W2.side == W.side and W2.L > W.L for W2 in WALLS):
        bo = W.segs[0][2]
        if bo > ROOF_W + 0.2:
            continue                                # stands on a machine room, not on the roof
        sc = W.L / 2
        W.db.rect_w(sc - 0.48, sc + 0.48, bo + 0.02, bo + 2.12, OFF + 0.015, 1, METAL)

# ================================================================== cornices and bands (wall-local)
for W in WALLS:
    if W.vol["kind"] != "body":
        continue
    for a0, b0, bo, tp in W.segs:
        if tp < PAR_TOP - 0.01:
            continue                                # internal roof step, no cornice
        a = -ext_a(W, OFF + 0.45) if a0 < 1e-6 else a0
        b = W.L + ext_b(W, OFF + 0.45) if b0 > W.L - 1e-6 else b0
        ia = 0.0 if (a0 < 1e-6 and W.straight_a) else 1.0      # inset of bands at a straight joint: none
        ib = 0.0 if (b0 > W.L - 1e-6 and W.straight_b) else 1.0
        if bo < MC[0]:                              # main cornice: fascia, soffit, sloped crown
            W.mb.box(a, b, OFF, OFF + 0.35, MC[0], MC[0] + 0.20, STONE, "FD")
            W.mb.face([(a, OFF + 0.35, MC[0] + 0.20), (b, OFF + 0.35, MC[0] + 0.20), (b, OFF, MC[1]),
                       (a, OFF, MC[1])], (0, 1, 1), STONE)
        if bo < BC[0] and W.stone_base:             # base cornice on the limestone base
            W.mb.box(a + 0.23 * ia, b - 0.23 * ib, OFF, OFF + 0.22, BC[0], BC[1], STONE, "FTD")
        if bo < W.plinth and not W.stone_base:      # water-table cap on the brick faces, broken at openings through it
            zc0, zc1 = W.plinth - 0.12, W.plinth
            runs = [(a + 0.3 * ia, b - 0.3 * ib)]
            for h in W.holes:
                if h[2] < zc1 and h[3] > zc0:
                    cut0, cut1 = h[0] - 0.15, h[1] + 0.15
                    runs = [r for r0, r1 in runs for r in ((r0, min(r1, cut0)), (max(r0, cut1), r1)) if r[1] - r[0] > 0.05]
            for r0, r1 in runs:
                W.mb.box(r0, r1, OFF, OFF + 0.05, zc0, zc1, STONE, "FTLR")

for W in WALLS:
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)


# ================================================================== parapet coping (world coords)
cp = MB()
for i, W in enumerate(WALLS):
    dz = 0.004 * (i % 2)
    M = W.M
    kind = W.vol["kind"]
    if kind != "body":
        continue                                    # penthouse tops are dark flat roofs flush with their walls
    pw = PAR_W
    h = 0.16
    for a, b, bo, tp in W.segs:
        if tp < PAR_TOP - 0.01:
            continue
        if a < 1e-6:
            a = -ext_a(W, OFF + 0.06)
        if b > W.L - 1e-6:
            b = W.L + ext_b(W, OFF + 0.06)
        z = tp + 0.02 + dz
        ov = OFF + 0.06
        P = lambda s_, w_, z_: M @ V(s_, w_, z_)
        cp.face_xyz([P(a, -pw, z), P(b, -pw, z), P(b, ov, z), P(a, ov, z)], (0, 0, 1), STONE)
        cp.face_xyz([P(a, ov, z - h), P(b, ov, z - h), P(b, ov, z), P(a, ov, z)], tuple(W.n), STONE)
        cp.face_xyz([P(a, OFF, z - h), P(b, OFF, z - h), P(b, ov, z - h), P(a, ov, z - h)], (0, 0, -1), STONE)
        cp.face_xyz([P(a, -pw, tp), P(b, -pw, tp), P(b, -pw, z), P(a, -pw, z)], tuple(-W.n), STONE)
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)

# 2024 rooftop solar (240 panels): NOT modelled. The only top-down imagery (Google satellite) predates the install and
# the Apr-May 2024 lidar shows no panel level, so the array layout is unknown (NOTES.md "Facades").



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


for c in list(top.children):
    if c.name.endswith("_DETAIL"):
        c["cm_collide"] = 0
print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
for W in WALLS:
    print("FACE", W.name, "skew" if W.skew else "", "L", round(W.L, 2), "zg", round(W.zg, 2), "holes", len(W.holes),
          [(round(a, 2), round(b, 2), round(bo, 2), round(tp, 2)) for a, b, bo, tp in W.segs])
for W in WALLS:
    for tag, lst in (("a", W.straight_a), ("b", W.straight_b)):
        for W2 in lst:
            print("STRAIGHT", W.name, tag, "->", W2.name, "plinth", round(W.plinth, 2), round(W2.plinth, 2))
for e in ENTRANCES:
    (u, v), zs, zg_ = e[2], e[3], e[4]
    x, y = Wf(u, v)
    print("ENTRANCE", e[0], "|", e[1], f"| uv ({u:.2f}, {v:.2f}) xy ({x:.2f}, {y:.2f}) sill {zs:.2f} grade {zg_:.2f}")
for (u, v) in SERVICE:
    x, y = Wf(u, v)
    print("SERVICE", f"uv ({u:.2f}, {v:.2f}) xy ({x:.2f}, {y:.2f})")
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
