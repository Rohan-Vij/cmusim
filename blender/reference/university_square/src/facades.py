# University Square (4625 Fifth Ave, OSM way/167499007, cmu:false): facades and roofs (PASS 2).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/university_square.blend \
#       --python blender/reference/university_square/src/facades.py
# Keeps UNIVERSITY_SQUARE_MASSING as it is (the lidar-verified shadow / collider source), rebuilds every other child
# collection of UNIVERSITY_SQUARE, box UVs, runs the lidar check, saves.
#
# Method (as fairfax_apartments, across Fifth Ave): every vertical face of every massing volume is clipped against the
# others; each exposed band gets a skin OFF proud of the massing with recessed punched openings.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026 on Fifth Ave: pano g5rL1jZ3SyWp1PAqQsZAnA (40.4470043, -79.9482283) heading 355 / 10: the
#     middle courtyard, the bar face with its two balcony stacks in the inner corners, the light cast-stone base storey
#     with its high strip windows, both south leg ends (window columns pair-pair-single-single, mirrored);
#     pano GXSruw2IVyYRTLgaJ_wUKg (40.4470201, -79.948117) headings 10 / 45 / 335: the entrance walk to the corner under
#     the east balcony stack (lamp post "4615"), the grey steel door in the E leg's end, the E courtyard;
#     pano 9fhoiEGPIh9Tyb2dFhjIAA (40.4469476, -79.9487079) heading 345: W courtyard, W leg end with a blank base.
#   Street View Nov 2024 N Craig St: pano Yx7yemUxEJrf1g3gEn9puw heading 85: W block W face, 6 columns
#     (single, 4 pairs, single), 8 window rows, brick to the ground, grilles under the lowest row.
#   Street View Mar 2025 N Neville St: pano EbdhVLvO_g6yHY3lnnhOlg headings 243 / 265: E block E face, 10 rows on the
#     downhill side, white sectional garage door near the N end, raised steel letters "UNIVERSITY SQUARE NO. 1" /
#     "DELIVERY ENTRANCE" with a lamp and a "4625" plaque near the S end; the brick podium with two window rows.
# Frame (massing.py): x = u cos TH - v sin TH, y = u sin TH + v cos TH, TH = 5.51 deg; +v = away from Fifth Ave.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "university_square", "UNIVERSITY_SQUARE"
HERE = ROOT + f"/blender/reference/{SLUG}/"
TH = math.radians(5.51)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    return (u * _c - v * _s, u * _s + v * _c)


OFF, G_W = 0.10, 0.02           # skin plane / glass plane (w outward of the massing wall): 0.08 reveal
BRICK, STONE, CONC = "MAT_BrickRed", "MAT_CastStone", "MAT_Concrete"
GLASS, WHITE, METAL = "MAT_GlassDark", "MAT_WhitePanel", "MAT_MetalPanel"

# ---- storeys. Roof 32.52, coping 32.95. Street View: 8 brick window rows above a light cast-stone base storey on the
# Fifth Ave courtyard faces (the lowest brick row sits right on the base), 10 rows on the downhill N Neville St side.
# Floor-to-floor 2.65 m (9 storeys + a basement storey exposed in the east).
FTF = 2.65
SILL2 = 11.30
ROWS_UP = [(SILL2 + FTF * k, SILL2 + FTF * k + 1.40) for k in range(8)]       # floors 2..9
ROW_F1 = (SILL2 - FTF, SILL2 - FTF + 1.40)                                     # raised ground floor (8.65..10.05)
ROW_B = (SILL2 - 2 * FTF, SILL2 - 2 * FTF + 1.40)                              # basement, downhill east only
FLOOR_Z = [r[0] - 0.85 for r in ROWS_UP]                                       # floor levels 2..9 (balcony slabs)
BASE_TOP = 11.12                                                               # cast-stone base storey top
BAR_S = 280.61

ref = json.load(open(HERE + "ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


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


mat(STONE, (0.80, 0.77, 0.69), 0.85)                     # light cast-stone base storey (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark residential windows (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                      # white aluminium sash frames, balcony rails, garage door
mat(METAL, (0.70, 0.71, 0.71), 0.5, 0.3)                 # steel doors, AC sleeves, louvres, lamps (shared)
assert all(n in bpy.data.materials for n in (BRICK, CONC, "MAT_RoofMembraneDark"))   # from massing.py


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

    def quad_w(s, a, b, z0, z1, w, m):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.face([(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, 1, 0), m)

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


# ================================================================== massing volumes (from _plan.json + the .blend)
PLAN = json.load(open(HERE + "src/_plan.json"))


def ztop(name):
    o = bpy.data.objects[name]
    return max((o.matrix_world @ v.co).z for v in o.data.vertices)


VOLS = []
VOLS.append(dict(name="Body", ring=PLAN["M_Body"], z=ztop("M_Body"), top=ztop("M_Parapet"), kind="body"))
for nm in ("M_Firewall_W", "M_Firewall_E"):
    VOLS.append(dict(name=nm[2:], ring=PLAN[nm], z=ztop(nm), top=ztop(nm), kind="fin"))
VOLS.append(dict(name="Chase", ring=PLAN["M_Chase_WN"], z=ztop("M_Chase_WN"), top=ztop("M_Chase_WN"), kind="chase"))
VOLS.append(dict(name="Podium", ring=PLAN["M_Podium"], z=ztop("M_Podium"), top=ztop("M_Podium"), kind="podium"))
for nm in PLAN:
    if nm.startswith("M_PH_"):
        VOLS.append(dict(name=nm[2:], ring=PLAN[nm], z=ztop(nm), top=ztop(nm), kind="roof"))
Z_ROOF = VOLS[0]["z"]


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
    """One vertical face of a massing volume, between plan points a and b; outward = right of a->b."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        s.a, s.b = ring[k], ring[(k + 1) % len(ring)]
        (ua, va), (ub, vb) = s.a, s.b
        du, dv = ub - ua, vb - va
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du
        s.side = "E" if s.nu > 0.7 else "W" if s.nu < -0.7 else "N" if s.nv > 0.7 else "S"
        s.line = (va + vb) / 2 if abs(du) > abs(dv) else (ua + ub) / 2
        s.name = f"{vol['name']}_{s.side}{k}"
        s.p0 = Vector((*G(*s.a), 0.0))
        p1 = Vector((*G(*s.b), 0.0))
        s.t = (p1 - s.p0) / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.nofloor = set()        # holes whose sill / threshold forms the reveal floor (no coplanar reveal floor)
        s.block = []             # solid trim (entrance surround) that windows must keep clear of
        s.ledge_skip = []        # s-ranges the base ledge must skip
        s.scuts = set()
        s.zg = s.ground(w=1.0) - 0.30
        s.segs = s._segments()

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_at_u(s, u):
        return (u - s.a[0]) / s.du

    def s_at_v(s, v):
        return (v - s.a[1]) / s.dv

    def xy(s, sv, w=0.0):
        return G(*s.uv(sv, w))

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
                # project the vertex on the wall line; keep it if it lies on the line (within 1.5 m) and inside
                du, dv = u - s.a[0], v - s.a[1]
                sq = du * s.du + dv * s.dv
                off = abs(du * s.nu + dv * s.nv)
                if 0 < sq < s.L and off < 1.5:
                    cuts.add(sq)
        cuts = sorted(cuts)
        out = []
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-4:
                continue
            if s.vol["kind"] == "body" and any(v_["kind"] == "fin" and in_ring(*s.uv((a + b) / 2, -0.05), v_["ring"])
                                               for v_ in VOLS):
                continue                          # backed by a fin wall: the fin's own face is skinned
            cv = cover_at(*s.uv((a + b) / 2, 0.05), s.vol)
            bot = max(s.zg, cv["z"]) if cv is not None else s.zg
            tp = s.vol["top"]
            if tp - bot < 0.02:
                continue
            if out and abs(out[-1][1] - a) < 1e-6 and abs(out[-1][2] - bot) < 1e-4:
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

    def free(s, a, b, z0, z1, pad=0.25):
        return not any(h[0] - pad < b and h[1] + pad > a and h[2] < z1 + pad and h[3] > z0 - pad
                       for h in s.holes + s.block)


# ------------------------------------------------------------------ material map
def court_face(W):
    """faces that look onto Fifth Ave or into the three south courtyards carry the cast-stone base storey"""
    if W.vol["kind"] != "body":
        return False
    if W.side in "SEW" and max(W.a[1], W.b[1]) <= BAR_S + 0.05:
        return True
    return False


def m_of(W, sv, z):
    if W.vol["kind"] == "podium":
        return BRICK
    if W.vol["kind"] == "fin":
        return STONE              # review defect 4: the fin walls are a light plain wall (pano GXSruw2 h5, Google 3D SE)
    if W.court and z < BASE_TOP:
        return STONE
    return BRICK


# ------------------------------------------------------------------ skin with holes
def continues(W, sv):
    """the W fin and the chase share their north plane: a fin / chase skin must not run past the seam into the other
    (review defect 10: coplanar skins, brick against stone once the fin is stone)"""
    if W.vol["kind"] not in ("fin", "chase"):
        return False
    p = W.uv(sv, -0.05)
    return any(v_ is not W.vol and v_["kind"] in ("fin", "chase") and in_ring(*p, v_["ring"]) for v_ in VOLS)


def build_skin(W):
    segs = [list(sg) for sg in W.segs]
    if not segs:
        return
    if abs(segs[0][0]) < 1e-6 and not continues(W, -0.2):
        segs[0][0] = -OFF
    if abs(segs[-1][1] - W.L) < 1e-6 and not continues(W, W.L + 0.2):
        segs[-1][1] = W.L + OFF
    H = W.holes
    hc = set()
    for (a, b, za, zb) in H:
        hc |= {a, b}
    zcuts = (BASE_TOP,) if W.court else ()
    for a0, b0, bo, tp in segs:
        cuts = sorted({a0, b0} | {c for c in hc | W.scuts if a0 < c < b0})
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
                zs = [z0] + [c for c in zcuts if z0 < c < z1] + [z1]
                for za, zb in zip(zs, zs[1:]):
                    W.mb.quad_w(a, b, za, zb, OFF, m_of(W, mid, (za + zb) / 2))
    for h in H:                                  # reveals
        (a, b, za, zb) = h
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        if h not in W.nofloor:                   # review defect 6: the sill / threshold top is the reveal floor
            W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ windows / doors
KIND = {"pair": 1.75, "single": 0.85, "strip": 1.75, "wide": 2.60}


def window(W, sc, kind, row, ac=False, width=None, grille=False):
    """white aluminium window in a brick reveal: two side-by-side sashes for a pair (Street View), one for a single;
    each sash has a horizontal meeting rail. Concrete sill."""
    width = width or KIND[kind]
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.nofloor.add((a, b, za, zh))
    W.mb.quad_w(a, b, za, zh, G_W, GLASS)
    d = W.db
    w1 = G_W + 0.04
    fw = 0.06
    d.quad_w(a, b, zh - fw, zh, w1, WHITE)                      # head
    d.quad_w(a, b, za, za + fw, w1, WHITE)                      # bottom rail
    d.quad_w(a, a + fw, za + fw, zh - fw, w1, WHITE)            # jambs
    d.quad_w(b - fw, b, za + fw, zh - fw, w1, WHITE)
    zm = za + (zh - za) * 0.55
    d.quad_w(a + fw, b - fw, zm - 0.03, zm + 0.03, w1 + 0.005, WHITE)    # meeting rail
    if kind in ("pair", "strip", "wide"):
        n = 3 if kind == "wide" else 2
        for i in range(1, n):
            x = a + width * i / n
            d.quad_w(x - 0.04, x + 0.04, za + fw, zh - fw, w1 + 0.005, WHITE)
    if grille:                                   # security grille (pano g5rL1jZ3 h22: the small window under the E stack)
        for k in range(1, 6):
            x = a + width * k / 6
            d.quad_w(x - 0.012, x + 0.012, za + fw, zh - fw, w1 + 0.02, METAL)
        for zz in (za + (zh - za) * 0.3, za + (zh - za) * 0.75):
            d.quad_w(a + fw, b - fw, zz - 0.012, zz + 0.012, w1 + 0.021, METAL)
    sm = CONC if not (W.court and za < BASE_TOP) else STONE
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.05, za - 0.07, za, sm, "FT")
    if W.court and za - 0.48 < BASE_TOP + 0.05 and za > BASE_TOP:
        ac = False                               # no sleeve under the base ledge
    if ac:                                       # through-wall AC sleeve under one sash (Street View: many)
        x0 = a + 0.10
        d.quad_w(x0, x0 + 0.62, za - 0.48, za - 0.16, OFF + 0.012, METAL)


def door(W, sc, width, zs, height, leaf=METAL, glazed=False):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.nofloor.add((a, b, zs, zt))
    W.mb.quad_w(a, b, zs, zt, G_W, GLASS if glazed else leaf)
    d = W.db
    fw = 0.07
    fm = METAL
    e = G_W + 0.03
    d.quad_w(a, a + fw, zs, zt, e, fm)
    d.quad_w(b - fw, b, zs, zt, e, fm)
    d.quad_w(a, b, zt - fw, zt, e, fm)
    if glazed:
        d.quad_w(a, b, zs, zs + 0.20, e, fm)
        if width > 1.4:
            d.quad_w(sc - 0.04, sc + 0.04, zs, zt - fw, e, fm)
        d.quad_w(a + fw, b - fw, zs + 0.98, zs + 1.04, e + 0.01, fm)    # push bar line
    else:
        d.quad_w(b - 0.16, b - 0.10, zs + 0.98, zs + 1.06, e + 0.03, fm)  # lever handle
    # concrete threshold flush with the landing
    W.mb.box(a, b, G_W, OFF, zs - 0.05, zs, CONC, "T")
    return zs, zt


def landing(W, s0, s1, z, depth, collide_mb=None):
    """concrete landing slab in front of a door at sill level, down to the ground, plus steps (risers <= 0.30) to the
    lowest ground in front"""
    mb = collide_mb or W.mb
    g_far = W.ground(s0, s1, w=OFF + depth + 0.6, fn=min)
    mb.box(s0, s1, OFF, OFF + depth, min(g_far, z) - 0.35, z, CONC, "FTLR")
    drop = z - g_far
    if drop > 0.20:
        n = max(1, int(math.ceil(drop / 0.30 - 1e-6)))
        rise = drop / (n + 0)
        for i in range(1, n):
            zt = z - rise * i
            w0 = OFF + depth + 0.30 * (i - 1)
            mb.box(s0, s1, w0, w0 + 0.30, g_far - 0.35, zt, CONC, "FTLR")


def columns(L, kinds, margin=None):
    """evenly spaced column centres for a list of window kinds across a face of length L"""
    n = len(kinds)
    return [(L * (i + 0.5) / n, k) for i, k in enumerate(kinds)]


def auto_columns(W, skip=(), pitch=3.3, margin=0.9, row=None):
    """runs of the face that can hold the upper rows, minus skip zones -> alternating pair / single columns"""
    row = row or ROWS_UP[3]
    n = max(2, int(W.L / 0.2) + 1)
    runs, run = [], None
    for k in range(n):
        sv = W.L * k / (n - 1)
        ok = W.fits(sv - 0.01, sv + 0.01, *row) and not any(x0 <= sv <= x1 for x0, x1 in skip)
        if ok and run is None:
            run = sv
        if (not ok or k == n - 1) and run is not None:
            runs.append((run, sv if ok else W.L * (k - 1) / (n - 1)))
            run = None
    out = []
    for A, B in runs:
        span = B - A - 2 * margin
        if span < 0.9:
            continue
        cnt = max(1, int(span / pitch) + 1)
        for j in range(cnt):
            sc = A + margin + (span * (j + 0.5) / cnt)
            kd = "pair" if j % 2 == 0 else "single"
            if span < 2.4:
                kd = "single"
            out.append((sc, kd))
    return out


def place_columns(W, cols, rows, ac=True, no_ac_rows=()):
    for ri, row in enumerate(rows):
        for ci, (sc, kd) in enumerate(cols):
            wd = KIND[kd]
            if not W.fits(sc - wd / 2, sc + wd / 2, *row):
                continue
            if W.ground(sc - wd / 2 - 0.2, sc + wd / 2 + 0.2, w=0.6, fn=max) > row[0] - 0.30:
                continue
            if not W.free(sc - wd / 2, sc + wd / 2, *row):
                continue
            window(W, sc, kd, row, ac=ac and ri not in no_ac_rows and (ri * 3 + ci * 5) % 4 == 1)


def lamp(W, sc, z, w0=OFF):
    d = W.db
    d.box(sc - 0.03, sc + 0.03, w0, w0 + 0.28, z + 0.32, z + 0.36, METAL, "FTDLR")
    d.box(sc - 0.16, sc + 0.16, w0, w0 + 0.30, z, z + 0.30, METAL, "FTDLR")
    d.box(sc - 0.12, sc + 0.12, w0 + 0.30, w0 + 0.315, z + 0.04, z + 0.20, WHITE, "F")


def sconce(W, sc, z, w0=OFF):
    W.db.box(sc - 0.07, sc + 0.07, w0, w0 + 0.14, z, z + 0.26, METAL, "FTDLR")


# ================================================================== build every face
WALLS = []
for vol in VOLS:
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.segs:
            W.court = court_face(W)
            WALLS.append(W)


def find(vname, side, line, tol=0.3):
    for W in WALLS:
        if W.vol["name"] == vname and W.side == side and abs(W.line - line) < tol:
            return W
    raise KeyError((vname, side, line))


ROWS_ALL = [ROW_B, ROW_F1] + ROWS_UP
DONE = set()
LOG = []

# ---------------------------------------------------------------- balcony stacks on the bar's courtyard faces
# Street View (both Fifth Ave panos) and Google 3D from the S / SE: a stack of loggias in each inner corner where the bar
# meets a leg or an end block, floors 2..9: dark voids with white rails near the wall plane, slab edges barely proud.
# The lidar shows no return more than 0.3 m out of the wall, so (review defect 3, the cheap option: the massing stays
# lidar-exact) each stack is framed by 0.30 m brick cheeks with concrete slabs between them and full-height dark glazing
# between the slabs, so it reads as a recess; a concrete head slab closes the top.
BAL = [(-262.75, -259.75), (-248.94, -245.94), (-231.87, -228.87), (-199.63, -196.63), (-182.64, -179.64),
       (-168.95, -165.95)]
BAL_D = 0.30
CHEEK = 0.25
ENTRY_STACK = (-248.94, -245.94)          # the W courtyard main entrance is under this stack (review defect 1)
SURR_TOP = BASE_TOP + 0.02                # the entrance surround rises to the base-storey ledge
for W in WALLS:
    if W.vol["kind"] != "body" or W.side != "S" or abs(W.line - BAR_S) > 0.1:
        continue
    skip = []
    for u0, u1 in BAL:
        s0, s1 = sorted((W.s_at_u(u0), W.s_at_u(u1)))
        if s1 < 0 or s0 > W.L:
            continue
        entry = (u0, u1) == ENTRY_STACK
        skip.append((s0 - 0.5, s1 + 0.5))
        W.ledge_skip.append((s0 - CHEEK, s1 + CHEEK))
        d = W.db
        # brick cheeks (stone across the base storey), clipped to the face
        c0, c1 = max(s0 - CHEEK, 0.0), min(s1 + CHEEK, W.L)
        zc0 = SURR_TOP if entry else FLOOR_Z[0] - 0.20
        ztop_c = FLOOR_Z[-1] + 2.65
        for a_, b_ in ((c0, s0), (s1, c1)):
            if b_ - a_ < 0.02:
                continue
            if zc0 < BASE_TOP:
                W.mb.box(a_, b_, OFF, OFF + BAL_D + 0.02, zc0, BASE_TOP, STONE, "FDLR")
            W.mb.box(a_, b_, OFF, OFF + BAL_D + 0.02, max(zc0, BASE_TOP), ztop_c, BRICK,
                     "FTLR" + ("D" if zc0 >= BASE_TOP else ""))
        W.mb.box(s0, s1, OFF, OFF + BAL_D + 0.02, ztop_c - 0.20, ztop_c, CONC, "FTD")      # head slab
        for k, zf in enumerate(FLOOR_Z):
            # full-height glazed door + window wall at the back of the loggia, slab to slab
            za, zh = zf, zf + 2.45
            W.holes.append((s0, s1, za, zh))
            W.mb.quad_w(s0, s1, za, zh, G_W, GLASS)
            for x in (s0, s0 + 0.95, s1 - 0.06):
                d.quad_w(x, x + 0.06, za, zh, G_W + 0.04, WHITE)
            d.quad_w(s0, s1, zh - 0.30, zh - 0.24, G_W + 0.04, WHITE)                  # transom bar
            if entry and k == 0:
                # floor 2 over the entrance: the stone surround is the loggia's parapet, a rail stands on it
                wr = OFF + 0.14
                d.box(s0, s1, wr - 0.04, wr, zf + 1.00, zf + 1.05, WHITE, "FTDLR")
                for kk in range(int((s1 - s0) / 0.12) + 1):
                    x = s0 + 0.03 + kk * 0.12
                    if x > s1 - 0.03:
                        break
                    d.quad_w(x - 0.012, x + 0.012, SURR_TOP, zf + 1.00, wr - 0.01, WHITE)
                continue
            # slab (collides) and rail (detail)
            W.mb.box(s0, s1, OFF, OFF + BAL_D, zf - 0.20, zf, CONC, "FTD")
            wr = OFF + BAL_D - 0.03
            d.box(s0, s1, wr - 0.04, wr, zf + 1.00, zf + 1.05, WHITE, "FTDLR")      # top rail
            d.box(s0, s1, wr - 0.02, wr, zf + 0.10, zf + 0.14, WHITE, "FT")         # bottom rail
            for kk in range(int((s1 - s0) / 0.12) + 1):                           # pickets
                x = s0 + 0.03 + kk * 0.12
                if x > s1 - 0.03:
                    break
                d.quad_w(x - 0.012, x + 0.012, zf + 0.14, zf + 1.00, wr - 0.01, WHITE)
    W.bal_skip = skip

SIGNS = []

# ---------------------------------------------------------------- MAIN entrance: W courtyard, under the W stack
# Review defect 1 (pano 9fhoiEGP h345 / h6): a dark aluminium storefront (sidelight, pair of glass doors, sidelight,
# transom) in a shallow light cast-stone surround about 4.5 m wide running W from the W leg's W face, raised letters
# "UNIVERSITY SQUARE" above the transom, a wall lamp over them; the floor-2 loggia directly above. No lidar returns at
# u -250..-246, v 275..280: the surround projects 0.20 m. Grade flat 7.23..7.34.
for W in WALLS:
    if W.vol["kind"] == "body" and W.side == "S" and abs(W.line - BAR_S) < 0.1 and W.a[0] < -248 < W.b[0]:
        break
MAIN = W
sc = W.s_at_u(-248.0)
SF_H, SF_T = 2.40, 0.25                    # door height, transom
SF_A, SF_B = sc - 1.60, sc + 1.60          # storefront: 0.70 sidelight | 1.70 pair of doors | 0.70 sidelight
SR_A, SR_B = W.s_at_u(-250.40), min(W.s_at_u(-245.75), W.L)
zs = W.ground(SF_A, SF_B, w=0.6, fn=max) + 0.03
zt = zs + SF_H + SF_T
W.holes.append((SF_A, SF_B, zs, zt))
W.nofloor.add((SF_A, SF_B, zs, zt))
W.mb.quad_w(SF_A, SF_B, zs, zt, G_W, GLASS)
W.mb.box(SF_A, SF_B, G_W, OFF, zs - 0.05, zs, CONC, "T")                         # threshold
d = W.db
e = G_W + 0.03
fw = 0.07
for x in (SF_A, SF_A + 0.70 + 0.03, sc - 0.035, SF_B - 0.70 - 0.10, SF_B - fw):  # jambs + mullions + door meeting stile
    d.quad_w(x, x + fw, zs, zt, e, METAL)
d.quad_w(SF_A, SF_B, zt - fw, zt, e, METAL)                                      # head
d.quad_w(SF_A, SF_B, zs + SF_H - 0.04, zs + SF_H + 0.04, e, METAL)              # transom bar
d.quad_w(SF_A, SF_B, zs, zs + 0.20, e, METAL)                                    # bottom rail
d.quad_w(sc - 0.80, sc + 0.80, zs + 0.98, zs + 1.04, e + 0.01, METAL)            # push bars
# cast-stone surround 0.20 m proud: two piers and a head band up to the base ledge (collides)
SW = OFF + 0.20
W.mb.box(SR_A, SF_A, OFF, SW, W.zg, SURR_TOP, STONE, "FLR")
if SR_B - SF_B > 0.02:
    W.mb.box(SF_B, SR_B, OFF, SW, W.zg, SURR_TOP, STONE, "FLR")
W.mb.box(SF_A, SF_B, OFF, SW, zt, SURR_TOP, STONE, "FD")
W.mb.box(SR_A, SR_B, OFF, SW, SURR_TOP - 0.001, SURR_TOP, STONE, "T")
W.block.append((SR_A, SR_B, W.zg, SURR_TOP))
find("Body", "W", -245.69, tol=0.01).ledge_skip.append((-1.0, OFF + 0.21))     # the W leg's ledge stops in front of the surround
W.ledge_skip.append((SR_A, SR_B))
landing(W, sc - 2.0, sc + 2.0, zs, 1.6)
MAIN_SIGN = (W, sc, zt + 0.10, 2.60, 0.28, "UNIVERSITY SQUARE", SW, STONE)      # SIGN_3 (appended below)
lamp(W, sc, zt + 0.48, w0=SW)
MAIN_ENTRANCE = (W.uv(sc, 2.0), zs)

# middle courtyard, bar S face under the E stack (review defect 2, pano g5rL1jZ3 h22): no door, only a dark window
# and a smaller grilled window in the base storey
BM = None
for W in WALLS:
    if W.vol["kind"] == "body" and W.side == "S" and abs(W.line - BAR_S) < 0.1 and W.a[0] < -198 < W.b[0]:
        BM = W
window(BM, BM.s_at_u(-198.45), "strip", ROW_F1, width=1.50)
window(BM, BM.s_at_u(-200.55), "single", (ROW_F1[0] + 0.25, ROW_F1[1]), width=0.75, grille=True)

# middle courtyard entrance (the "4615" walk): E leg W face, s = 0 at the bar corner (v 280.61) running S.
# A dark single glazed door first from the corner, then three tall narrow glazed panels with sconces; the first three
# upper window columns from the corner are singles (pano g5rL1jZ3 h22 / h30).
EL = find("Body", "W", -196.38, tol=0.01)
assert EL.dv < 0, "E leg W face must run from the bar corner southwards"
sdoor = 2.4
zs2 = EL.ground(sdoor - 0.8, sdoor + 0.8, w=0.6, fn=max) + 0.03
door(EL, sdoor, 1.00, zs2, 2.20, glazed=True)
landing(EL, 1.7, 3.1, zs2, 1.4)
sconce(EL, sdoor + 0.75, zs2 + 1.85)
for sp in (5.3, 8.2, 11.6):
    g = EL.ground(sp - 0.6, sp + 0.6, w=0.6, fn=max)
    window(EL, sp, "single", (g + 0.30, g + 2.40), width=1.00)
    sconce(EL, sp + 0.75, g + 1.95)
EL_COLS = [(2.4, "single"), (5.3, "single"), (8.2, "single"), (11.6, "pair"), (14.6, "single"), (17.4, "pair")]
place_columns(EL, EL_COLS, [ROW_F1] + ROWS_UP)
DONE.add(EL.name)
ENTRANCE_4615 = (EL.uv(sdoor, 1.5), zs2)

# E block E face, N Neville St: garage door near the N end, delivery entrance + lettering near the S end
EE = find("Body", "E", -154.91, tol=0.05)
# ring a->b runs S -> N along u = -154.91 (outward E), s = v - 277.27
sg0, sg1 = EE.s_at_v(291.55), EE.s_at_v(296.35)
zg = EE.ground(sg0, sg1, w=0.8, fn=max) + 0.02
EE.holes.append((sg0, sg1, zg, zg + 2.45))
EE.nofloor.add((sg0, sg1, zg, zg + 2.45))
EE.mb.quad_w(sg0, sg1, zg, zg + 2.45, G_W, WHITE)          # white sectional overhead door
for k in range(1, 5):
    EE.db.quad_w(sg0, sg1, zg + 2.45 * k / 5 - 0.015, zg + 2.45 * k / 5 + 0.015, G_W + 0.01, METAL)
for k in range(6):                                                # window lights in the top panel
    x = sg0 + 0.25 + k * (sg1 - sg0 - 0.5) / 6
    EE.db.quad_w(x + 0.05, x + (sg1 - sg0 - 0.5) / 6 - 0.05, zg + 2.45 * 0.8 + 0.08, zg + 2.45 - 0.10, G_W + 0.02,
                 GLASS)
EE.mb.box(sg0, sg1, G_W, OFF + 0.9, zg - 0.4, zg, CONC, "FTLR")    # apron (also the reveal floor)
sd = EE.s_at_v(279.30)
zd = EE.ground(sd - 0.6, sd + 0.6, w=0.8, fn=max) + 0.03
# review defect 5 (pano EbdhVLvO h250): from the bottom up door, "4625" plaque, lamp, then the lettering (about 2.3 m
# long, letters about 0.2 m) between the basement and ground-floor window rows
door(EE, sd, 1.00, zd, 2.05)
landing(EE, sd - 0.75, sd + 0.75, zd, 1.0)
lamp(EE, sd, zd + 2.07)
SIGNS.append((EE, sd + 0.50, zd + 2.44, 2.30, 0.24, "UNIVERSITY SQUARE NO. 1\n^^DELIVERY ENTRANCE", OFF, BRICK))
SIGNS.append((EE, sd + 0.45, zd + 2.12, 0.42, 0.20, "4625", OFF, BRICK))
SIGNS.append(MAIN_SIGN)
DELIVERY = (EE.uv(sd, 1.5), zd)
GARAGE = (EE.uv((sg0 + sg1) / 2, 1.5), zg)

# ---------------------------------------------------------------- the special faces
LEG_END = {261.03: ["single", "single", "pair", "pair"],          # W leg: mirrored about the courtyard axis
           261.16: ["pair", "pair", "single", "single"]}          # E leg (W -> E)
for W in WALLS:
    k = (W.vol["name"], W.side, round(W.line, 2))
    if W.vol["kind"] == "body" and W.side == "S" and round(W.line, 2) in LEG_END:
        cols = columns(W.L, LEG_END[round(W.line, 2)])
        place_columns(W, cols, ROWS_UP)
        if round(W.line, 2) == 261.16:
            # grey steel service door in the base near the E corner (pano GXSruw2 heading 45)
            sd = W.L - 1.3
            zd = W.ground(sd - 0.6, sd + 0.6, w=0.6, fn=max) + 0.03
            door(W, sd, 1.00, zd, 2.15)
            landing(W, sd - 0.7, sd + 0.7, zd, 1.0)
        DONE.add(W.name)
    elif W.vol["kind"] == "body" and W.side in "EW" and abs(W.line - (-273.66 if W.side == "W" else -154.91)) < 0.05:
        cols = columns(W.L, ["single", "pair", "pair", "pair", "pair", "single"])
        # Craig St (W): 8 rows, the lowest (floor 2) ~3 m above the sidewalk with grilles under it, no ground-floor
        # windows (pano Yx7yemUx); N Neville St (E): 10 rows down the slope (pano EbdhVLvO)
        place_columns(W, cols, ROWS_UP if W.side == "W" else ROWS_ALL, no_ac_rows=(0,) if W.side == "W" else ())
        if W.side == "W":
            for sc, kd in cols:                   # grilles under the lowest row (semi-buried ground floor, Craig St)
                g = W.ground(sc - 0.5, sc + 0.5, w=0.6, fn=max)
                if g < ROWS_UP[0][0] - 1.0:
                    W.db.quad_w(sc - 0.35, sc + 0.35, max(g + 0.25, ROWS_UP[0][0] - 0.75), ROWS_UP[0][0] - 0.40,
                                OFF + 0.012, METAL)
        DONE.add(W.name)

# ---------------------------------------------------------------- podium (two storeys toward N Neville St)
POD_ROWS = [(6.05, 7.40), (8.45, 9.75)]
for W in WALLS:
    if W.vol["kind"] != "podium":
        continue
    cols = auto_columns(W, pitch=3.0, row=POD_ROWS[0])
    place_columns(W, cols, POD_ROWS, ac=False)
    DONE.add(W.name)

# ---------------------------------------------------------------- every other body / chase face
for W in WALLS:
    if W.name in DONE or W.vol["kind"] not in ("body",):
        continue
    if W.L < 3.0:
        continue
    cols = auto_columns(W, skip=getattr(W, "bal_skip", ()))
    rows = ([ROW_B, ROW_F1] if W.vol["kind"] == "body" else []) + ROWS_UP
    place_columns(W, cols, rows)

# ---------------------------------------------------------------- penthouses: steel doors onto the roof, louvres
for W in WALLS:
    if W.vol["kind"] != "roof":
        continue
    if W.vol["name"] in ("PH_W", "PH_E") and W.side == "S":
        sc = W.L / 2
        door(W, sc, 0.95, Z_ROOF + 0.02, 2.10)
    if W.vol["name"] in ("PH_W_Lift", "PH_E_Lift") and W.side in "NS":
        W.holes.append((0.3, W.L - 0.3, W.vol["top"] - 1.6, W.vol["top"] - 0.6))
        W.mb.quad_w(0.3, W.L - 0.3, W.vol["top"] - 1.6, W.vol["top"] - 0.6, G_W, METAL)
        for k in range(1, 8):
            z = W.vol["top"] - 1.6 + k * 0.125
            W.db.box(0.3, W.L - 0.3, G_W, G_W + 0.06, z - 0.02, z, METAL, "FT")

# ---------------------------------------------------------------- signs (flat panels; the runtime draws the text)
for i, (W, sc, z0, wd, ht, text, w0, sm_mat) in enumerate(SIGNS, 1):
    sm = MB()
    sm.box(sc - wd / 2, sc + wd / 2, w0, w0 + 0.02, z0, z0 + ht, sm_mat, "FTDLR")   # letters on the wall material
    ob = put(sm, f"SIGN_{i}", "SIGN_DETAIL", W.M, collide=False)
    ob["text"] = text

# ---------------------------------------------------------------- base-storey ledge (review defect 7)
# lidar: a 1 m strip of returns at z 11.1-11.2 just outside both legs' W faces; pano g5rL1jZ3 h22: a stone ledge where
# the brick sets back above the cast-stone base. A 0.10 m deep, 0.12 m tall cast-stone band at BASE_TOP on every court
# face, broken by the loggia stacks and the entrance surround. Detail only (no collision).
LZ0, LZ1, LD = BASE_TOP - 0.10, BASE_TOP + 0.02, 0.10
for W in WALLS:
    if not W.court:
        continue
    for a0, b0, bo, tp in W.segs:
        if bo > LZ0 - 0.5 or tp < LZ1 + 0.5:
            continue
        # convex corner: run past it to meet the return; concave corner: the N/S face runs to the other skin plane,
        # the E/W face starts in front of that ledge (no overlapping tops)
        def _end(sv, beyond):
            if not in_ring(*W.uv(beyond, -0.05), PLAN["M_Body"]):
                return OFF + LD if W.side in "NS" else OFF
            return -OFF if W.side in "NS" else -(OFF + LD)
        a = -_end(0.0, -0.3) if a0 < 1e-6 else a0
        b = W.L + _end(W.L, W.L + 0.3) if b0 > W.L - 1e-6 else b0
        cuts = [(x0, x1) for x0, x1 in W.ledge_skip]
        cuts += [(h[0], h[1]) for h in W.holes if h[2] < LZ1 and h[3] > LZ0]
        pieces = [(a, b)]
        for x0, x1 in cuts:
            nxt = []
            for p0, p1 in pieces:
                if x1 <= p0 or x0 >= p1:
                    nxt.append((p0, p1))
                    continue
                if x0 > p0:
                    nxt.append((p0, x0))
                if x1 < p1:
                    nxt.append((x1, p1))
            pieces = nxt
        for p0, p1 in pieces:
            if p1 - p0 > 0.05:
                W.db.box(p0, p1, OFF, OFF + LD, LZ0, LZ1, STONE, "FTDLR")

for W in WALLS:
    build_skin(W)
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)


# ================================================================== copings (world coords)
cp = MB()
for i, W in enumerate(WALLS):
    dz = 0.003 * (i % 2)
    M = W.M
    kind = W.vol["kind"]
    pw = {"body": 0.35, "fin": 0.0, "podium": 0.30}.get(kind, 0.20)
    h = 0.14
    for a, b, bo, tp in W.segs:
        if a < 1e-6:
            a = -(OFF + 0.05)
        if b > W.L - 1e-6:
            b = W.L + OFF + 0.05
        z = tp + 0.06 + dz
        ov = OFF + 0.05
        P = lambda s_, w_, z_: M @ V(s_, w_, z_)
        cm = CONC
        cp.face_xyz([P(a, -pw, z), P(b, -pw, z), P(b, ov, z), P(a, ov, z)], (0, 0, 1), cm)
        cp.face_xyz([P(a, ov, z - h), P(b, ov, z - h), P(b, ov, z), P(a, ov, z)], tuple(W.n), cm)
        cp.face_xyz([P(a, OFF, z - h), P(b, OFF, z - h), P(b, ov, z - h), P(a, ov, z - h)], (0, 0, -1), cm)
        if pw > 0:
            cp.face_xyz([P(a, -pw, tp), P(b, -pw, tp), P(b, -pw, z), P(a, -pw, z)], tuple(-W.n), cm)
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)


def gxyz(u, v, z):
    return Vector((*G(u, v), z))


def gbox(u0, u1, v0, v1, z0, z1, m, mb):
    P = [gxyz(u0, v0, 0), gxyz(u1, v0, 0), gxyz(u1, v1, 0), gxyz(u0, v1, 0)]
    q = lambda p, z: Vector((p.x, p.y, z))
    nu = Vector((_c, _s, 0))
    nv = Vector((-_s, _c, 0))
    mb.face_xyz([q(p, z1) for p in P], Vector((0, 0, 1)), m)
    mb.face_xyz([q(P[0], z0), q(P[1], z0), q(P[1], z1), q(P[0], z1)], -nv, m)
    mb.face_xyz([q(P[3], z0), q(P[2], z0), q(P[2], z1), q(P[3], z1)], nv, m)
    mb.face_xyz([q(P[0], z0), q(P[3], z0), q(P[3], z1), q(P[0], z1)], -nu, m)
    mb.face_xyz([q(P[1], z0), q(P[2], z0), q(P[2], z1), q(P[1], z1)], nu, m)


rt = MB()
# rooftop exhaust fans / vent stacks on the membrane (small, typical of the 1950s slab; Google 3D shows small bumps)
for u, v in ((-255.0, 287.5), (-225.0, 287.2), (-205.0, 287.2), (-175.0, 287.5), (-238.9, 300.0), (-189.6, 305.0),
             (-189.3, 272.0), (-238.9, 272.5), (-268.3, 287.5), (-160.3, 287.4), (-175.0, 322.0)):
    gbox(u - 0.30, u + 0.30, v - 0.30, v + 0.30, Z_ROOF, Z_ROOF + 0.65, METAL, rt)
# small vent caps every ~7 m along each wing (review defect 8, Google 3D: several dozen light caps on every roof)
FANS = [(-255.0, 287.5), (-225.0, 287.2), (-205.0, 287.2), (-175.0, 287.5), (-238.9, 300.0), (-189.6, 305.0),
        (-189.3, 272.0), (-238.9, 272.5), (-268.3, 287.5), (-160.3, 287.4), (-175.0, 322.0)]
PHB = [(min(p[0] for p in PLAN[n]), max(p[0] for p in PLAN[n]), min(p[1] for p in PLAN[n]), max(p[1] for p in PLAN[n]))
       for n in PLAN if n.startswith("M_PH_") or n.startswith("M_Vent_")]


def _line(p, q, step):
    L_ = math.hypot(q[0] - p[0], q[1] - p[1])
    n_ = max(1, int(L_ / step))
    return [(p[0] + (q[0] - p[0]) * (k + 0.5) / n_, p[1] + (q[1] - p[1]) * (k + 0.5) / n_) for k in range(n_)]


CAPS = []
for p, q, st in (((-262.0, 284.0), (-167.0, 284.0), 7.5), ((-262.0, 291.0), (-167.0, 291.0), 7.5),
                 ((-238.9, 263.0), (-238.9, 279.0), 6.5), ((-238.9, 296.0), (-238.9, 307.0), 6.5),
                 ((-189.6, 263.0), (-189.6, 279.0), 6.5), ((-189.6, 296.0), (-189.6, 314.0), 6.5),
                 ((-189.5, 321.5), (-164.5, 328.5), 6.5), ((-268.3, 279.0), (-268.3, 296.0), 6.0),
                 ((-160.3, 279.0), (-160.3, 296.0), 6.0)):
    for u, v in _line(p, q, st):
        if any(math.hypot(u - fu, v - fv) < 2.0 for fu, fv in FANS):
            continue
        if any(u0 - 1.0 < u < u1 + 1.0 and v0 - 1.0 < v < v1 + 1.0 for u0, u1, v0, v1 in PHB):
            continue
        if not all(in_ring(u + du_, v + dv_, PLAN["M_Body"]) for du_, dv_ in ((1, 1), (1, -1), (-1, 1), (-1, -1))):
            continue
        CAPS.append((u, v))
for u, v in CAPS:
    gbox(u - 0.175, u + 0.175, v - 0.175, v + 0.175, Z_ROOF, Z_ROOF + 0.40, METAL, rt)
print("ROOF_CAPS", len(CAPS))
# roof hatch lids on the massing vents
for nm in ("M_Vent_Arm", "M_Vent_SLegW", "M_Vent_Mid"):
    r = PLAN[nm]
    us = [p[0] for p in r]
    vs = [p[1] for p in r]
    zt = ztop(nm)
    gbox(min(us) - 0.05, max(us) + 0.05, min(vs) - 0.05, max(vs) + 0.05, zt, zt + 0.06, METAL, rt)
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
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
for W in WALLS:
    print("FACE", W.name, round(W.line, 2), "L", round(W.L, 2), "zg", round(W.zg, 2), "court", W.court,
          "holes", len(W.holes), [(round(a, 2), round(b, 2), round(bo, 2), round(tp, 2)) for a, b, bo, tp in W.segs])
print("MAIN_ENTRANCE uv", [round(c, 2) for c in MAIN_ENTRANCE[0]], "xy", [round(c, 2) for c in G(*MAIN_ENTRANCE[0])],
      "sill", round(MAIN_ENTRANCE[1], 2))
print("ENTRANCE_4615 uv", [round(c, 2) for c in ENTRANCE_4615[0]], "xy", [round(c, 2) for c in G(*ENTRANCE_4615[0])],
      "sill", round(ENTRANCE_4615[1], 2))
print("DELIVERY uv", [round(c, 2) for c in DELIVERY[0]], "xy", [round(c, 2) for c in G(*DELIVERY[0])],
      "sill", round(DELIVERY[1], 2))
print("GARAGE uv", [round(c, 2) for c in GARAGE[0]], "xy", [round(c, 2) for c in G(*GARAGE[0])], "z", round(GARAGE[1], 2))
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
g = {"REF_JSON": HERE + "ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
