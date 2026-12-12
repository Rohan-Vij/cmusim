# Life Science Annex (University of Pittsburgh, 2005, Burt Hill): PASS 2, facades and roofs. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/life_science_annex.blend \
#       --python blender/reference/life_science_annex/src/facades.py
# 1. re-execs massing.py in-process (rebuilds LIFE_SCIENCE_ANNEX_MASSING; no verify / save). The massing walls are
#    re-tinted: stone volumes MAT_CastStone (pale cream panels), metal-clad volumes MAT_MetalPanel;
# 2. finds every exposed wall run automatically: for each massing edge, the height of whatever is just outside
#    (another volume's roof, Langley Hall, or the ground) gives the visible strip of that wall;
# 3. dresses each run: a pale stone-panel skin 0.20 m proud of the lidar wall line, the polished red granite base
#    (top 13.45), deep recessed window strips (14 on the SE face, 2 on the SW end) with dark bronze frames, spandrel
#    glass at the floor lines and transoms, a string course, parapet copings; the mechanical storey's SE / NE faces
#    in ribbed light-grey metal panels; downspouts;
# 4. the NW egress door (pair of metal leaves) at the head of the stair that climbs from Tennyson Ave along the
#    NW face, with its two flights, landings and handrails; the stone air-intake kiosk in the SE service court;
# 5. roofs: louvre blades on the mechanical screen, AHU fans, stacks, hatches, drains;
# 6. box UVs (1 unit = 1 m), triangle report, lidar check, save.
#
# Imagery (reference only, nothing saved or traced): Street View Sep 2022 on Tennyson Ave: at the SW end (pano
# 139 Tennyson: SW face, granite base, two strips, downspouts, the small top window), from the SE corner looking
# NE down the service court (SE face strips, the stone intake kiosk with two louvre panels), and from the W corner
# (blank SW wall of the full-height block, the stair along the NW face up to a door at the Langley junction).
# Frames: grid G (massing.py) x = u cos - v sin, y = u sin + v cos, TH = 43.35 deg. Every wall run has its own
# frame: s along the edge (CCW ring order), w outward (w = 0 on the massing / lidar wall), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "life_science_annex", "LIFE_SCIENCE_ANNEX"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py", encoding="utf-8").read(), MS)       # fresh massing (no verify / save)
G, rectG = MS["G"], MS["rectG"]
VOLS = MS["V"]
TH = MS["TH"]
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
MASS = bpy.data.collections[TOP + "_MASSING"]
top_coll = bpy.data.collections[TOP]

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def UV(x, y):
    return (x * _c + y * _s, -x * _s + y * _c)


# ------------------------------------------------------------------ constants (NOTES.md "Facades")
SK = 0.20                 # stone-panel skin, proud of the lidar wall line
WG = 0.03                 # glass plane (in front of the massing wall): reveals are SK - WG = 0.17 m deep
Z_GR = 13.80              # top of the red granite base: level, 0.8 m over the 13.0 Street View camera on Tennyson Ave
FLOORS = [13.05, 17.75, 22.45, 27.15]     # 4.7 m lab floors (lab bottles stand on the first-floor sills); roof 31.9
Z_ST0, Z_ST1 = 13.92, 30.00               # window strips: sill (stone sill on the granite cap) and head
Z_BAND = (30.35, 30.60)                   # string course under the parapet zone
Z_ROOF4 = MS["Z_ROOF4"]
V_SE, V_NW, U_SW, U_SW2, V_NOTCH, U_NE = (MS[k] for k in ("V_SE", "V_NW", "U_SW", "U_SW2", "V_NOTCH", "U_NE"))
V_UP, U_STEP = MS["V_UP"], MS["U_STEP"]

# Langley Hall (its own hero) wraps the NW and NE faces: S wing roof 23.1 (OSM ring from v 599.9), E wing 33.9
LANGLEY = [("LANGLEY_S", rectG(-403.6, U_NE, V_NW + 0.05, 612.0), 23.10),
           ("LANGLEY_E", rectG(U_NE + 0.01, -357.0, 568.0, 612.0), 33.90)]

STONE, GRANITE, GLASS, SPAN = "MAT_CastStone", "MAT_GraniteRed", "MAT_Glass", "MAT_SpandrelGlass"
FRAME, METAL, MEMB, MROOF = "MAT_DarkBronze", "MAT_MetalPanel", "MAT_RoofMembraneDark", "MAT_MetalRoof"

# volumes whose walls are metal panel (massing faces re-tinted, no stone skin)
METAL_VOLS = {"M_UpperE", "M_Penthouse", "M_PenthouseLegW", "M_PenthouseLegM", "M_PenthouseLegE"}
MECH = {"M_ScreenSE", "M_ScreenSW", "M_DuctBank", "M_ExhaustE", "M_Unit_NE"} | {f"M_AHU_{k}" for k in range(6)}
PARAPETS = {"M_ParapetSE", "M_ParapetSW", "M_ParapetSWn", "M_ParapetNE", "M_ParapetPocketNW", "M_ParapetPocketNE",
            "M_UpperParSE", "M_UpperParSW", "M_UpperParNW"}


# ------------------------------------------------------------------ clean the previous facade pass
for c in list(top_coll.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top_coll.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (8 in total)
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = True
    return m


mat(STONE, (0.80, 0.77, 0.69), 0.85)              # pale cream cast-stone / limestone panels (shared name + colour)
mat(GRANITE, (0.47, 0.31, 0.28), 0.35)            # polished red-brown speckled granite base (Street View)
mat(GLASS, (0.16, 0.19, 0.21), 0.08, 0.25)        # dark green-grey window glass (shared name + colour)
mat(SPAN, (0.30, 0.38, 0.36), 0.20, 0.10)         # opaque green spandrel glass at the floor lines
mat(FRAME, (0.20, 0.18, 0.16), 0.45, 0.6)         # dark bronze window frames, door frames
mat(METAL, (0.80, 0.79, 0.76), 0.40, 0.6)         # pale cream metal (review fix 6): screens, AHUs, panels, doors, rails, pipes
mat(MEMB, (0.17, 0.17, 0.18), 0.90)               # black roof membrane
mat(MROOF, (0.62, 0.64, 0.65), 0.45, 0.6)         # corrugated monopitch at the NE end

# massing walls: stone -> MAT_CastStone, metal-clad volumes -> MAT_MetalPanel
for o in MASS.objects:
    me = o.data
    for i, m in enumerate(me.materials):
        if m and m.name == "MAT_Limestone":
            me.materials[i] = bpy.data.materials[METAL if o.name in METAL_VOLS else STONE]


# ------------------------------------------------------------------ geometry builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def face(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-9:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        if m not in s.mats:
            s.mats.append(m)
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s.mats.index(m))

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


BUILD = {}         # collection suffix -> MB


def mb(cname):
    if cname not in BUILD:
        BUILD[cname] = MB()
    return BUILD[cname]


def compass(n):
    h = math.degrees(math.atan2(n.x, n.y)) % 360
    return ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][int((h + 22.5) // 45) % 8]


class Wall:
    """Frame on the edge a -> b (world xy): s along, w outward (right of a->b seen from above), z world."""

    def __init__(s, a, b, side=None):
        s.p0 = Vector((a[0], a[1], 0.0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.side = side or compass(s.n)
        s.skin, s.det = mb(f"FACADE_{s.side}"), mb("WINDOW_DETAIL")

    def P(s, u, w, z):
        return s.p0 + s.t * u + s.n * w + Vector((0, 0, z))

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def s_of(s, x, y):
        return (Vector((x, y, 0.0)) - s.p0).dot(s.t)

    def rect(s, b, pts, nrm, m):
        b.face([s.P(*p) for p in pts], s.t * nrm[0] + s.n * nrm[1] + Vector((0, 0, nrm[2])), m)

    def rect_w(s, b, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.rect(b, [(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, b, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.rect(b, [(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, b, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.rect(b, [(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, b, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(b, u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(b, u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(b, u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(b, u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(b, u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(b, u1, w0, w1, z0, z1, 1, m)


def skin(wall, b, s0, s1, z0, z1, holes, m, w_out=SK, w_in=0.0):
    """Face at w_out over s0..s1 x z0..z1 with rectangular holes (a, b, za, zb), each with reveals to w_in."""
    H = [(max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1), h[4] if len(h) > 4 else None) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, bb in cut + [(s1, s1)]:
            if a - u > 1e-4:
                wall.rect_w(b, u, a, za, zb, w_out, 1, m)
            u = max(u, bb)
    for (a, bb, za, zb, wb) in H:
        wi = w_in if wb is None else wb
        wall.rect_s(b, a, wi, w_out, za, zb, 1, m)
        wall.rect_s(b, bb, wi, w_out, za, zb, -1, m)
        wall.rect_z(b, a, bb, wi, w_out, zb, -1, m)
        wall.rect_z(b, a, bb, wi, w_out, za, 1, m)
        if wb is not None:
            wall.rect_w(b, a, bb, za, zb, wb, 1, m)           # back of a recessed joint


def strip(wall, a, b, za, zb, w=WG + 0.005):
    """One tall window strip: glass, spandrel glass at the floor lines, dark bronze frame, transoms, stone sill."""
    d = wall.det
    fw = 0.06
    wall.rect_w(wall.skin, a, b, za, zb, WG, 1, GLASS)
    bars = []
    for F in FLOORS[1:]:
        if za < F - 0.40 and F + 0.50 < zb:
            wall.rect_w(d, a + fw, b - fw, F - 0.40, F + 0.50, WG + 0.03, 1, SPAN)     # 3 cm proud (review fix 8)
            bars += [F - 0.40, F + 0.50]
    for F in FLOORS:
        for dz in (1.50, 3.60):                     # low transom and the high transom of each lab floor
            z = F + dz
            if za + 0.3 < z < zb - 0.3:
                bars.append(z)
    wall.box(d, a, b, w, w + 0.05, zb - fw, zb, FRAME, "FTD")                 # head
    wall.box(d, a, b, w, w + 0.05, za, za + fw, FRAME, "FTD")                 # sill frame
    wall.box(d, a, a + fw, w, w + 0.05, za + fw, zb - fw, FRAME, "FR")       # jambs
    wall.box(d, b - fw, b, w, w + 0.05, za + fw, zb - fw, FRAME, "FL")
    for z in bars:
        wall.box(d, a + fw, b - fw, w, w + 0.04, z - 0.03, z + 0.03, FRAME, "FTD")
    wall.box(wall.skin, a - 0.05, b + 0.05, WG, SK + 0.06, za - 0.12, za, STONE, "FTDLR")   # stone sill


# ------------------------------------------------------------------ exposure analysis
def area(ring):
    return 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


OBJ = {o.name: o for o in MASS.objects}
SOLIDS = []        # (name, ring ccw, base z, top z)
for vol in VOLS:
    ring = [tuple(p) for p in vol["poly"]]
    if area(ring) < 0:
        ring = ring[::-1]
    SOLIDS.append((vol["name"], ring, float(OBJ[vol["name"]]["z_base"]), float(vol["top"])))
for nm, ring, zt in LANGLEY:
    ring = [tuple(p) for p in ring]
    SOLIDS.append((nm, ring if area(ring) > 0 else ring[::-1], 0.0, zt))


def H_out(x, y):
    best = None
    for nm, ring, zb, zt in SOLIDS:
        if pip(x, y, ring):
            best = zt if best is None else max(best, zt)
    return best


STEP = 0.25
RUNS = []
for nm, ring, zb, zt in SOLIDS:
    if nm in MECH or nm.startswith("LANGLEY"):
        continue
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        e = Wall(a, b)
        if e.L < 0.3:
            continue
        pa, pc = ring[i - 1], ring[(i + 2) % n]
        conv0 = (a[0] - pa[0]) * (b[1] - a[1]) - (a[1] - pa[1]) * (b[0] - a[0]) > 0     # vertex a convex (ccw)
        conv1 = (b[0] - a[0]) * (pc[1] - b[1]) - (b[1] - a[1]) * (pc[0] - b[0]) > 0     # vertex b convex
        k = max(1, int(e.L / STEP))
        samp = []
        for j in range(k):
            s = (j + 0.5) * e.L / k
            ho = H_out(*e.xy(s, 0.35))
            if ho is None:
                gzz = min(gz(*e.xy(s, 1.0)), gz(*e.xy(s, 2.0)))
                zlo, grd = max(gzz - 0.3, zb), gzz - 0.3 >= zb
            else:
                zlo, grd = max(ho, zb), False
            samp.append((round(zlo * 20) / 20 if not grd else None, s, zlo, grd, ho is not None and ho >= zb - 0.05))
        j = 0
        while j < k:
            key = samp[j][0]
            jj = j
            while jj + 1 < k and samp[jj + 1][0] == key:
                jj += 1
            s0, s1 = j * e.L / k, (jj + 1) * e.L / k
            grd = samp[j][3]
            zlo = min(x[2] for x in samp[j:jj + 1]) if grd else samp[j][2]
            if zt - zlo > 0.25:
                RUNS.append(dict(vol=nm, a=a, b=b, L=e.L, s0=s0, s1=s1, zlo=zlo, ztop=zt, ground=grd,
                                 inner=samp[j][4], start=j == 0, end=jj == k - 1, conv0=conv0, conv1=conv1))
            j = jj + 1
print("RUNS", len(RUNS))

STATS = {"strips": 0}
U_DIR = Vector((_c, _s, 0.0))          # +u (NE) in world
V_DIR = Vector((-_s, _c, 0.0))         # +v (NW) in world

# window strips per face, as G intervals along the face (centre, width)
# review fix 1 (Google 3D head-on oblique of the court face): 12 strips 1.50 m wide on a 3.1 m module, read as 6 pairs;
# a small slot window over each pair's inner pier under the coping (as on the SW end), and a recessed vertical joint
# at each pair division (pier centres), base to coping. First strip centre 5.5 m from the S corner, last 5.1 m from NE.
SE_STRIPS = [(-414.2 + 3.1 * k, 1.50) for k in range(12)]
SE_SLOTS = [-412.65 + 6.2 * j for j in range(6)]                              # pair centres (inner piers)
SE_JOINTS = [-415.75 + 6.2 * j for j in range(7)]                             # pier centres between pairs + both ends
Z_SLOT = (30.80, 31.65)
SW_STRIPS = [(580.50, 1.50), (583.50, 1.50)]                                  # v centres on the SW end face
DOOR_U = (-406.30, -404.50)                                                  # NW egress door (pair of leaves)
Z_DOOR, Z_DOOR_HEAD = 13.98, 16.30     # sill = upper landing, 0.03+ over the DEM at the landing's NE end (13.93)


def dress(r):
    nm = r["vol"]
    wall = Wall(r["a"], r["b"])
    s0, s1, zlo, zt = r["s0"], r["s1"], r["zlo"], r["ztop"]
    nrm = wall.n
    facing_se = nrm.dot(-V_DIR) > 0.9
    facing_ne = nrm.dot(U_DIR) > 0.9
    facing_sw = nrm.dot(-U_DIR) > 0.9
    facing_nw = nrm.dot(V_DIR) > 0.9
    e0 = (SK if r["conv0"] else -SK) if r["start"] else 0.0
    e1 = (SK if r["conv1"] else -SK) if r["end"] else 0.0
    a0, a1 = s0 - e0, s1 + e1
    if nm in METAL_VOLS:
        return                                                   # massing faces carry the metal panel colour
    if nm in PARAPETS:
        if r["inner"]:
            return                                               # inner face (over a roof): plain massing face
        metal = nm == "M_UpperParSE"
        if metal:
            wall.box(wall.skin, a0, a1, 0.0, 0.05, zlo, zt, METAL, "FLR")
            wall.box(wall.skin, a0 - 0.03, a1 + 0.03, -0.48, 0.09, zt, zt + 0.04, METAL, "FBTLR")
        else:
            wall.box(wall.skin, a0, a1, 0.0, SK, zlo, zt - 0.10, STONE, "FLR")
            wall.box(wall.skin, a0 - 0.03, a1 + 0.03, -0.48, SK + 0.05, zt - 0.10, zt + 0.02, STONE, "FBTDLR")
        return
    if nm == "M_Monopitch":
        if facing_nw:                                            # stone parapet wall with a sloped top
            def zt_s(s):
                u = UV(*wall.xy(s))[0]
                return 35.75 + (34.75 - 35.75) * (u - U_STEP) / (MS["U_POCKET"] - U_STEP)
            P = [wall.P(a0, SK, zlo), wall.P(a1, SK, zlo), wall.P(a1, SK, zt_s(a1)), wall.P(a0, SK, zt_s(a0))]
            wall.skin.face(P, nrm, STONE)
            for sa, sign in ((a0, -1), (a1, 1)):
                Q = [wall.P(sa, 0, zlo), wall.P(sa, SK, zlo), wall.P(sa, SK, zt_s(sa)), wall.P(sa, 0, zt_s(sa))]
                wall.skin.face(Q, wall.t * sign, STONE)
            Q = [wall.P(a0, -0.1, zt_s(a0)), wall.P(a1, -0.1, zt_s(a1)), wall.P(a1, SK + 0.05, zt_s(a1) + 0.04),
                 wall.P(a0, SK + 0.05, zt_s(a0) + 0.04)]
            wall.skin.face(Q, (0, 0, 1), METAL)                  # metal fascia / flashing on the slope
        else:                                                    # end walls: corrugated metal cladding
            zt2 = 34.75 if facing_ne else 35.75
            wall.box(wall.skin, a0, a1, 0.0, 0.05, zlo, zt2, MROOF, "FLR")
        return
    # ---- M_Block (4 lab storeys) and M_Upper (mechanical storey)
    if nm == "M_Upper" and (facing_se or facing_ne):
        # ribbed light-grey metal panels, vertical ribs every 0.9 m
        wall.box(wall.skin, a0, a1, 0.0, 0.05, zlo, zt, METAL, "FLR")
        n = max(1, int((a1 - a0) / 0.9))
        for k in range(1, n):
            x = a0 + (a1 - a0) * k / n
            wall.box(wall.det, x - 0.04, x + 0.04, 0.05, 0.11, zlo + 0.05, zt - 0.02, METAL, "FLR")
        return
    holes = []
    if nm == "M_Block" and r["ground"]:
        g0 = UV(*wall.xy(s0))
        if facing_se:
            for (uc, wd) in SE_STRIPS:
                c = wall.s_of(*G(uc, V_SE))
                holes.append((c - wd / 2, c + wd / 2, Z_ST0, Z_ST1))
            for uc in SE_SLOTS:
                c = wall.s_of(*G(uc, V_SE))
                holes.append((c - 0.28, c + 0.28, *Z_SLOT))
            for uc in SE_JOINTS:
                c = wall.s_of(*G(uc, V_SE))
                holes.append((c - 0.05, c + 0.05, Z_GR, zt, SK - 0.04))      # 0.10 wide, 0.04 deep joint
        elif facing_sw and abs(g0[0] - U_SW) < 0.3:
            for (vc, wd) in SW_STRIPS:
                c = wall.s_of(*G(U_SW, vc))
                holes.append((c - wd / 2, c + wd / 2, Z_ST0, Z_ST1))
            c = wall.s_of(*G(U_SW, 582.0))
            holes.append((c - 0.28, c + 0.28, 30.80, 31.65))              # small top window over the pier
        elif facing_nw:
            ca, cb = wall.s_of(*G(DOOR_U[0], V_NW)), wall.s_of(*G(DOOR_U[1], V_NW))
            ca, cb = min(ca, cb), max(ca, cb)
            if s0 < ca and cb < s1:
                holes.append((ca, cb, Z_DOOR, Z_DOOR_HEAD))
                door(wall, ca, cb)
        holes = [h for h in holes if s0 + 0.3 < h[0] and h[1] < s1 - 0.3]
        for h in holes:
            ha, hb, za, zb = h[:4]
            if len(h) > 4:
                continue                                                 # recessed joint: skin only
            if zb - za > 5:
                strip(wall, ha, hb, za, zb)
                STATS["strips"] += 1
            elif za > 30:
                wall.rect_w(wall.skin, ha, hb, za, zb, WG, 1, GLASS)
                wall.box(wall.det, ha, hb, WG + 0.005, WG + 0.05, za + 0.40, za + 0.45, FRAME, "FTD")
    # stone skin above the granite (or from the visible bottom), granite base below
    zs0 = max(zlo, Z_GR) if r["ground"] else zlo
    skin(wall, wall.skin, a0, a1, zs0, zt, holes, STONE)
    wall.rect_s(wall.skin, a0, 0.0, SK, zs0, zt, -1, STONE)
    wall.rect_s(wall.skin, a1, 0.0, SK, zs0, zt, 1, STONE)
    if r["ground"] and zlo < Z_GR:
        x0 = a0 - (0.03 if r["start"] and r["conv0"] else 0.0)
        x1 = a1 + (0.03 if r["end"] and r["conv1"] else 0.0)
        wall.box(wall.skin, x0, x1, 0.0, SK + 0.03, zlo, Z_GR - 0.06, GRANITE, "FLR")
        wall.box(wall.skin, x0 - 0.01, x1 + 0.01, 0.0, SK + 0.05, Z_GR - 0.06, Z_GR, GRANITE, "FTLR")   # cap
    u_mid = UV(*wall.xy((s0 + s1) / 2))[0]
    if nm == "M_Block" and r["ground"] and zt > Z_BAND[1] and (
            facing_se or (facing_sw and u_mid < U_SW + 0.5) or (facing_nw and u_mid < U_SW2)):
        if True:
            wall.box(wall.skin, a0 - 0.04 * r["start"], a1 + 0.04 * r["end"], 0.0, SK + 0.07, *Z_BAND, STONE, "FTDLR")


# ------------------------------------------------------------------ NW egress door + stair (ENTRANCE)
ENT = mb("ENTRANCE")
RAILS = MB()


def door(wall, a, b):
    """Pair of painted metal leaves on the skin recess, dark bronze frame, light, small metal canopy."""
    wd = 0.02
    wall.rect_w(wall.skin, a, b, Z_DOOR, Z_DOOR_HEAD, wd, 1, METAL)
    d = wall.det
    m = (a + b) / 2
    for x0, x1 in ((a, a + 0.07), (b - 0.07, b), (m - 0.02, m + 0.02)):
        wall.box(d, x0, x1, wd, wd + 0.06, Z_DOOR, Z_DOOR_HEAD, FRAME, "FLR")
    wall.box(d, a, b, wd, wd + 0.06, Z_DOOR_HEAD - 0.07, Z_DOOR_HEAD, FRAME, "FD")
    wall.box(d, a + 0.15, b - 0.15, wd, wd + 0.04, Z_DOOR + 1.55, Z_DOOR + 2.05, GLASS, "F")   # vision lites
    for x in (m - 0.35, m + 0.35):                                                            # panic bars
        wall.box(d, x - 0.28, x + 0.28, wd + 0.04, wd + 0.09, Z_DOOR + 0.98, Z_DOOR + 1.04, FRAME, "FTD")
    wall.box(d, a - 0.25, b + 0.25, 0.0, SK + 0.95, Z_DOOR_HEAD + 0.35, Z_DOOR_HEAD + 0.45, METAL, "FTDLR")  # canopy
    wall.box(d, m - 0.12, m + 0.12, SK, SK + 0.12, Z_DOOR_HEAD + 0.55, Z_DOOR_HEAD + 0.80, FRAME, "FTDLR")   # light
    wall.box(ENT, a, b, 0.0, SK, Z_DOOR - 0.4, Z_DOOR, STONE, "T")                                         # threshold


# Stair along the NW face, from the Tennyson Ave sidewalk up to the door landing; 2.0 m wide between the wall and an
# open side rail (Street View). Review fix 3: re-fitted to the DEM (bilinear max across the band, see
# renders/review/stair_grade.py) so every tread is >= 0.03 over the ground: flight 1 of 6 risers x 0.145 from the
# sidewalk (11.45 at u -422.45), mid landing 12.32 on the DEM plateau (u -420.95..-417.2, DEM max 11.83..12.28),
# flight 2 of 10 risers x 0.166, upper landing at the door sill over u -414.5..-403.7. A stone cheek wall runs on the
# open side where the stair stands > 0.4 m over the grade.
SW_W0, SW_W1 = V_NW + SK, V_NW + SK + 2.0         # stair band in v
FLIGHTS = [(-422.45, 11.45, 6, 0.30, 12.32), (-417.20, 12.32, 10, 0.30, Z_DOOR)]
LANDINGS = [(-422.45 + 5 * 0.30, -417.20, 12.32), (-417.20 + 9 * 0.30, -403.70, Z_DOOR)]
CHEEK = 0.25


def gbox(b, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
    """Axis-aligned box in grid G."""
    w = Wall(G(u0, v0), G(u1, v0), "G")             # s = u - u0, w = v0 - v  (outward = -v)
    w.box(b, 0.0, u1 - u0, -(v1 - v0), 0.0, z0, z1, m, sides)


for (u0, z0, nr, tr, z1) in FLIGHTS:
    rise = (z1 - z0) / nr                           # treads k = 0 .. nr-2; the landing after it is the last rise
    ue = u0 + tr * (nr - 1)
    for k in range(nr - 1):
        ua = u0 + tr * k
        zb = min(gz(*G(ua, SW_W0 + 1.0)), z0) - 0.6
        gbox(ENT, ua, ue, SW_W0, SW_W1, zb, z0 + rise * (k + 1), STONE, "FBTDL")
for (ua, ub, z) in LANDINGS:
    zb = min(gz(*G(ua, SW_W0 + 1.0)), gz(*G(ua, SW_W1)), z) - 0.6
    gbox(ENT, ua, ub, SW_W0, SW_W1, zb, z, STONE, "FBTDLR")
# cheek wall on the open (NW) side of flight 2 and the high SW part of the upper landing: stepped with the treads,
# 0.30 over the walking surface (the lower stair and the landing's NE half sit within 0.4 m of the grade)
u0, z0, nr, tr, z1 = FLIGHTS[1]
rise = (z1 - z0) / nr
for k in range(nr - 1):
    ua = u0 + tr * k
    gbox(ENT, ua, ua + tr, SW_W1 - CHEEK, SW_W1, z0 + rise * (k + 1), z0 + rise * (k + 1) + 0.30, STONE, "FBTLR")
gbox(ENT, u0 + tr * (nr - 1), -410.0, SW_W1 - CHEEK, SW_W1, z1, z1 + 0.30, STONE, "FBTLR")
# low cheek wall on the open (NW) side of both flights, and rails: wall rail + open-side rail (cm_collide 0)
for (u0, z0, nr, tr, z1) in FLIGHTS:
    ue = u0 + tr * (nr - 1)
    for vv, off in ((SW_W0 + 0.08, 0.0), (SW_W1 - 0.08, 0.0)):
        p0 = Vector((*G(u0 - 0.30, vv), z0 + 0.90))
        p1 = Vector((*G(ue + 0.30, vv), z1 + 0.90))
        side = V_DIR * 0.025
        up = Vector((0, 0, 0.025))
        RAILS.face([p0 - side + up, p1 - side + up, p1 + side + up, p0 + side + up], (0, 0, 1), METAL)
        RAILS.face([p0 - side - up, p1 - side - up, p1 - side + up, p0 - side + up], -V_DIR, METAL)
        RAILS.face([p0 + side - up, p1 + side - up, p1 + side + up, p0 + side + up], V_DIR, METAL)
        for (uu, zz) in ((u0 - 0.10, z0), (ue + 0.10, z1), ((u0 + ue) / 2, (z0 + z1) / 2)):
            gbox(RAILS, uu - 0.025, uu + 0.025, vv - 0.025, vv + 0.025, zz, zz + 0.92, METAL, "FBLR")
# railing along the open side of the upper landing's NE end (Street View: rail at the head of the stair)
gbox(RAILS, -405.0, -403.75, SW_W1 - 0.1, SW_W1 - 0.05, Z_DOOR + 0.92, Z_DOOR + 0.97, METAL, "FBTDLR")
for uu in (-405.0, -403.8):
    gbox(RAILS, uu, uu + 0.05, SW_W1 - 0.1, SW_W1 - 0.05, Z_DOOR, Z_DOOR + 0.92, METAL, "FBLR")
# guard rail on the cheek wall along the high part of the upper landing
ua = FLIGHTS[1][0] + FLIGHTS[1][3] * (FLIGHTS[1][2] - 1)
gbox(RAILS, ua, -410.0, SW_W1 - 0.15, SW_W1 - 0.10, Z_DOOR + 0.92, Z_DOOR + 0.97, METAL, "FBTDLR")
for uu in (ua + 0.1, (ua - 410.0) / 2, -410.1):
    gbox(RAILS, uu - 0.025, uu + 0.025, SW_W1 - 0.15, SW_W1 - 0.10, Z_DOOR + 0.30, Z_DOOR + 0.92, METAL, "FBLR")


# ------------------------------------------------------------------ dress every run
for r in RUNS:
    dress(r)

# downspouts (round white pipes in Street View): SW end face beside the strips, two on the SE face
DET = mb("WINDOW_DETAIL")
# review fix 2: the SE pipes stand on piers only, at two of the pair-division joints, from the granite cap up
for (uc, vc, z0, z1, ax) in ((U_SW, 578.70, 16.20, 31.70, "u"), (U_SW, 585.40, Z_GR, 31.70, "u"),
                             (SE_JOINTS[1], V_SE, Z_GR, 31.70, "v"), (SE_JOINTS[-1], V_SE, Z_GR, 31.70, "v")):
    if ax == "u":
        u0, u1, v0, v1 = uc - SK - 0.18, uc - SK - 0.04, vc - 0.07, vc + 0.07
    else:
        u0, u1, v0, v1 = uc - 0.07, uc + 0.07, vc - SK - 0.18, vc - SK - 0.04
    gbox(DET, u0, u1, v0, v1, z0, z1, METAL, "FBLRD")


# ------------------------------------------------------------------ service-court air-intake kiosk (SE)
# Stone box with two grey louvre panels per face under a flat metal cap; lidar top 17.3 over u -392.3..-387.8,
# v 567.6..571.2 (5 m off the SE face; Street View from the court's Tennyson end).
KU0, KU1, KV0, KV1 = -392.30, -387.80, 567.60, 571.20
kz = min(gz(*G(u, v)) for u in (KU0, KU1) for v in (KV0, KV1)) - 0.5
KI = mb("FACADE_SE")
gbox(KI, KU0, KU1, KV0, KV1, kz, 15.75, STONE, "FBLRT")
gbox(KI, KU0 + 0.08, KU1 - 0.08, KV0 + 0.08, KV1 - 0.08, 15.75, 17.12, METAL, "FBLR")
gbox(KI, KU0 - 0.05, KU1 + 0.05, KV0 - 0.05, KV1 + 0.05, 17.12, 17.30, METAL, "FBTDLR")
for k in range(7):                                   # louvre blades on all four sides
    z = 15.90 + 0.18 * k
    gbox(DET, KU0 + 0.02, KU1 - 0.02, KV0 + 0.02, KV0 + 0.08, z, z + 0.06, METAL, "FT")
    gbox(DET, KU0 + 0.02, KU1 - 0.02, KV1 - 0.08, KV1 - 0.02, z, z + 0.06, METAL, "BT")
    gbox(DET, KU0 + 0.02, KU0 + 0.08, KV0 + 0.02, KV1 - 0.02, z, z + 0.06, METAL, "LT")
    gbox(DET, KU1 - 0.08, KU1 - 0.02, KV0 + 0.02, KV1 - 0.02, z, z + 0.06, METAL, "RT")
for uc in ((KU0 + KU1) / 2,):                         # mullion between the two panels on the long faces
    gbox(DET, uc - 0.05, uc + 0.05, KV0 - 0.01, KV0 + 0.08, 15.75, 17.12, METAL, "FLR")
    gbox(DET, uc - 0.05, uc + 0.05, KV1 - 0.08, KV1 + 0.01, 15.75, 17.12, METAL, "BLR")
gbox(DET, KU0 - 0.01, KU0 + 0.08, (KV0 + KV1) / 2 - 0.05, (KV0 + KV1) / 2 + 0.05, 15.75, 17.12, METAL, "LFB")
gbox(DET, KU1 - 0.08, KU1 + 0.01, (KV0 + KV1) / 2 - 0.05, (KV0 + KV1) / 2 + 0.05, 15.75, 17.12, METAL, "RFB")


# ================================================================== ROOFS
RF = mb("ROOFS")
# louvred mechanical screen: horizontal blades on its outer (SE / SW) faces, posts every ~3 m
for k in range(12):
    z = Z_ROOF4 + 0.95 + 0.30 * k                    # above the 32.62 parapet, up to 36.3
    if z + 0.08 > 36.38:
        break
    gbox(DET, MS["U_SCREEN_SW"], -377.20, 577.12, 577.20, z, z + 0.08, METAL, "FTD")
    gbox(DET, MS["U_SCREEN_SW"] - 0.08, MS["U_SCREEN_SW"], 577.20, 588.00, z, z + 0.08, METAL, "LTD")
for k in range(15):
    u = MS["U_SCREEN_SW"] + (-377.20 - MS["U_SCREEN_SW"]) * k / 14
    gbox(DET, u - 0.05, u + 0.05, 577.05, 577.20, Z_ROOF4, 36.40, METAL, "FLR")
# five lab exhaust stacks along the duct bank (lidar: 1 m clusters at 39.8-40.0, v 580.3-581.5), banded caps
for uc in (-409.5, -403.0, -396.2, -389.9, -383.3):
    gbox(RF, uc - 0.45, uc + 0.45, 580.45, 581.35, Z_ROOF4, 39.75, METAL, "FBLR")
    gbox(RF, uc - 0.52, uc + 0.52, 580.38, 581.42, 39.75, 39.92, METAL, "FBLRTD")
    gbox(RF, uc - 0.52, uc + 0.52, 580.38, 581.42, 37.60, 37.72, METAL, "FBLRTD")
for (u0, u1) in ((-413.0, -410.0), (-409.5, -406.5), (-403.0, -399.6), (-389.5, -386.6), (-382.0, -379.5)):
    for k in range(5):
        z = 32.9 + 0.22 * k
        gbox(DET, u0 + 0.2, u1 - 0.2, 577.97, 578.05, z, z + 0.08, METAL, "FT")
for k in range(4):                                   # M_AHU_5 (behind the duct bank): intake louvres above it
    z = 34.98 + 0.17 * k
    gbox(DET, -416.8, -413.4, 579.42, 579.50, z, z + 0.07, METAL, "FT")
# exhaust unit on the NE step: fan stack to the 40.0 returns
w = Wall(G(-383.0, 584.8), G(-382.2, 584.8), "ROOF")
w.box(RF, 0.0, 0.8, -0.8, 0.0, 39.60, 40.00, METAL, "FBLRT")
gbox(RF, -383.20, -382.60, 585.20, 585.80, 39.60, 40.55, METAL, "FBLRT")     # flue (40.6 returns)
# roof hatches, drains and vents on the membrane roofs (top-down: small light boxes)
# review fix 7: hatches lowered to 0.25 m (the lidar is flat where they stood 0.55 proud); the (-405, 596.5) hatch
# is replaced by the real 1 x 2 m roof item at u -406..-405, v 584..586 (returns 37.4-38.0)
for (uc, vc, z0) in ((-394.0, 589.0, 36.85), (-386.0, 588.0, 36.25), (-378.5, 595.5, 31.90),
                     (-410.0, 597.0, 36.85)):              # the SW-strip hatch is dropped (the screen moved onto it)
    gbox(RF, uc - 0.45, uc + 0.45, vc - 0.45, vc + 0.45, z0, z0 + 0.25, METAL, "FBLRT")
gbox(RF, -406.0, -405.0, 584.0, 586.0, 36.85, 37.95, METAL, "FBLRT")
# metal copings on the penthouse and the NE step (light-grey flashing)
for (nm, z) in (("M_Penthouse", 38.68), ("M_PenthouseLegW", 38.68), ("M_PenthouseLegM", 38.45),
                ("M_PenthouseLegE", 38.45), ("M_UpperE", 36.25)):
    vol = next(v for v in VOLS if v["name"] == nm)
    ring = vol["poly"]
    gs = [UV(*p) for p in ring]
    u0, u1 = min(g[0] for g in gs), max(g[0] for g in gs)
    v0, v1 = min(g[1] for g in gs), max(g[1] for g in gs)
    for (a, b, c, d) in ((u0, u1, v0, v0 + 0.25), (u0, u1, v1 - 0.25, v1), (u0, u0 + 0.25, v0, v1), (u1 - 0.25, u1, v0, v1)):
        gbox(RF, a - 0.03, b + 0.03, c - 0.03, d + 0.03, z, z + 0.12, METAL, "FBLRT")


# ------------------------------------------------------------------ emit
def coll(name):
    full = f"{TOP}_{name}"
    c = bpy.data.collections.get(full)
    if c is None:
        c = bpy.data.collections.new(full)
        top_coll.children.link(c)
    return c


for key, b in BUILD.items():
    if not b.f:
        continue
    cname = key
    if key.startswith("FACADE_ROOF") or key == "FACADE_G":
        cname = "ROOFS"
    o = bpy.data.objects.new(f"F_{key}", b.mesh(f"F_{key}"))
    coll(cname).objects.link(o)
    if key == "WINDOW_DETAIL":
        o["cm_collide"] = 0
o = bpy.data.objects.new("F_Rails", RAILS.mesh("F_Rails"))
o["cm_collide"] = 0
coll("RAIL_DETAIL").objects.link(o)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all(ch)
    return out


def box_uvs():
    done = set()
    for o in _all(top_coll):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3 = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3 @ p.normal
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

dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top_coll] + list(top_coll.children):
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
print("TRIS", total, json.dumps(tris), "STRIPS", STATS["strips"])
mats = sorted({m.name for o in _all(top_coll) if o.type == "MESH" for m in o.data.materials if m})
print("MATERIALS", len(mats), mats)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
