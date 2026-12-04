# Bellefield Boiler Plant (OSM way/302715370) facades and roofs for CMU Sim. Re-runnable:
#   blender -b blender/bellefield_boiler_plant.blend --python blender/reference/bellefield_boiler_plant/src/facades.py
# 1. re-execs massing.py (fresh BELLEFIELD_BOILER_PLANT_MASSING, no verify / save), then rebuilds the hall and the
#    north block with their skinned walls pushed in by IN = PROJ + D, so the openings get real reveals while the
#    corbel table / coping keep the lidar eave line; repaints the massing (painted brick);
# 2. rebuilds every other child collection of BELLEFIELD_BOILER_PLANT; 3. box UVs; 4. lidar check, save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"): Street View Mar 2025 from S Neville St / Boundary St
# (east yard gate looking WNW at the east wall, the SE corner from the south end of S Neville St, and from Boundary St
# looking WSW at the north block and the stack):
#   - the hall and north block are brick PAINTED OFF-WHITE (cream on the shaded south gable), not bare buff brick;
#   - east wall, 11 bays: an upper row of round-arched 2-light windows (white frames, sill ~-9.8, crown ~-6.0), the two
#     north bays BLIND (filled arches); a lower row of tall steel-sash windows (4 x 6 lights, segmental heads, sill
#     ~-19.0, crown ~-12.3); bay 1 (south end) has a tall blind round-arched recess instead; small louvred openings at
#     grade under the north bays;
#   - a corbel table of long narrow brackets under a plain frieze and coping along both eaves, stepping up both rakes of
#     the south gable, and round the north block's top;
#   - the 2-storey east annex (tan brick) has a dark flat roof edge overhanging ~1 m (lidar: returns to v 146), under it
#     the sign BELLEFIELD / BOILER PLANT in dark grey letters and an upper door reached by a steel stair from the south;
#   - north block: 2 lower windows like the hall's, the fan housing on its roof (white frame, dark louvred / glazed
#     panels in two tiers, pipe rail); the stack is white concrete with a railed service gallery;
#   - steam vent pipes rise from the annex roof (the lidar's plume over the annex at z 2-8 comes from them).
# Frame P (massing.py): u along the hall (NNE), v across (WNW); east wall = low v.
import json
import math

import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "bellefield_boiler_plant", "BELLEFIELD_BOILER_PLANT"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
W, roof_z, gable, box, cone = MS["W"], MS["roof_z"], MS["gable"], MS["box"], MS["cone"]
U_S, U_N, U_NOTCH, V_E, V_W, V_NOTCH = MS["U_S"], MS["U_N"], MS["U_NOTCH"], MS["V_E"], MS["V_W"], MS["V_NOTCH"]
Z_EAVE, V_RIDGE, BASE = MS["Z_EAVE"], MS["V_RIDGE"], MS["BASE"]
NB_U1, NB_V0, NB_V1, NB_TOP = MS["NB_U1"], MS["NB_V0"], MS["NB_V1"], MS["NB_TOP"]
MON_U0, MON_U1, MON_V0, MON_V1, MON_EAVE = MS["MON_U0"], MS["MON_U1"], MS["MON_V0"], MS["MON_V1"], MS["MON_EAVE"]
FAN, EB, EB_UP = MS["FAN"], MS["EB"], MS["EB_UP"]
STACK_C, stack_r, GAL_Z0, GAL_Z1, GAL_R = MS["STACK_C"], MS["stack_r"], MS["GAL_Z0"], MS["GAL_Z1"], MS["GAL_R"]
MCOLL = MS["coll"]

PROJ = 0.20     # corbel table / coping projection beyond the wall face (the lidar eave line is the corbel's face)
D = 0.35        # masonry reveal depth
IN = PROJ + D   # massing wall planes pushed in by this much where a skin replaces them
G_E = -23.6     # grade along the east yard (DEM -23.3 .. -23.9)
G_S = -23.9     # grade at the south gable

# ------------------------------------------------------------------ materials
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


PAINT, BUFF, ROOFM, MEMB = "MAT_PaintedBrickWhite", "MAT_BuffBrick", "MAT_MetalRoof", "MAT_RoofMembrane"
METAL, CONC, GALV = "MAT_MetalPanel", "MAT_Concrete", "MAT_SteelGalv"
GLASS, DARK, WHITE, LOUV = "MAT_Glass", "MAT_MullionDark", "MAT_WhiteMetal", "MAT_Louvre"
mat(PAINT, (0.85, 0.84, 0.80), 0.85)                   # off-white painted brick (SV Mar 2025)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)  # shared glazing value
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)               # steel sash, roof-edge fascia, stair, fan discs, downspouts
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)              # arched-window frames, fan-housing frame, gallery rail
mat(LOUV, (0.30, 0.31, 0.31), 0.6, 0.3)                # louvres (monitor, fan housing, grade openings)
mat(CONC, (0.78, 0.78, 0.76), 0.85)                    # the stack reads white-grey (SV Mar 2025)

# ------------------------------------------------------------------ massing: rebuild the skinned volumes pushed in
for n in ("M_Hall", "M_HallNotch", "M_NorthBlock"):
    o = MCOLL.objects.get(n)
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
gable("M_Hall", U_S + IN, U_NOTCH, V_E + IN, V_W - IN, BASE, roof_z, V_RIDGE, BUFF, ROOFM)
gable("M_HallNotch", U_NOTCH, U_N, V_E + IN, V_NOTCH, BASE, roof_z, V_RIDGE, BUFF, ROOFM)
box("M_NorthBlock", U_N - 0.2, NB_U1 - IN, NB_V0 + IN, NB_V1, NB_TOP, BASE, BUFF, MEMB)
# steam line: the solid trestle box becomes a thin grating deck here (shadow source) + pipes / portals (FACADE_E)
_pn, PU0, PU1, PV0, PV1, PTOP, PBOT = MS["PIPE"]
_o = MCOLL.objects.get(_pn)
_me = _o.data
bpy.data.objects.remove(_o, do_unlink=True)
bpy.data.meshes.remove(_me)
box("M_E_PipeDeck", PU0, PU1, PV0, PV1, PBOT + 0.2, PBOT, GALV)
# paint: everything that was buff brick except the tan east annex + east shed; slope walls and the dock are concrete
for o in MCOLL.objects:
    for s in o.material_slots:
        if s.material and s.material.name == BUFF and not o.name.startswith(("M_EastBox", "M_E_Shed")):
            s.material = bpy.data.materials[CONC if o.name in ("M_S_WallW",) else PAINT]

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

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ world mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, hint, m):
        """polygon (world points); flipped so its normal agrees with the world direction `hint`"""
        P = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.length < 1e-9:
            return
        if n.dot(Vector(hint)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def hexa(s, P, m, skip=()):
        """8 world corners: bottom ring (0-3), top ring above it (4-7); outward faces"""
        c = sum((Vector(p) for p in P), Vector()) / 8
        faces = {"D": (3, 2, 1, 0), "T": (4, 5, 6, 7), "0": (0, 1, 5, 4), "1": (1, 2, 6, 5), "2": (2, 3, 7, 6),
                 "3": (3, 0, 4, 7)}
        for k, f in faces.items():
            if k in skip:
                continue
            q = [P[j] for j in f]
            fc = sum((Vector(p) for p in q), Vector()) / 4
            s.face(q, fc - c, m)

    def rbox(s, u0, u1, v0, v1, z0, z1, m, skip=()):
        """box in frame P. sides: 0 = v0 (east), 1 = u1 (north), 2 = v1 (west), 3 = u0 (south)"""
        u0, u1, v0, v1 = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
        if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
            return
        R = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
        s.hexa([(*p, z0) for p in R] + [(*p, z1) for p in R], m, skip)

    def cyl(s, cx, cy, z0, z1, r, seg, m, caps=(True, True), r1=None):
        r1 = r if r1 is None else r1
        B = [(cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), z0) for k in range(seg)]
        T = [(cx + r1 * math.cos(2 * math.pi * k / seg), cy + r1 * math.sin(2 * math.pi * k / seg), z1) for k in range(seg)]
        for k in range(seg):
            a = 2 * math.pi * (k + 0.5) / seg
            s.face([B[k], B[(k + 1) % seg], T[(k + 1) % seg], T[k]], (math.cos(a), math.sin(a), 0), m)
        if caps[0]:
            s.face(B, (0, 0, -1), m)
        if caps[1]:
            s.face(T, (0, 0, 1), m)

    def obj(s, name, cname, collide=True, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        me.validate()
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


# ------------------------------------------------------------------ wall-local frames: (s along, w outward, z)
class Wall:
    """kind E: face v = f, s = u, outward -v.  W: face v = f, s = u, outward +v.
    S: face u = f, s = v, outward -u.  N: face u = f, s = v, outward +u."""

    def __init__(s, kind, f):
        s.kind, s.f = kind, f

    def P(s, sl, w, z):
        k, f = s.kind, s.f
        if k == "E":
            return (*W(sl, f - w), z)
        if k == "W":
            return (*W(sl, f + w), z)
        if k == "S":
            return (*W(f - w, sl), z)
        return (*W(f + w, sl), z)

    def dirn(s, ds, dw, dz):
        a, b = Vector(s.P(0, 0, 0)), Vector(s.P(ds, dw, dz))
        return tuple(b - a)

    def face(s, mb, pts, hint, m):
        mb.face([s.P(*p) for p in pts], s.dirn(*hint), m)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, skip=""):
        """local box; skip letters: F (front, +w), B (back), L (s0), R (s1), T, D"""
        s0, s1, w0, w1 = min(s0, s1), max(s0, s1), min(w0, w1), max(w0, w1)
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        F = {"F": ([(s0, w1, z0), (s1, w1, z0), (s1, w1, z1), (s0, w1, z1)], (0, 1, 0)),
             "B": ([(s0, w0, z0), (s1, w0, z0), (s1, w0, z1), (s0, w0, z1)], (0, -1, 0)),
             "L": ([(s0, w0, z0), (s0, w1, z0), (s0, w1, z1), (s0, w0, z1)], (-1, 0, 0)),
             "R": ([(s1, w0, z0), (s1, w1, z0), (s1, w1, z1), (s1, w0, z1)], (1, 0, 0)),
             "T": ([(s0, w0, z1), (s1, w0, z1), (s1, w1, z1), (s0, w1, z1)], (0, 0, 1)),
             "D": ([(s0, w0, z0), (s1, w0, z0), (s1, w1, z0), (s0, w1, z0)], (0, 0, -1))}
        for k, (pts, h) in F.items():
            if k not in skip:
                s.face(mb, pts, h, m)


def arc_pts(a, b, zsp, rise, n):
    """points of the opening's head from (a, zsp) to (b, zsp); rise 0 = flat, (b-a)/2 = semicircle, else segmental"""
    if rise <= 1e-6:
        return [(a, zsp), (b, zsp)]
    h = (b - a) / 2
    R = (h * h + rise * rise) / (2 * rise)
    cz = zsp + rise - R
    t0 = math.atan2(zsp - cz, -h)
    t1 = math.atan2(zsp - cz, h)
    pts = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        pts.append(((a + b) / 2 + R * math.cos(t), cz + R * math.sin(t)))
    pts[0], pts[-1] = (a, zsp), (b, zsp)
    return pts


def head_z(o, sl):
    """z of the opening head at s (for clipping bars)"""
    a, b, zsp, rise = o["a"], o["b"], o["zsp"], o["rise"]
    if rise <= 1e-6:
        return zsp
    h = (b - a) / 2
    R = (h * h + rise * rise) / (2 * rise)
    cz = zsp + rise - R
    dx = sl - (a + b) / 2
    return cz + math.sqrt(max(R * R - dx * dx, 0.0))


def opening(a, b, za, zsp, rise, kind, d=D, **kw):
    o = dict(a=a, b=b, za=za, zsp=zsp, rise=rise, zb=zsp + rise, kind=kind, d=d)
    o.update(kw)
    return o


def skin(wl, mb, s0, s1, z0, z1, holes, m=PAINT, caps=(True, True), top=True):
    """masonry skin: outer face w = 0, back w = -D, with openings (real reveals)"""
    H = [o for o in holes if o["a"] >= s0 - 1e-4 and o["b"] <= s1 + 1e-4]
    zs = sorted({z0, z1} | {o["za"] for o in H} | {o["zb"] for o in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((o["a"], o["b"]) for o in H if o["za"] <= zm <= o["zb"])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                wl.face(mb, [(u, 0, za), (a, 0, za), (a, 0, zb), (u, 0, zb)], (0, 1, 0), m)
            u = max(u, b)
    for o in H:
        a, b, za, zsp, zb, d = o["a"], o["b"], o["za"], o["zsp"], o["zb"], o["d"]
        P = arc_pts(a, b, zsp, o["rise"], 12 if o["rise"] > 0.6 else 6)
        for p, q in zip(P, P[1:]):          # wall above the head, up to zb (vertical-sided quads)
            if zb - min(p[1], q[1]) > 1e-4:
                wl.face(mb, [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0, zb), (p[0], 0, zb)], (0, 1, 0), m)
        wl.face(mb, [(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), m)       # jambs
        wl.face(mb, [(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), m)
        wl.face(mb, [(a, 0, za), (b, 0, za), (b, -d, za), (a, -d, za)], (0, 0, 1), m)          # sill
        rise = o["rise"]
        cz = zsp + rise - (((b - a) / 2) ** 2 + rise ** 2) / (2 * rise) if rise > 1e-6 else 0.0
        for p, q in zip(P, P[1:]):                                                               # head / intrados
            mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            hint = (0, 0, -1) if rise <= 1e-6 else ((a + b) / 2 - mu, 0, cz - mz)
            wl.face(mb, [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])], hint, m)
    if top:
        wl.face(mb, [(s0, 0, z1), (s1, 0, z1), (s1, -D, z1), (s0, -D, z1)], (0, 0, 1), m)
    if caps[0]:
        wl.face(mb, [(s0, 0, z0), (s0, -D, z0), (s0, -D, z1), (s0, 0, z1)], (-1, 0, 0), m)
    if caps[1]:
        wl.face(mb, [(s1, 0, z0), (s1, -D, z0), (s1, -D, z1), (s1, 0, z1)], (1, 0, 0), m)


def fill(wl, mb, det, o):
    """what sits in the opening: glass + sash (window), a back panel (blind), louvre or door"""
    a, b, za, zsp, d = o["a"], o["b"], o["za"], o["zsp"], o["d"]
    P = arc_pts(a, b, zsp, o["rise"], 12 if o["rise"] > 0.6 else 6)
    k = o["kind"]
    wb = -d + 0.06
    back = {"win": GLASS, "blind": PAINT, "louvre": LOUV, "door": DARK}[k]
    poly = [(a, wb, za), (b, wb, za)] + [(p[0], wb, p[1]) for p in P[::-1]]
    poly = [poly[0], poly[1]] + poly[2:] if o["rise"] > 1e-6 else [(a, wb, za), (b, wb, za), (b, wb, zsp), (a, wb, zsp)]
    wl.face(mb, poly, (0, 1, 0), back)
    if k == "win":
        fm = o.get("frame", DARK)
        cols, rows, bw = o.get("cols", 1), o.get("rows", 1), o.get("bar", 0.06)
        w0, w1 = wb + 0.01, min(wb + 0.08, -0.01)       # 1 cm proud of the glass, 1 cm behind the wall face (review 3)
        # perimeter frame
        wl.box(det, a, a + bw * 1.5, w0, w1, za, zsp, fm, "B")
        wl.box(det, b - bw * 1.5, b, w0, w1, za, zsp, fm, "B")
        wl.box(det, a, b, w0, w1, za, za + bw * 1.5, fm, "B")
        for i in range(1, cols):
            sl = a + (b - a) * i / cols
            wl.box(det, sl - bw / 2, sl + bw / 2, w0, w1, za, head_z(o, sl) - 0.02, fm, "B")
        for j in range(1, rows):
            zl = za + (zsp - za) * j / rows
            wl.box(det, a, b, w0, w1, zl - bw / 2, zl + bw / 2, fm, "B")
        if o["rise"] > 1e-6:
            wl.box(det, a, b, w0, w1, zsp - bw / 2, zsp + bw / 2, fm, "B")       # spring transom
    elif k == "louvre":
        n = max(3, int((zsp - za) / 0.2))
        for j in range(1, n):
            zl = za + (zsp - za) * j / n
            wl.box(det, a, b, wb, wb + 0.08, zl - 0.03, zl + 0.03, LOUV, "B")
    if o.get("sill"):           # projecting sill
        wl.box(mb, a - 0.1, b + 0.1, -0.02, 0.08, za - 0.12, za, PAINT, "B")


CORB_D = PROJ - 0.05      # relief depth of the arched corbel table
CORB = MB()               # every arch / drop goes in one non-colliding mesh (out of reach; keeps the collider lean)


def arched_corbels(wl, mb, cs, zb, zbot, cw=0.2, nseg=6):
    """arched corbel table (review 2 (4), SV: small round-headed arches on drops, Romanesque Revival): drops cw wide at
    the centres cs from zbot(c) up to the band underside zb(s); between each pair a semicircular arch whose crown is
    0.08 under the band, cut as a CORB_D relief (vertical-sided spandrel quads, intrados facing the arch centre)"""
    wr = CORB_D
    spr = []
    for c0, c1 in zip(cs, cs[1:]):
        # 1.5 cm slot between each drop and its arch (> the proxies' 1 cm weld): drops and arches stay separate small
        # loose parts, so kit/proxies.py drops them from the collider as facade relief
        a, b = c0 + cw / 2 + 0.015, c1 - cw / 2 - 0.015
        rise = (b - a) / 2
        zs = min(zb(a), zb(b)) - 0.08 - rise
        spr.append(zs)
        P = arc_pts(a, b, zs, rise, nseg)
        for p, q in zip(P, P[1:]):
            wl.face(mb, [(p[0], wr, p[1]), (q[0], wr, q[1]), (q[0], wr, zb(q[0])), (p[0], wr, zb(p[0]))], (0, 1, 0), PAINT)
            mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            wl.face(mb, [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], wr, q[1]), (p[0], wr, p[1])],
                    ((a + b) / 2 - mu, 0, zs - mz), PAINT)
    for i, c in enumerate(cs):
        l, r, zl = c - cw / 2, c + cw / 2, zbot(c)
        wl.face(mb, [(l, wr, zl), (r, wr, zl), (r, wr, zb(r)), (l, wr, zb(l))], (0, 1, 0), PAINT)
        wl.face(mb, [(l, 0, zl), (r, 0, zl), (r, wr, zl), (l, wr, zl)], (0, 0, -1), PAINT)
        zt = zb(l)                              # drop sides run up to the band (the arches stand clear of them)
        wl.face(mb, [(l, 0, zl), (l, wr, zl), (l, wr, zt), (l, 0, zt)], (-1, 0, 0), PAINT)
        zt = zb(r)
        wl.face(mb, [(r, 0, zl), (r, wr, zl), (r, wr, zt), (r, 0, zt)], (1, 0, 0), PAINT)


def corbel_table(wl, mb, s0, s1, z_band0, z_band1, z_c0, pitch=0.55, cw=0.2, ext=(0.0, 0.0)):
    """arched corbel table (drops z_c0 .. spring, arches up to z_band0) under a projecting frieze band
    (z_band0 .. z_band1); the band runs ext further at either end to close the outside corners"""
    wl.box(mb, s0 - ext[0], s1 + ext[1], 0, PROJ, z_band0, z_band1, PAINT, "B")
    n = int((s1 - s0 - 0.3) / pitch)
    off = (s1 - s0 - n * pitch) / 2
    cs = [s0 + off + i * pitch for i in range(n + 1)]
    arched_corbels(wl, CORB, cs, lambda s_: z_band0, lambda c: z_c0, cw)


def coping(wl, mb, s0, s1, z0, z1, back=-0.42):
    wl.box(mb, s0, s1, back, PROJ + 0.02, z0, z1, CONC)


# =====================================================================================================
# HALL EAST WALL (S Neville St / the yard): 11 bays at 5.0 m
BAY = [U_S + 2.9 + 5.0 * k for k in range(11)]       # bay centres, south (k = 0) to north (k = 10)
LO = dict(w=3.2, za=-19.0, zsp=-12.65, rise=0.35)    # lower steel-sash windows (crown -12.3)
UP = dict(w=2.0, za=-9.8, zsp=-7.0, rise=1.0)        # upper round-arched windows (crown -6.0)
GR = dict(w=1.3, za=G_E + 0.2, zsp=G_E + 2.0)        # louvred openings at grade
ANNEX = (EB[0], EB[1])
SHED = (-422.0, -417.8)


def lo_win(c, **kw):
    return opening(c - LO["w"] / 2, c + LO["w"] / 2, LO["za"], LO["zsp"], LO["rise"], "win", cols=4, rows=6,
                   frame=DARK, sill=True, **kw)


def up_win(c, blind=False):
    if blind:
        return opening(c - UP["w"] / 2, c + UP["w"] / 2, UP["za"], UP["zsp"], UP["rise"], "blind", d=0.14)
    return opening(c - UP["w"] / 2, c + UP["w"] / 2, UP["za"], UP["zsp"], UP["rise"], "win", cols=2, rows=2,
                   frame=WHITE, sill=True)


def grade_louvre(c):
    return opening(c - GR["w"] / 2, c + GR["w"] / 2, GR["za"], GR["zsp"], 0.0, "louvre")


east = Wall("E", V_E + PROJ)
holes = []
for k, c in enumerate(BAY):
    holes.append(up_win(c, blind=k >= 9))
    if k == 0:      # tall blind round-arched recess at the south end (SV: filled arch)
        holes.append(opening(c - 1.6, c + 1.6, -21.5, -13.9, 1.6, "blind", d=0.18))
    elif k in (4, 5, 6):
        pass        # behind the east annex
    else:
        holes.append(lo_win(c))
    if k >= 7:
        holes.append(grade_louvre(c))
mb, det = MB(), MB()
skin(east, mb, U_S + PROJ, U_N, BASE, Z_EAVE, holes, caps=(False, True))
for o in holes:
    fill(east, mb, det, o)
corbel_table(east, mb, U_S + PROJ, U_N, -2.4, -1.95, -3.25)
coping(east, mb, U_S, U_N, Z_EAVE, -1.48)
for sl in (U_N - 0.6, U_S + 1.2):        # downspouts
    east.box(det, sl - 0.08, sl + 0.08, 0.02, 0.18, G_E, -2.4, DARK)
mb.obj("F_E_Hall", "FACADE_E")
det.obj("F_E_Hall_sash", "WINDOW_DETAIL", collide=False)

# NORTH BLOCK EAST WALL (v NB_V0): 2 lower windows, a louvre, corbel table under its own top
nbe = Wall("E", NB_V0 + PROJ)
NBC = [-376.6, -369.4]
holes = [lo_win(c) for c in NBC] + [grade_louvre(-373.0)]
mb, det = MB(), MB()
skin(nbe, mb, U_N, NB_U1 - PROJ, BASE, NB_TOP, holes, caps=(True, False))
for o in holes:
    fill(nbe, mb, det, o)
corbel_table(nbe, mb, U_N, NB_U1 - PROJ, -6.85, -6.45, -7.65, ext=(0.0, PROJ))
coping(nbe, mb, U_N, NB_U1 + 0.02, NB_TOP, NB_TOP + 0.15)
mb.obj("F_E_NorthBlock", "FACADE_E")
det.obj("F_E_NorthBlock_sash", "WINDOW_DETAIL", collide=False)

# NORTH BLOCK NORTH WALL (u NB_U1): two rectangular windows high up (Boundary St view; uncertain)
nbn = Wall("N", NB_U1 - PROJ)
holes = [opening(c - 1.2, c + 1.2, -12.0, -10.0, 0.0, "win", cols=3, rows=2, frame=DARK, sill=True)
         for c in (169.6, 177.6)]
mb, det = MB(), MB()
skin(nbn, mb, NB_V0 + PROJ, NB_V1, BASE, NB_TOP, holes, caps=(False, True))
for o in holes:
    fill(nbn, mb, det, o)
corbel_table(nbn, mb, NB_V0 + PROJ, NB_V1, -6.85, -6.45, -7.65)
coping(nbn, mb, NB_V0, NB_V1, NB_TOP, NB_TOP + 0.15)
mb.obj("F_N_NorthBlock", "FACADE_N")
det.obj("F_N_NorthBlock_sash", "WINDOW_DETAIL", collide=False)

# HALL WEST WALL (museum slope): upper arched windows where the service blocks leave them free (lower zone at grade
# / behind the lean-to: plain). Uncertain (hidden by the sheds and trees in every view).
west = Wall("W", V_W - PROJ)
holes = [up_win(BAY[k]) for k in (0, 2, 8)]
mb, det = MB(), MB()
skin(west, mb, U_S + PROJ, U_NOTCH, BASE, Z_EAVE, holes, caps=(False, True))
for o in holes:
    fill(west, mb, det, o)
corbel_table(west, mb, U_S + PROJ, U_NOTCH, -2.4, -1.95, -3.25)
coping(west, mb, U_S, U_NOTCH, Z_EAVE, -1.48)
mb.obj("F_W_Hall", "FACADE_W")
det.obj("F_W_Hall_sash", "WINDOW_DETAIL", collide=False)

# SOUTH GABLE (Schenley Drive side): pedimented gable, 3 arched windows up, 2 tall windows and a door below, corbel
# tables up both rakes
south = Wall("S", U_S + PROJ)
VC = V_RIDGE
holes = [up_win(VC + dv) for dv in (-4.0, 0.0, 4.0)]
holes += [lo_win(VC + dv) for dv in (-5.0, 5.0)]
holes.append(opening(VC - 1.2, VC + 1.2, G_S + 0.3, -20.6, 0.0, "door", d=0.3))
mb, det = MB(), MB()
skin(south, mb, V_E + PROJ, V_W - PROJ, BASE, Z_EAVE, holes, caps=(True, True), top=False)
for o in holes:
    fill(south, mb, det, o)


def rake(v):
    return roof_z(v)


# gable triangle (Z_EAVE .. rake), in strips
NR = 16
s0g, s1g = V_E + PROJ, V_W - PROJ
for i in range(NR):
    a = s0g + (s1g - s0g) * i / NR
    b = s0g + (s1g - s0g) * (i + 1) / NR
    south.face(mb, [(a, 0, Z_EAVE), (b, 0, Z_EAVE), (b, 0, rake(b)), (a, 0, rake(a))], (0, 1, 0), PAINT)
    # raking frieze band + coping (sloped slabs)
    for (wa, wb_, dz0, dz1, m) in ((0, PROJ, -0.85, -0.4, PAINT), (-0.42, PROJ + 0.02, 0.0, 0.17, CONC)):
        A = [(a, wa, rake(a) + dz0), (b, wa, rake(b) + dz0), (b, wb_, rake(b) + dz0), (a, wb_, rake(a) + dz0)]
        B = [(p[0], p[1], p[2] + dz1 - dz0) for p in A]
        south.face(mb, [B[0], B[1], B[2], B[3]], (0, 0, 1), m)
        south.face(mb, A, (0, 0, -1), m)
        south.face(mb, [A[3], A[2], B[2], B[3]], (0, 1, 0), m)
        if wa < -0.01:
            south.face(mb, [A[0], A[1], B[1], B[0]], (0, -1, 0), m)
# arched corbel table under the rakes (review 2 (4)): level round-headed arches between drops that step up the rake
n = int((s1g - s0g) / 0.55)
# (the raking table starts where it clears the horizontal frieze band, top -1.95; drops stop on that band)
arched_corbels(south, CORB, [c for c in (s0g + i * (s1g - s0g) / n for i in range(1, n)) if rake(c) > -0.75],
               lambda s_: rake(s_) - 0.85, lambda c: max(rake(c) - 0.85 - 0.8, -1.95))
# plain frieze band along the gable's eave line (ties the east / west corbel tables round the corners)
south.box(mb, s0g - PROJ, s1g + PROJ, 0, PROJ, -2.4, -1.95, PAINT, "B")
mb.obj("F_S_Gable", "FACADE_S")
CORB.obj("F_CorbelTable", "CORBEL_DETAIL", collide=False)
det.obj("F_S_Gable_sash", "WINDOW_DETAIL", collide=False)

# =====================================================================================================
# EAST ANNEX (tan brick, 2 storeys): dark overhanging roof edge, sign, upper door + steel stair, louvre, windows
mb, det = MB(), MB()
EU0, EU1, EV0 = EB[0], EB[1], EB[2]
mb.rbox(EU0 - 0.2, EU1 + 0.2, EV0 - 0.8, EV0 + 0.4, -15.95, EB[4] + 0.05, DARK)          # roof edge / canopy (lidar: to v ~146.4)
ae = Wall("E", EV0)                       # annex east face (outward -v)
ae.box(mb, -404.4, -403.2, 0, 0.06, -18.5, -16.35, DARK, "B")                          # upper door
ae.box(mb, -410.0, -407.6, 0, 0.05, -22.6, -20.6, LOUV, "B")                           # louvre at grade
for j in range(1, 10):
    zl = -22.6 + 2.0 * j / 10
    ae.box(det, -410.0, -407.6, 0.05, 0.1, zl - 0.03, zl + 0.03, LOUV, "B")
# stair: landing at the door, one flight down to the south (steel, 1.0 m wide along the face)
ZL, ZG = -18.5, -22.7
ae.box(mb, -405.6, -402.6, 0.0, 1.0, ZL - 0.25, ZL, DARK, "B")                          # landing
NST, RUN = 16, 0.42
u_top = -405.6
for i in range(NST):
    ua = u_top - (i + 1) * RUN
    zt = ZL - (i + 1) * (ZL - ZG) / (NST + 1)
    ae.box(mb, ua, ua + RUN, 0.05, 0.95, zt - 0.05, zt, DARK, "B")
u_bot = u_top - NST * RUN
for wv in (0.03, 0.97):                                                                    # stringers
    a = [(u_bot - RUN, ZG), (u_top, ZL)]
    ae.face(det, [(a[0][0], wv - 0.02, a[0][1]), (a[1][0], wv - 0.02, a[1][1]), (a[1][0], wv - 0.02, a[1][1] - 0.3),
                  (a[0][0], wv - 0.02, a[0][1] - 0.3)], (0, -1, 0), DARK)
    ae.face(det, [(a[0][0], wv + 0.02, a[0][1]), (a[1][0], wv + 0.02, a[1][1]), (a[1][0], wv + 0.02, a[1][1] - 0.3),
                  (a[0][0], wv + 0.02, a[0][1] - 0.3)], (0, 1, 0), DARK)
# hand rails: outer side of flight and landing (top rail + posts)
rails = MB()
for i in range(0, NST + 1, 4):
    ua = u_top - i * RUN
    zt = ZL - i * (ZL - ZG) / (NST + 1)
    ae.box(rails, ua - 0.03, ua + 0.03, 0.92, 0.98, zt, zt + 1.05, DARK, "D")
for (pa, pb) in (((u_bot - RUN, ZG + 1.05), (u_top, ZL + 1.05)),):
    for dz in (0.0, -0.5):
        ae.face(rails, [(pa[0], 0.95, pa[1] + dz - 0.04), (pb[0], 0.95, pb[1] + dz - 0.04), (pb[0], 0.95, pb[1] + dz),
                        (pa[0], 0.95, pa[1] + dz)], (0, 1, 0), DARK)
ae.box(rails, u_top, -402.6, 0.93, 0.97, ZL + 0.99, ZL + 1.05, DARK)
ae.box(rails, -402.66, -402.6, 0.0, 0.97, ZL + 0.99, ZL + 1.05, DARK)
rails.obj("F_E_Annex_rails", "STAIR_DETAIL", collide=False)
# annex north face (u EU1, outward +u): two windows per storey (Boundary St view), applied frames
an = Wall("N", EU1)
for c in (152.6, 157.4):
    for z0 in (-21.6, -18.2):
        an.box(mb, c - 0.65, c + 0.65, 0, 0.03, z0, z0 + 1.5, GLASS, "B")
        an.box(det, c - 0.7, c + 0.7, 0, 0.07, z0 - 0.06, z0, DARK, "B")
        an.box(det, c - 0.7, c + 0.7, 0, 0.07, z0 + 1.5, z0 + 1.56, DARK, "B")
        an.box(det, c - 0.03, c + 0.03, 0, 0.06, z0, z0 + 1.5, DARK, "B")
# steam vents rising from the annex roof past the hall eave (SV: two pipes, the fatter with a gooseneck)
mb.cyl(*W(-409.8, 161.2), EB_UP[4], 0.2, 0.28, 12, GALV, caps=(False, True))
mb.cyl(*W(-405.4, 162.6), EB_UP[4], 1.2, 0.12, 8, GALV, caps=(False, True))
# tank at the south side of the annex (lidar: ~2.4 m blob at u -419..-414, v 153..156)
mb.cyl(*W(-416.6, 154.6), G_E + 0.1, G_E + 2.3, 1.25, 16, BUFF, caps=(False, True))
# steam line on its trestle (SV: two insulated pipes on steel portals, running east across S Neville St)
for uc in (PU0 + 0.6, PU1 - 0.6):
    x0, y0 = W(uc, PV0)
    x1, y1 = W(uc, PV1)
    n = 12
    zc = PTOP - 0.45
    ring = lambda x, y, k: (x, y)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        dvx, dvy = W(0, 1)
        dux, duy = W(1, 0)
        def pt(xx, yy, a):
            return (xx + 0.45 * math.cos(a) * dux, yy + 0.45 * math.cos(a) * duy, zc + 0.45 * math.sin(a))
        am = (a0 + a1) / 2
        mb.face([pt(x0, y0, a0), pt(x0, y0, a1), pt(x1, y1, a1), pt(x1, y1, a0)],
                (math.cos(am) * dux, math.cos(am) * duy, math.sin(am)), GALV)
    mb.face([pt(x0, y0, 2 * math.pi * k / n) for k in range(n)], (-dvx, -dvy, 0), GALV)      # east end cap
for vp in (144.2, 150.0, 156.0, 162.0):
    for up in (PU0 + 0.1, PU1 - 0.1):
        mb.rbox(up - 0.12, up + 0.12, vp - 0.12, vp + 0.12, G_E, PBOT, DARK)
    mb.rbox(PU0, PU1, vp - 0.12, vp + 0.12, PBOT - 0.35, PBOT, DARK)
mb.obj("F_E_Annex", "FACADE_E")
det.obj("F_E_Annex_detail", "STAIR_DETAIL", collide=False)


# ------------------------------------------------------------------ signs
def sign(name, wl, s0, s1, z0, z1, text, m, t=0.04):
    s = MB()
    wl.box(s, s0, s1, 0, t, z0, z1, m, "B")
    ob = s.obj(name, "SIGNS", collide=False)
    ob["text"] = text
    return ob


# SIGN_1: dark grey letters on the annex's east face under the roof edge, left of the upper door (SV Mar 2025)
sign("SIGN_1", ae, -411.0, -405.6, -17.75, -16.45, "BELLEFIELD\nBOILER PLANT", BUFF)

# =====================================================================================================
# ROOFS: ridge monitor louvres, fan housing, penthouse, ridge cap; stack gallery rail
mb, det = MB(), MB()
# monitor: louvred sides (both long faces) between the hall roof and the monitor eave, posts every ~3 m
for side, vf in (("E", MON_V0), ("W", MON_V1)):
    wl = Wall(side, vf)
    zb = roof_z(MON_V0) + 0.05
    wl.box(mb, MON_U0 + 0.2, MON_U1 - 0.2, 0, 0.04, zb, MON_EAVE - 0.15, LOUV, "B")
    n = int((MON_U1 - MON_U0) / 3.0)
    for i in range(n + 1):
        sl = MON_U0 + 0.2 + (MON_U1 - MON_U0 - 0.4) * i / n
        wl.box(det, sl - 0.08, sl + 0.08, 0, 0.1, zb, MON_EAVE - 0.1, METAL, "B")
    for j in range(1, 7):
        zl = zb + (MON_EAVE - 0.15 - zb) * j / 7
        wl.box(det, MON_U0 + 0.2, MON_U1 - 0.2, 0.04, 0.1, zl - 0.03, zl + 0.03, LOUV, "B")
# fan housing: two tiers of louvred panels in a white frame on all four sides, 6 fan shrouds on top
fu0, fu1, fv0, fv1, ftop = FAN
fz0 = NB_TOP + 0.1
for side, f, a, b in (("E", fv0, fu0, fu1), ("W", fv1, fu0, fu1), ("N", fu1, fv0, fv1)):
    wl = Wall(side, f)
    zm = (fz0 + ftop) / 2
    for (z0, z1) in ((fz0 + 0.3, zm - 0.1), (zm + 0.1, ftop - 0.3)):
        wl.box(mb, a + 0.2, b - 0.2, 0, 0.04, z0, z1, LOUV, "B")
    for z in (fz0 + 0.15, zm, ftop - 0.15):
        wl.box(det, a, b, 0, 0.12, z - 0.12, z + 0.12, WHITE, "B")
    n = max(2, int(round((b - a) / 2.3)))
    for i in range(n + 1):
        sl = a + (b - a) * i / n
        wl.box(det, sl - 0.1, sl + 0.1, 0, 0.12, fz0, ftop + 0.02, WHITE, "B")     # review 5: clear of the deck top
for uc in (-377.2, -372.9, -368.6):       # review 2 (3): clear of the monitor end at u -379.0
    for vc in (171.95, 175.55):
        x, y = W(uc, vc)
        mb.cyl(x, y, ftop - 0.02, ftop + 0.12, 1.75, 16, METAL, caps=(False, False))
        mb.cyl(x, y, ftop - 0.02, ftop + 0.12, 1.65, 16, METAL, caps=(False, False))
        mb.cyl(x, y, ftop - 0.3, ftop - 0.01, 1.64, 16, DARK, caps=(False, True))
# pipe rail round the fan-housing top (SV)
for (a, b, vv) in ((fu0, fu1, fv0 + 0.1), (fu0, fu1, fv1 - 0.1)):
    det.rbox(a, b, vv - 0.03, vv + 0.03, ftop + 1.0, ftop + 1.06, WHITE)
for uu in (fu0 + 0.1, fu1 - 0.1):
    det.rbox(uu - 0.03, uu + 0.03, fv0 + 0.1, fv1 - 0.1, ftop + 1.0, ftop + 1.06, WHITE)
for uu in (fu0 + 0.1, (fu0 + fu1) / 2, fu1 - 0.1):
    for vv in (fv0 + 0.1, fv1 - 0.1):
        det.rbox(uu - 0.03, uu + 0.03, vv - 0.03, vv + 0.03, ftop, ftop + 1.0, WHITE)
# ridge cap along the hall roof (both sides of the monitor ends) and a door on the SW penthouse
for (a, b) in ((U_S + PROJ, MON_U0), (MON_U1, U_N)):
    if b - a > 0.3:
        mb.rbox(a, b, V_RIDGE - 0.2, V_RIDGE + 0.2, roof_z(V_RIDGE) - 0.05, roof_z(V_RIDGE) + 0.08, METAL)
pw = Wall("S", -435.0)
pw.box(mb, 177.8, 178.8, 0, 0.04, roof_z(177.8) + 0.05, roof_z(177.8) + 2.05, DARK, "B")
mb.obj("F_Roofs", "ROOFS")
det.obj("F_Roofs_detail", "ROOF_DETAIL", collide=False)

# stack: railing on the service gallery (posts + 2 rails), ladder up the east side to the gallery
st = MB()
cx, cy = STACK_C
NS = 24
for k in range(NS):
    a0, a1 = 2 * math.pi * k / NS, 2 * math.pi * (k + 1) / NS
    for zr in (GAL_Z1 + 0.5, GAL_Z1 + 1.05):
        r0, r1 = GAL_R - 0.05, GAL_R
        P = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0)), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1)),
             (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1)), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0))]
        st.hexa([(*p, zr - 0.05) for p in P] + [(*p, zr) for p in P], WHITE)
    if k % 2 == 0:
        px, py = cx + (GAL_R - 0.03) * math.cos(a0), cy + (GAL_R - 0.03) * math.sin(a0)
        st.hexa([(px - 0.03, py - 0.03, GAL_Z1), (px + 0.03, py - 0.03, GAL_Z1), (px + 0.03, py + 0.03, GAL_Z1),
                 (px - 0.03, py + 0.03, GAL_Z1), (px - 0.03, py - 0.03, GAL_Z1 + 1.05),
                 (px + 0.03, py - 0.03, GAL_Z1 + 1.05), (px + 0.03, py + 0.03, GAL_Z1 + 1.05),
                 (px - 0.03, py + 0.03, GAL_Z1 + 1.05)], WHITE)
# ladder rails on the stack's east face from the north-block roof to the gallery
ea = math.atan2(*reversed(W(0, -1)))       # world angle of -v (east)
for off in (-0.25, 0.25):                  # review 2 (2): standoff 0.15 from the (slimmer, tapering) shaft
    ring = []
    for zz in (NB_TOP, GAL_Z0):
        r = stack_r(zz) + 0.15
        px = cx + r * math.cos(ea) - off * math.sin(ea)
        py = cy + r * math.sin(ea) + off * math.cos(ea)
        ring.append([(px - 0.03, py - 0.03, zz), (px + 0.03, py - 0.03, zz), (px + 0.03, py + 0.03, zz),
                     (px - 0.03, py + 0.03, zz)])
    st.hexa(ring[0] + ring[1], GALV)
st.obj("F_Stack_rail", "STACK_DETAIL", collide=False)

# stack mouth (review 1): the massing cone stops at the flue floor STACK_MOUTH; a concrete lip band with its top annulus
# at the lidar lip STACK_TOP, the inner flue wall facing in, and a dark (sooted) flue floor
STACK_TOP, STACK_MOUTH, FLUE_R = MS["STACK_TOP"], MS["STACK_MOUTH"], MS["STACK_FLUE_R"]
sm = MB()
NM = 32
LIP_Z0 = STACK_TOP - 0.75
ro = 2.08                   # review 2 (2): lidar lip ring reaches r 2.18 at most (median 1.90); shaft 1.97 + 0.11
for k in range(NM):
    a0, a1 = 2 * math.pi * k / NM, 2 * math.pi * (k + 1) / NM
    am = 0.5 * (a0 + a1)
    c0, s0_, c1, s1_ = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
    O = lambda c, s_, z, r=ro: (cx + r * c, cy + s_ * r, z)
    rb = stack_r(LIP_Z0)
    # outer face of the band, its underside (stack surface -> band), its top annulus
    sm.face([O(c0, s0_, LIP_Z0), O(c1, s1_, LIP_Z0), O(c1, s1_, STACK_TOP), O(c0, s0_, STACK_TOP)], (math.cos(am), math.sin(am), 0), CONC)
    sm.face([O(c0, s0_, LIP_Z0, rb), O(c1, s1_, LIP_Z0, rb), O(c1, s1_, LIP_Z0), O(c0, s0_, LIP_Z0)], (0, 0, -1), CONC)
    sm.face([O(c0, s0_, STACK_TOP, FLUE_R), O(c1, s1_, STACK_TOP, FLUE_R), O(c1, s1_, STACK_TOP), O(c0, s0_, STACK_TOP)], (0, 0, 1), CONC)
    # inner flue wall (faces the axis), sooted
    sm.face([O(c0, s0_, STACK_MOUTH, FLUE_R), O(c1, s1_, STACK_MOUTH, FLUE_R), O(c1, s1_, STACK_TOP, FLUE_R),
             O(c0, s0_, STACK_TOP, FLUE_R)], (-math.cos(am), -math.sin(am), 0), DARK)
sm.face([(cx + FLUE_R * math.cos(2 * math.pi * k / NM), cy + FLUE_R * math.sin(2 * math.pi * k / NM), STACK_MOUTH + 0.02)
         for k in range(NM)], (0, 0, 1), DARK)
sm.obj("F_Stack_mouth", "STACK_DETAIL", collide=False)
print("STACK_MOUTH", {"x": cx, "y": cy, "lip_z": STACK_TOP, "flue_r": FLUE_R, "outer_r": round(ro, 3)})

# elevated steel bridge / pipe gallery WNW past the stack (review 2 (1)): the massing box M_PipeBridgeN is the truss
# envelope; here a Warren truss in relief on both sides, two insulated pipes on top (non-colliding detail) and one
# steel bent down to grade beside M_W_Shed at v 190 (colliding)
_bn, BU0, BU1, BV0, BV1, BTOP, BBOT = MS["BRIDGE"]
bd, bb = MB(), MB()


def bar(wl, mbx, sa, za, sb, zb_, t, d, m):
    """straight bar in a wall plane from (sa, za) to (sb, zb_), t wide, d proud (front + 2 long sides)"""
    L = math.hypot(sb - sa, zb_ - za)
    ps, pz = -(zb_ - za) / L * t / 2, (sb - sa) / L * t / 2
    wl.face(mbx, [(sa - ps, d, za - pz), (sb - ps, d, zb_ - pz), (sb + ps, d, zb_ + pz), (sa + ps, d, za + pz)], (0, 1, 0), m)
    wl.face(mbx, [(sa - ps, 0, za - pz), (sb - ps, 0, zb_ - pz), (sb - ps, d, zb_ - pz), (sa - ps, d, za - pz)], (-ps, 0, -pz), m)
    wl.face(mbx, [(sa + ps, 0, za + pz), (sb + ps, 0, zb_ + pz), (sb + ps, d, zb_ + pz), (sa + ps, d, za + pz)], (ps, 0, pz), m)


NP = 8
for wl in (Wall("S", BU0), Wall("N", BU1)):
    for i in range(NP + 1):
        sv = BV0 + (BV1 - BV0) * i / NP
        wl.box(bd, sv - 0.06, sv + 0.06, 0, 0.07, BBOT, BTOP, GALV, "B")
    for i in range(NP):
        sa, sb = BV0 + (BV1 - BV0) * i / NP, BV0 + (BV1 - BV0) * (i + 1) / NP
        za, zb_ = (BBOT + 0.08, BTOP - 0.08) if i % 2 == 0 else (BTOP - 0.08, BBOT + 0.08)
        bar(wl, bd, sa, za, sb, zb_, 0.1, 0.06, GALV)
    for zz in (BBOT, BTOP):
        wl.box(bd, BV0, BV1, 0, 0.08, zz - 0.06 if zz == BTOP else zz, zz if zz == BTOP else zz + 0.06, GALV, "B")
# two insulated pipes on top (along v), capped
dux, duy = W(1, 0)
for uc, rp in ((BU0 + 0.5, 0.25), (BU1 - 0.55, 0.2)):
    zc = BTOP + rp
    NPS = 10
    x0, y0 = W(uc, BV0)
    x1, y1 = W(uc, BV1)
    def ppt(xx, yy, a):
        return (xx + rp * math.cos(a) * dux, yy + rp * math.cos(a) * duy, zc + rp * math.sin(a))
    for k in range(NPS):
        a0, a1 = 2 * math.pi * k / NPS, 2 * math.pi * (k + 1) / NPS
        am = (a0 + a1) / 2
        bd.face([ppt(x0, y0, a0), ppt(x0, y0, a1), ppt(x1, y1, a1), ppt(x1, y1, a0)],
                (math.cos(am) * dux, math.cos(am) * duy, math.sin(am)), WHITE)
    dvx, dvy = W(0, 1)
    bd.face([ppt(x0, y0, 2 * math.pi * k / NPS) for k in range(NPS)], (-dvx, -dvy, 0), WHITE)
    bd.face([ppt(x1, y1, 2 * math.pi * k / NPS) for k in range(NPS)], (dvx, dvy, 0), WHITE)
bd.obj("F_PipeBridge_truss", "BRIDGE_DETAIL", collide=False)
# steel bent at v 190: two columns to grade (lidar min -15.4..-15.8 there) and a knee brace
for uc in (BU0 + 0.2, BU1 - 0.2):
    bb.rbox(uc - 0.13, uc + 0.13, 189.87, 190.13, -15.7, BBOT, DARK)
bb.rbox(BU0 + 0.07, BU1 - 0.07, 189.9, 190.1, -6.0, -5.75, DARK)
bb.obj("F_PipeBridge_bent", "FACADE_W")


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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
worst = r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
print("WORST", json.dumps(worst)[:1200] if worst else None)
bpy.ops.wm.save_mainfile()
