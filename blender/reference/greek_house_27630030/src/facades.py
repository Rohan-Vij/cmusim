# Pi Kappa Alpha house (Greek Quad, 1063 Morewood Ave; OSM way/27630030) facades, roof trim and annex details.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630030.blend \
#       --python blender/reference/greek_house_27630030/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630030_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630030, 3. box UVs, 4. lidar check, save.
#
# The house is many boxes (two blocks, four shed-roofed bays, seven stacks, four annexes), so the walls are not listed by
# hand: every vertical face of every massing volume is clipped against the others (a face point is hidden up to the top
# of whatever volume stands just outside it; every volume rises from grade, so the exposed part of a face is one z band
# per s). Each exposed band gets a brick skin OFF proud of the massing with recessed openings, so the massing stays the
# shadow / collider source and the roof fit is unchanged. Faces seen in Street View get hand-placed openings
# (OVERRIDES); faces hidden by trees in every view get the house's window rhythm (auto_windows).
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2020, Morewood Pl: pano OhRXdmUfwUvs-62eksysCQ (40.4453936, -79.9412828; grid u 309.9, v 183.1),
#     headings 225 / 280 / 330: the whole E face. Pano aM9DpOhFM-WdbtcvxSn-DQ (40.4452364, -79.9413898; u 308.7,
#     v 163.5), headings 245 / 320: the SE plant room and the timber lean-to. Pano vvV_xwDujdsgtO6XdGG33g
#     (40.445637, -79.9411806; u 307.1, v 211.4), headings 230 / 255: the NE annex, the timber shed N of it, the N face.
#   Google Maps 3D obliques from the S, SW, W and N (trees hide most of the S, W and N faces): the shed bays' top storey
#     is a recessed porch under the high eave, screened with horizontal slats (light on the NW bay, dark on the S bay).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -23.6 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630030", "GREEK_HOUSE_27630030"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
Z_ROOF_S, Z_ROOF_N = MS["Z_ROOF_S"], MS["Z_ROOF_N"]

OFF, G_W = 0.10, 0.02           # skin plane / glass plane, w outward of the massing wall (0.08 reveal)
SILL_UP = 0.005
BRICK, GLASS, BRONZE, WHITE = "MAT_BrickRed", "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhitePanel"
METAL, CONC, MROOF = "MAT_MetalPanel", "MAT_Concrete", "MAT_MetalRoof"
FRAME = BRONZE                  # dark bronze window frames (E face slots, Street View)

# ---- storeys (S block grade 19.4-19.7, floors ~19.6 / 22.6 / 25.6, roof 28.57; N block one split level higher) ----
ROWS_S = [(20.45, 21.65), (23.45, 24.65), (26.45, 27.65)]
ROWS_N = [(z0 + 0.95, z1 + 0.95) for z0, z1 in ROWS_S]
ROW_LOW_N = (19.05, 19.95)      # lower-level lights where the Quad lawn drops below 19 (NW wing W side)

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # dark bronze frames, louvres, porch backs (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # window AC units, light porch slats, skylights (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # precast bands, sills, stack caps, board-formed wall (shared)
mat(METAL, (0.55, 0.56, 0.57), 0.45, 0.6)                 # grey steel doors, coping, vents, hoods (shared)
assert all(n in bpy.data.materials for n in (BRICK, MROOF, "MAT_RoofMembrane"))   # from massing.py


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
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def quad_w(s, a, b, za0, zb0, za1, zb1, w, m):
        """wall-plane quad at w from s=a to s=b, bottom za0 -> zb0, top za1 -> zb1 (linear)"""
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

    def cyl_w(s, sc, zc, r, w0, w1, m, n=10, cap=True):
        """horizontal n-gon cylinder along w (wall exhaust hood), centre (sc, zc)"""
        P = [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            s.face([(a[0], w0, a[1]), (b[0], w0, b[1]), (b[0], w1, b[1]), (a[0], w1, a[1])],
                   ((a[0] + b[0]) / 2 - sc, 0, (a[1] + b[1]) / 2 - zc), m)
        if cap:
            s.face([(p[0], w1, p[1]) for p in P], (0, 1, 0), m)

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


# ================================================================== massing volumes (grid G)
def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


VOLS = [dict(name="Body_S", ring=MS["SB"], plane=(0.0, 0.0, Z_ROOF_S), kind="flat", rows=ROWS_S),
        dict(name="Body_N", ring=MS["NB"], plane=(0.0, 0.0, Z_ROOF_N), kind="flat", rows=ROWS_N)]
for nm, u0, u1, v0, v1, pl in MS["SHEDS"]:
    VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), plane=pl, kind="shed",
                     rows=ROWS_S if nm in ("M_Shed_S", "M_Shed_C") else ROWS_N,
                     roof=Z_ROOF_S if nm in ("M_Shed_S", "M_Shed_C") else Z_ROOF_N))
for nm, u0, u1, v0, v1, z1 in MS["STACKS"]:
    VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), plane=(0.0, 0.0, z1), kind="stack", rows=()))
for nm, u0, u1, v0, v1, pl, _rm in MS["ANNEXES"]:
    VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), plane=pl,
                     kind="flat" if pl[0] == 0 and pl[1] == 0 else "shed", rows=()))


def ztop(vol, u, v):
    a, b, c = vol["plane"]
    return a * u + b * v + c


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
        if best is None or ztop(vol, u, v) > ztop(best, u, v):
            best = vol
    return best


class Wall:
    """One vertical face of a massing volume, between grid points a and b; outward = right of a->b."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        s.a, s.b = ring[k], ring[(k + 1) % len(ring)]
        (ua, va), (ub, vb) = s.a, s.b
        s.along_u = abs(ub - ua) > abs(vb - va)
        du, dv = ub - ua, vb - va
        L = math.hypot(du, dv)
        s.du, s.dv = du / L, dv / L
        s.nu, s.nv = s.dv, -s.du                       # outward (right) normal in G
        s.side = "E" if s.nu > 0.5 else "W" if s.nu < -0.5 else "N" if s.nv > 0.5 else "S"
        s.line = va if s.along_u else ua
        s.name = f"{vol['name']}_{s.side}{k}"
        s.p0 = Vector((*G(*s.a), 0.0))
        s.p1 = Vector((*G(*s.b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()   # skin (collides), non-colliding window / trim detail
        s.holes = []
        s.zg = min(gz_uv(*s.uv(s.L * f, 1.0)) for f in (0, 0.25, 0.5, 0.75, 1.0)) - 0.30
        s.segs = s._segments()

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_at(s, q):
        """s of a grid coordinate along the wall (u for walls along u, v for walls along v)"""
        (ua, va), (ub, vb) = s.a, s.b
        if s.along_u:
            return (q - ua) / (ub - ua) * s.L
        return (q - va) / (vb - va) * s.L

    def xy(s, sv, w=0.0):
        return G(*s.uv(sv, w))

    def ground(s, s0=0.0, s1=None, w=1.0, fn=min):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 1.0) + 1)
        return fn(gz(*s.xy(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))

    def top_at(s, sv):
        return ztop(s.vol, *s.uv(sv, -0.05))

    def _segments(s):
        """exposed bands [(sa, sb, bottom(sa), bottom(sb), top(sa), top(sb))] along the face"""
        cuts = {0.0, s.L}
        for vol in VOLS:
            if vol is s.vol:
                continue
            for (u, v) in vol["ring"]:
                q = u if s.along_u else v
                sq = s.s_at(q)
                if 0 < sq < s.L:
                    cuts.add(sq)
        cuts = sorted(cuts)
        out = []
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-4:
                continue
            cv = cover_at(*s.uv((a + b) / 2, 0.05), s.vol)

            def bot(sv, cv=cv):
                return max(s.zg, ztop(cv, *s.uv(sv, 0.05))) if cv is not None else s.zg
            ba, bb, ta, tb = bot(a), bot(b), s.top_at(a), s.top_at(b)
            ha, hb = ta - ba, tb - bb
            if ha < 0.02 and hb < 0.02:
                continue
            if ha < 0 or hb < 0:                     # the band closes inside the interval: keep the open part
                f = ha / (ha - hb)
                sx = a + (b - a) * f
                if ha < 0:
                    a, ba, ta = sx, bot(sx), s.top_at(sx)
                else:
                    b, bb, tb = sx, bot(sx), s.top_at(sx)
            out.append([a, b, ba, bb, ta, tb])
        # merge contiguous segments with the same flat bottom
        merged = []
        for sg in out:
            if merged and abs(merged[-1][1] - sg[0]) < 1e-6 and abs(merged[-1][3] - sg[2]) < 1e-4:
                p = merged[-1]
                p[1], p[3], p[5] = sg[1], sg[3], sg[5]
                continue
            merged.append(sg)
        return merged

    def band(s, sv):
        """(bottom, top) of the exposed band at s, or None"""
        for a, b, ba, bb, ta, tb in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                f = (sv - a) / (b - a)
                return ba + (bb - ba) * f, ta + (tb - ta) * f
        return None

    def fits(s, a, b, z0, z1, below=0.25, above=0.35):
        """the opening [a, b] x [z0, z1] lies inside the exposed band with brick margins"""
        n = max(2, int((b - a) / 0.3) + 1)
        for k in range(n):
            bd = s.band(a + (b - a) * k / (n - 1))
            if bd is None or bd[0] > z0 - below or bd[1] < z1 + above:
                return False
        return True


# ------------------------------------------------------------------ skin with holes over the exposed bands
def build_skin(W, m=BRICK, m_of=None):
    """skin at w = OFF over every exposed band, extended OFF past both face ends (at a convex corner it closes the
    corner; at a concave one the extension sits behind the neighbour's skin), holes with reveals back to G_W"""
    segs = [list(sg) for sg in W.segs]
    if not segs:
        return
    if abs(segs[0][0]) < 1e-6:
        segs[0][0] = -OFF
    if abs(segs[-1][1] - W.L) < 1e-6:
        segs[-1][1] = W.L + OFF
    H = W.holes
    for a0, b0, ba, bb, ta, tb in segs:
        sa0, sb0 = max(a0, 0.0), min(b0, W.L)

        def lin(z0, z1, sv, sa0=sa0, sb0=sb0):
            if sb0 - sa0 < 1e-9:
                return z0
            f = min(max((sv - sa0) / (sb0 - sa0), 0.0), 1.0)
            return z0 + (z1 - z0) * f
        cuts = sorted({a0, b0} | {h[0] for h in H if a0 < h[0] < b0} | {h[1] for h in H if a0 < h[1] < b0})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-5:
                continue
            mid = (a + b) / 2
            mm = m_of(mid) if m_of else m
            hs = sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2])
            za, zb = lin(ba, bb, a), lin(ba, bb, b)
            for h in hs:
                W.mb.quad_w(a, b, za, zb, h[2], h[2], OFF, mm)
                za = zb = h[3]
            W.mb.quad_w(a, b, za, zb, lin(ta, tb, a), lin(ta, tb, b), OFF, mm)
    for (a, b, za, zb) in H:
        mm = m_of((a + b) / 2) if m_of else m
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, ac=False, sill=CONC):
    """punched aluminium two-pane horizontal slider: hole, dark glass, frame + meeting stile, sill, optional AC unit"""
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, d = 0.05, 0.05
    W.db.box(a, b, G_W, G_W + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, G_W, G_W + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, G_W, G_W + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, G_W, G_W + d, za, zh, FRAME, "FL")
    W.db.box(sc - 0.03, sc + 0.03, G_W, G_W + d + 0.01, za + fw, zh - fw, FRAME, "FLR")     # meeting stile
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.06, za + SILL_UP, sill, "FTLR")
    if ac:                                     # through-window AC unit in one pane, ~0.3 m proud
        a0 = a + 0.08 if int(sc * 10) % 2 else b - 0.66
        W.db.box(a0, a0 + 0.58, G_W, OFF + 0.30, za, za + 0.40, WHITE, "FTDLR")
        for k in range(4):
            z = za + 0.08 + k * 0.08
            W.db.box(a0 + 0.04, a0 + 0.54, OFF + 0.30, OFF + 0.315, z, z + 0.03, METAL, "FTD")


def slot(W, sc, z0, z1, width=0.55, mull=(), ac_at=()):
    """narrow full-height window slot (Street View, E face): dark glass in a dark bronze frame with transoms at the
    floor lines; optional AC units in some panes"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.mb.rect_w(a, b, z0, z1, G_W, 1, GLASS)
    for x0, x1 in ((a, a + 0.06), (b - 0.06, b)):
        W.db.box(x0, x1, G_W, G_W + 0.05, z0, z1, FRAME, "FLR")
    for z in sorted({z0, z1 - 0.06} | set(mull)):
        W.db.box(a, b, G_W, G_W + 0.05, z, z + 0.06, FRAME, "FTD")
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, z0 - 0.06, z0 + SILL_UP, CONC, "FTLR")
    for z in ac_at:
        W.db.box(a + 0.02, b - 0.02, G_W, OFF + 0.32, z, z + 0.42, WHITE, "FTDLR")


def louvre(W, sc, width, za, zh, m=BRONZE, hole=True):
    """recessed dark louvre with horizontal blades"""
    a, b = sc - width / 2, sc + width / 2
    if hole:
        W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, m)
    n = max(2, int((zh - za) / 0.09))
    for k in range(1, n):
        z = za + (zh - za) * k / n
        W.db.box(a + 0.03, b - 0.03, G_W, G_W + 0.05, z - 0.015, z + 0.015, m, "FTD")


def steel_door(W, sc, width=0.95, height=2.15, double=False, leaf=METAL, frame=BRONZE, z0=None):
    """flush steel service door (grey, Street View) in a dark frame, with a pull"""
    a, b = sc - width / 2, sc + width / 2
    zs = (W.ground(a, b, w=0.8, fn=min) + 0.05) if z0 is None else z0
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    fw = 0.06
    W.db.box(a, b, G_W, G_W + 0.05, zt - fw, zt, frame, "FD")
    for x0, x1 in ((a, a + fw), (b - fw, b)):
        W.db.box(x0, x1, G_W, G_W + 0.05, zs, zt, frame, "FLR")
    if double:
        W.db.box(sc - 0.015, sc + 0.015, G_W, G_W + 0.03, zs, zt - fw, frame, "FLR")
    for x in ((sc - 0.14, sc + 0.10) if double else (b - 0.20,)):
        W.db.box(x, x + 0.04, G_W, G_W + 0.08, zs + 0.95, zs + 1.15, METAL, "FTDLR")
    return zs, zt


def glazed_door(W, sc, width, zs, height):
    """aluminium-framed glazed double door"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, GLASS)
    fw, d = 0.07, 0.06
    W.db.box(a, b, G_W, G_W + d, zt - fw, zt, FRAME, "FD")
    W.db.box(a, b, G_W, G_W + d, zs, zs + 0.20, FRAME, "FT")
    for x0, x1 in ((a, a + fw), (sc - fw / 2, sc + fw / 2), (b - fw, b)):
        W.db.box(x0, x1, G_W, G_W + d, zs, zt, FRAME, "FLR")
    for x in (sc - 0.12, sc + 0.08):
        W.db.box(x, x + 0.04, G_W + d, G_W + d + 0.06, zs + 0.9, zs + 1.2, METAL, "FTDLR")


def lamp(W, sc, z):
    """small wall-pack light over a door"""
    W.db.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.16, z, z + 0.24, BRONZE, "FTDLR")
    W.db.box(sc - 0.07, sc + 0.07, OFF + 0.04, OFF + 0.165, z + 0.03, z + 0.13, WHITE, "F")


def porch(W, a, b, z0, z1, slat_m):
    """recessed top-storey porch under a shed bay's high eave (Google 3D): dark opening with a screen of horizontal
    slats across it and a light slab edge at its floor"""
    W.holes.append((a, b, z0, z1))
    W.mb.rect_w(a, b, z0, z1, G_W, 1, BRONZE)
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.12, z0 - 0.22, z0 + SILL_UP, CONC, "FTDLR")   # slab edge
    n = int((z1 - z0 - 0.15) / 0.16)
    for k in range(n):
        z = z0 + 0.15 + k * 0.16
        W.db.box(a + 0.02, b - 0.02, G_W + 0.04, G_W + 0.08, z, z + 0.09, slat_m, "FTD")
    for x in (a + 0.02, (a + b) / 2 - 0.04, b - 0.10):                                     # screen posts
        W.db.box(x, x + 0.08, G_W + 0.08, G_W + 0.14, z0, z1, slat_m, "FLR")


# ------------------------------------------------------------------ generic window rhythm for faces no view reached
def auto_windows(W, rows, spacing=3.0, width=1.20, margin=0.60, ac_every=3, skip=()):
    for ri, row in enumerate(rows):
        run, runs = None, []
        n = max(2, int(W.L / 0.25) + 1)
        for k in range(n):
            sv = W.L * k / (n - 1)
            ok = W.fits(sv - 0.01, sv + 0.01, *row) and not any(x0 <= sv <= x1 for x0, x1 in skip)
            if ok and run is None:
                run = sv
            if (not ok or k == n - 1) and run is not None:
                runs.append((run, sv if ok else W.L * (k - 1) / (n - 1)))
                run = None
        for A, B in runs:
            span = B - A - 2 * margin - width
            if span < -1e-6:
                continue
            cnt = int(span / spacing + 1e-6) + 1
            step = span / (cnt - 1) if cnt > 1 else 0
            for j in range(cnt):
                sc = A + margin + width / 2 + (j * step if cnt > 1 else span / 2)
                if not W.fits(sc - width / 2, sc + width / 2, *row):
                    continue
                if W.ground(sc - width / 2 - 0.2, sc + width / 2 + 0.2, w=0.6, fn=max) > row[0] - 0.30:
                    continue                   # review fix: no half-buried windows where the lawn rises along a face
                if any(h[0] - 0.45 < sc + width / 2 and h[1] + 0.45 > sc - width / 2 and h[2] < row[1] + 0.3
                       and h[3] > row[0] - 0.3 for h in W.holes):
                    continue                   # clear of hand-placed doors / porches
                window(W, sc, width, row, ac=((ri * 7 + j * 3 + W.k) % ac_every == 0))


# ================================================================== build every face
WALLS = []
for vol in VOLS:
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.segs:
            WALLS.append(W)
BY = {}
for W in WALLS:
    BY.setdefault((W.vol["name"], W.side, round(W.line, 2)), W)


def wall(vname, side, line):
    return BY[(vname, side, round(line, 2))]


def u_s(W, q):
    return W.s_at(q)


DONE = set()

# ---------------------------------------------------------------- E face, S block (Morewood Pl; pano 1, heading 225)
# Mostly blank brick: two flush steel doors at grade with a big galvanised exhaust hood between them, a wall pack over
# each door, a small square window high near the S end (over the lean-to) and one at second-floor level by the N door.
W = wall("Body_S", "E", 304.95)                # v 162.85 -> 172.60 (outward E)
# review fix 1: a full-height brick pier (massing M_Pier_E, v 169.2-170.5) between the two doors; one 0.9 m leaf each
# side of it, the exhaust hood on the pier's face
for vc in (168.50, 171.20):
    zs, zt = steel_door(W, W.s_at(vc), width=0.90)
    lamp(W, W.s_at(vc), zt + 0.35)
window(W, W.s_at(164.40), 0.80, (26.55, 27.55))
window(W, W.s_at(171.60), 0.70, (23.75, 24.45))
build_skin(W)
DONE.add(W.name)
SIGN_AT = (W, W.s_at(171.90), zs)              # review fix 7: "1065" address plate beside the N door
W = wall("Pier_E", "E", 305.35)                # v 169.2 -> 170.5: galvanised exhaust hood on the pier's face
sh = W.s_at(169.85)
W.db.cyl_w(sh, 21.25, 0.38, OFF, OFF + 0.45, METAL, n=12)
W.db.box(sh - 0.45, sh + 0.45, OFF, OFF + 0.04, 20.80, 21.70, METAL, "FTDLR")
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- E face, NE wing (pano 1, headings 280 / 330)
# S of the stack: blank. N of it: a light precast band with a horizontal ribbon window under it at the third-floor
# level; plain brick below it (review fix 3: the steel door is in the corner on the N block's E face, below).
W = wall("Body_S", "E", 304.10)                # v 172.60 -> 183.40
rb =(W.s_at(181.15), W.s_at(183.20))
W.holes.append((rb[0], rb[1], 25.10, 25.55))
W.mb.rect_w(rb[0], rb[1], 25.10, 25.55, G_W, 1, GLASS)
for x in (rb[0], (rb[0] + rb[1]) / 2 - 0.03, rb[1] - 0.06):
    W.db.box(x, x + 0.06, G_W, G_W + 0.05, 25.10, 25.55, FRAME, "FLR")
W.db.box(rb[0], rb[1], G_W, G_W + 0.05, 25.10, 25.15, FRAME, "FT")
W.db.box(rb[0], rb[1], G_W, G_W + 0.05, 25.50, 25.55, FRAME, "FD")
build_skin(W)
W.mb.box(W.s_at(180.90), W.s_at(183.40) + OFF, OFF, OFF + 0.05, 25.65, 26.25, CONC, "FTDLR")   # precast band
DONE.add(W.name)

# ---------------------------------------------------------------- stair stack E2 on the NE wing (pano 1, heading 225)
# Two narrow full-height glazed slots from the second floor to near the top; a red clay flue pot on top.
W = wall("Stack_E2", "E", 305.00)              # v 176.8 -> 180.9
slot(W, W.s_at(177.75), 23.20, 28.80, mull=(24.70, 26.20, 27.60))
slot(W, W.s_at(179.95), 23.20, 28.80, mull=(24.70, 26.20, 27.60))
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- E face, N block (pano 1, headings 280 / 330)
# Two narrow full-height slots (bronze frames, window AC units in some panes, one projecting box pane), then the
# stack and the NE bay; over the annexes one window per upper floor near the N end.
W = wall("Body_N", "E", 301.25)                # v 183.40 -> 205.15
# review fix 3 (Street View heading 290): steel door with its wall pack in the re-entrant corner N of the NE wing; the
# first slot starts above the wall pack
zs, zt = steel_door(W, W.s_at(184.07), width=0.90)
lamp(W, W.s_at(184.02), zt + 0.25)
z0s = max(21.00, zt + 0.75)
slot(W, W.s_at(184.55), z0s, 29.05, mull=tuple(z for z in (22.40, 23.95, 25.40, 26.95, 28.40) if z > z0s + 0.3),
     ac_at=(24.05, 27.05))
slot(W, W.s_at(186.45), 21.00, 29.05, mull=(22.40, 23.95, 25.40, 26.95, 28.40), ac_at=(22.50,))
sb_ = W.s_at(186.45)
W.db.box(sb_ - 0.40, sb_ + 0.40, OFF, OFF + 0.35, 25.45, 26.85, FRAME, "FTDLR")                 # projecting box pane
W.db.box(sb_ - 0.34, sb_ + 0.34, OFF + 0.35, OFF + 0.36, 25.52, 26.78, GLASS, "F")
for row in ROWS_N[1:]:
    if W.fits(W.s_at(202.0), W.s_at(203.2), *row):
        window(W, W.s_at(202.6), 1.20, row, ac=row is ROWS_N[2])
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- NE bay, E face (pano 1, heading 330)
# Over the E annex: a row of windows, a light precast slab band, two windows (one AC), then the recessed porch under
# the high eave.
W = wall("Shed_NE", "E", 302.60)               # v 192.5 -> 200.1
for vc, ac in ((194.40, False), (198.20, True)):
    window(W, W.s_at(vc), 1.20, (24.55, 25.55))
    window(W, W.s_at(vc), 1.20, ROWS_N[2], ac=ac)
porch(W, W.s_at(192.95), W.s_at(199.65), 29.85, 31.85, BRONZE)       # dark recess in the pano
build_skin(W)
W.mb.box(W.s_at(192.5) - OFF, W.s_at(200.1) + OFF, OFF, OFF + 0.30, 25.95, 26.45, CONC, "FTDLR")   # slab band
DONE.add(W.name)

# ---------------------------------------------------------------- E annex: board-formed concrete E face (heading 330)
W = wall("Annex_E", "E", 304.95)
build_skin(W, m=CONC)
for k in range(1, 6):                                                                   # board-form lift joints
    z = W.zg + 0.3 + k * 0.60
    if z < 23.9:
        W.db.box(-OFF, W.L + OFF, OFF, OFF + 0.012, z, z + 0.02, CONC, "FTD")
DONE.add(W.name)

# ---------------------------------------------------------------- NE annex (pano 3, headings 230 / 255)
W = wall("Annex_NE", "E", 303.65)              # steel door on the E face, near its S end
zs, zt = steel_door(W, W.s_at(201.35))
build_skin(W)
DONE.add(W.name)
W = wall("Annex_NE", "N", 205.30)              # dark louvre high on the N face, over the timber shed roof
louvre(W, W.s_at(302.90), 0.80, 23.45, 24.05)
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- SE plant room (pano 2, heading 245)
W = wall("Annex_S", "E", 305.00)               # v 159.95 -> 162.85: two dark louvres high, a white exhaust grille
louvre(W, W.s_at(160.55), 0.55, 22.35, 22.75)
louvre(W, W.s_at(161.85), 0.95, 22.10, 22.80)
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- SE lean-to: red-stained board shed (pano 2, h 320)
# Vertical boards (modelled in brick red with batten relief), standing-seam metal roof falling E (massing top).
# Review fix 2 (Street View heading 225): one light-grey steel leaf centred on the E face; the N face is blank boards.
W = wall("Annex_SE", "E", 307.00)
zs, zt = steel_door(W, W.s_at(165.65), width=1.00, height=2.10,
                    z0=W.ground(W.s_at(165.15), W.s_at(166.15), w=0.8, fn=max) + 0.03)
build_skin(W)
DONE.add(W.name)
for W in WALLS:
    if W.vol["name"] == "Annex_SE":
        if W.name not in DONE:
            build_skin(W)
            DONE.add(W.name)
        x = 0.15
        while x < W.L - 0.05:
            if not any(h[0] - 0.03 <= x <= h[1] + 0.03 for h in W.holes):
                bd = W.band(x)
                if bd:
                    W.db.box(x - 0.025, x + 0.025, OFF, OFF + 0.03, bd[0] + 0.3, bd[1] - 0.12, BRICK, "FLR")
            x += 0.30

# ---------------------------------------------------------------- shed bays: porch under the high eave
HIGH = {"Shed_S": ("S", 161.35, BRONZE), "Shed_C": ("W", 292.85, BRONZE), "Shed_NW": ("S", 193.90, WHITE)}
for vn, (side, line, slat) in HIGH.items():
    W = wall(vn, side, line)
    vol = W.vol
    zt = min(W.top_at(0.0), W.top_at(W.L))
    p0 = vol["roof"] + 0.35
    p1 = zt - 0.35
    # porch spans the part of the face that stands clear above the block roof
    xs = [sv for sv in [W.L * k / 40 for k in range(41)] if W.fits(sv - 0.01, sv + 0.01, p0, p1, 0.2, 0.2)]
    if xs:
        porch(W, xs[0] + 0.40, xs[-1] - 0.40, p0, p1, slat)
    if vn == "Shed_S":
        # entrance under the flat S canopy (lidar slab at 23.18; Street View cannot reach it): glazed double door
        zs = W.ground(W.s_at(295.4), W.s_at(297.4), w=1.5, fn=min) + 0.10
        if W.fits(W.s_at(295.6), W.s_at(297.2), zs, zs + 2.3, 0.0, 0.3):
            glazed_door(W, W.s_at(296.4), 1.80, zs, 2.30)
    auto_windows(W, vol["rows"], spacing=2.6)
    DONE.add(W.name)
    build_skin(W)

# ---------------------------------------------------------------- N block N face (pano 3, heading 255; tree-screened)
# Mostly blank brick: a narrow full-height slot near the NE corner and two windows per floor.
W = wall("Body_N", "N", 205.15)                # u 301.25 -> 291.25 (outward N)
slot(W, W.s_at(300.15), 21.40, 29.00, mull=(22.90, 24.40, 25.90, 27.40), ac_at=(25.95,))
for uc in (297.10, 293.40):
    for ri, row in enumerate(ROWS_N):
        window(W, W.s_at(uc), 1.20, row, ac=(ri == 1 and uc > 295) or (ri == 2 and uc < 295))
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- the two stacks on the S block's W part
# Google 3D from the SW: two narrow full-height glazed slots on the S stack's S face (a stair); the N stack mirrors it
# into the courtyard.
for nm, side, line in (("Stack_S", "S", 161.95), ("Stack_N", "N", 173.45)):
    W = wall(nm, side, line)
    for uc in (287.75, 289.65):
        slot(W, W.s_at(uc), 20.90, 28.70, mull=(22.25, 23.75, 25.25, 26.75))
    build_skin(W)
    DONE.add(W.name)

# ---------------------------------------------------------------- N block S face into the courtyard: entrance
W = wall("Body_N", "S", 185.10)                # u 291.25 -> 295.30 (outward S, toward the W courtyard)
# review fix 4: sill on the highest grade in front of the door (was the lowest, leaving the W leaf 0.44 m below
# grade), with a concrete landing down to the courtyard
_a, _b = W.s_at(292.40), W.s_at(294.20)
zs = max(W.ground(_a - 0.2, _b + 0.2, w=ww, fn=max) for ww in (0.0, 0.3, 0.8, 1.3)) + 0.05
glazed_door(W, W.s_at(293.30), 1.80, zs, 2.30)
W.mb.box(_a - 0.30, _b + 0.30, OFF, OFF + 1.20, W.ground(_a - 0.3, _b + 0.3, w=1.4, fn=min) - 0.30, zs, CONC, "FTLR")
auto_windows(W, ROWS_N)
build_skin(W)
DONE.add(W.name)

# ---------------------------------------------------------------- every other face: window rhythm / blank
for W in WALLS:
    if W.name in DONE:
        continue
    vn, kind = W.vol["name"], W.vol["kind"]
    if kind in ("flat", "shed") and W.vol["rows"]:
        rows = list(W.vol["rows"])
        if vn == "Body_N" and W.zg + 0.30 < 19.0:
            rows = [ROW_LOW_N] + rows
        if W.side == "E":
            rows = []                          # E faces are all hand-placed (Street View) or annex-covered
        auto_windows(W, rows, spacing=3.0 if kind == "flat" else 2.6)
    build_skin(W)
    DONE.add(W.name)

for W in WALLS:
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)

# ---------------------------------------------------------------- review fix 7: "1065" address plate (Street View,
# heading 290), the only readable lettering on the building. A flat SIGN_ panel: the runtime draws the wording with
# real font glyphs (src/render/text.ts); no modelled letters.
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)            # dark plaque (shared with alumni_house SIGN_2; sign node only)
_W, _sc, _zd = SIGN_AT
sg = MB()
sg.box(_sc - 0.17, _sc + 0.17, OFF, OFF + 0.02, _zd + 1.50, _zd + 1.70, "MAT_SignPanel")
ob = put(sg, "SIGN_1", "SIGN_DETAIL", _W.M, collide=False)
ob["text"] = "1065"


# ================================================================== coping caps / shed fascias (world coords)
def gxyz(u, v, z):
    return Vector((*G(u, v), z))


cp = MB()
for i, W in enumerate(WALLS):
    kind = W.vol["kind"]
    if kind == "stack":
        continue
    dz = 0.004 * (i % 2)
    M = W.M
    for j, (a, b, ba, bb, ta, tb) in enumerate(W.segs):
        if a < 1e-6:
            a = -(OFF + 0.06)
        if b > W.L - 1e-6:
            b = W.L + OFF + 0.06
        za, zb = W.top_at(max(a, 0)), W.top_at(min(b, W.L))
        if kind == "flat":
            pw, h, ov = 0.30, 0.16, OFF + 0.04
            za, zb = za + 0.10 + dz, zb + 0.10 + dz
        else:                                      # shed / lean-to: metal fascia following the roof edge
            pw, h, ov = 0.15, 0.24, OFF + 0.06
            za, zb = za + 0.04 + dz, zb + 0.04 + dz
        P = lambda s_, w_, z_: M @ V(s_, w_, z_)
        cp.face_xyz([P(a, -pw, za), P(b, -pw, zb), P(b, ov, zb), P(a, ov, za)], (0, 0, 1), METAL)
        cp.face_xyz([P(a, ov, za - h), P(b, ov, zb - h), P(b, ov, zb), P(a, ov, za)], tuple(W.n), METAL)
        cp.face_xyz([P(a, OFF, za - h), P(b, OFF, zb - h), P(b, ov, zb - h), P(a, ov, za - h)], (0, 0, -1), METAL)
        cp.face_xyz([P(a, -pw, za - 0.05), P(b, -pw, zb - 0.05), P(b, -pw, zb), P(a, -pw, za)], tuple(-W.n), METAL)
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)


# ================================================================== roof trim (world coords)
def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}
    def q(p, z): return Vector((p.x, p.y, z))
    nu = Vector((MS["_c"], MS["_s"], 0))
    nv = Vector((-MS["_s"], MS["_c"], 0))
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -nv, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], nv, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -nu, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], nu, m)


rt = MB()
# precast caps on the brick stacks (1 cm over the massing top, 5 cm proud of the skins)
for nm, u0, u1, v0, v1, z1 in MS["STACKS"]:
    gbox(u0 - OFF - 0.05, u1 + OFF + 0.05, v0 - OFF - 0.05, v1 + OFF + 0.05, z1 - 0.12, z1 + 0.01, CONC, rt)
# red clay flue pot on the E2 stack (pano 1, heading 280)
gbox(304.05, 304.45, 178.65, 179.05, 29.51, 30.05, BRICK, rt, "SNEWT")
# roof hatch, vents and small skylights (light boxes in the Google top-down)
gbox(297.20, 298.10, 168.30, 169.20, Z_ROOF_S, Z_ROOF_S + 0.40, METAL, rt)
gbox(288.40, 288.90, 166.20, 166.70, Z_ROOF_S, Z_ROOF_S + 0.45, METAL, rt, "SNEWT")
gbox(301.20, 302.10, 178.40, 179.30, Z_ROOF_S, Z_ROOF_S + 0.30, WHITE, rt, "SNEWT")
gbox(294.60, 295.50, 188.80, 189.70, Z_ROOF_N, Z_ROOF_N + 0.30, WHITE, rt, "SNEWT")
gbox(296.80, 297.70, 202.10, 203.00, Z_ROOF_N, Z_ROOF_N + 0.40, METAL, rt)
gbox(284.00, 284.50, 201.40, 201.90, Z_ROOF_N, Z_ROOF_N + 0.45, METAL, rt, "SNEWT")
# metal fascia round the S canopy slab (massing M_Canopy_S1) and two slim steel posts at its front corners
for nm, u0, u1, v0, v1, z1 in MS["CANOPIES"]:
    gbox(u0 - 0.04, u1 + 0.04, v0 - 0.04, v1, z1 - 0.32, z1 + 0.03, METAL, rt, "SEW")
    zp = min(gz_uv(u0 + 0.2, v0 + 0.2), gz_uv(u1 - 0.2, v0 + 0.2)) - 0.2
    for pu in (u0 + 0.10, u1 - 0.18):
        gbox(pu, pu + 0.08, v0 + 0.10, v0 + 0.18, zp, z1 - 0.30, METAL, rt, "SNEW")
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
ob["cm_collide"] = 0

# ================================================================== timber shed N of the NE annex (pano 3, h 230/255)
# One storey of red-stained vertical boards against the annex's N face, standing-seam roof falling N, a pair of board
# doors on its N face. Under the N tree crown, so the lidar cannot see it; size from the pano against the annex door.
ts = MB()
TS = (301.30, 303.65, 205.30, 207.70)
zts = min(gz_uv(u, v) for u in TS[:2] for v in TS[2:]) - 0.30
Z_TS_HI, Z_TS_LO = 23.05, 22.65
gbox(TS[0], TS[1], TS[2], TS[3], zts, Z_TS_LO, BRICK, ts, "SNEWD")
for (ua, ub) in ((TS[0], TS[1]),):               # gable-free lean-to: sloped side walls W and E
    for uu, nrm in ((ua, -1), (ub, 1)):
        P = [gxyz(uu, TS[2], Z_TS_LO), gxyz(uu, TS[3], Z_TS_LO), gxyz(uu, TS[2], Z_TS_HI)]
        ts.face_xyz(P, Vector((MS["_c"], MS["_s"], 0)) * nrm, BRICK)
ts.face_xyz([gxyz(TS[0], TS[2], Z_TS_LO), gxyz(TS[1], TS[2], Z_TS_LO), gxyz(TS[1], TS[2], Z_TS_HI),
             gxyz(TS[0], TS[2], Z_TS_HI)], Vector((MS["_s"], -MS["_c"], 0)), BRICK)
rf = [gxyz(TS[0] - 0.12, TS[2], Z_TS_HI + 0.04), gxyz(TS[1] + 0.12, TS[2], Z_TS_HI + 0.04),
      gxyz(TS[1] + 0.12, TS[3] + 0.20, Z_TS_LO - 0.03), gxyz(TS[0] - 0.12, TS[3] + 0.20, Z_TS_LO - 0.03)]
ts.face_xyz(rf, Vector((0, 0, 1)), MROOF)
ts.face_xyz(rf[::-1], Vector((0, 0, -1)), MROOF)
tsd = MB()
k = 0
uu = TS[0] + 0.15
while uu < TS[1] - 0.05:                              # battens on the N face, doors in the middle
    if not (301.95 < uu < 303.05):
        gbox(uu - 0.025, uu + 0.025, TS[3], TS[3] + 0.03, zts + 0.3, Z_TS_LO - 0.10, BRICK, tsd, "NEW")
    uu += 0.30
gbox(301.98, 303.02, TS[3], TS[3] + 0.02, zts + 0.32, zts + 0.32 + 2.0, METAL, tsd, "NEWT")   # weathered board doors
gbox(302.49, 302.51, TS[3] + 0.02, TS[3] + 0.035, zts + 0.32, zts + 2.32, BRONZE, tsd, "NEW")
vv = TS[2] + 0.15
while vv < TS[3] - 0.05:                              # battens on the E face
    zt_ = Z_TS_HI + (Z_TS_LO - Z_TS_HI) * (vv - TS[2]) / (TS[3] - TS[2])
    gbox(TS[1], TS[1] + 0.03, vv - 0.025, vv + 0.025, zts + 0.3, zt_ - 0.10, BRICK, tsd, "ENS")
    vv += 0.30
ob = bpy.data.objects.new("F_TimberShed", ts.mesh("F_TimberShed"))
coll("FACADE_N").objects.link(ob)
ob = bpy.data.objects.new("F_TimberShed_detail", tsd.mesh("F_TimberShed_detail"))
coll("WINDOW_DETAIL").objects.link(ob)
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
    print("FACE", W.name, round(W.line, 2), "L", round(W.L, 2), "zg", round(W.zg, 2), "holes", len(W.holes),
          [(round(a, 2), round(b, 2), round(ba, 2), round(bb, 2), round(ta, 2), round(tb, 2)) for a, b, ba, bb, ta, tb in W.segs])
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
