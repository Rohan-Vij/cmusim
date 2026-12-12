# Clapp Hall (University of Pittsburgh, 1956, Trautwein & Howard): PASS 2, facades and roofs. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/clapp_hall.blend \
#       --python blender/reference/clapp_hall/src/facades.py
# 1. re-execs massing.py in-process (rebuilds CLAPP_HALL_MASSING; no verify / save), then
#    - splits M_Pavilion into M_Pavilion_Base (ground -> 13.1, plan notched by the three 0.9 m deep portal door
#      recesses) and M_Pavilion (13.1 -> 16.57, the full rectangle, so the roof the lidar saw is unchanged),
#    - turns M_WWing_Glass into the sloped skylight (26.2 at v 557.3 down to 24.95 at v 559.4, glass top);
# 2. finds every exposed wall run automatically: for each massing edge, the height of whatever is just outside
#    (another volume's roof, Langley Hall, or the ground) gives the visible strip of that wall;
# 3. dresses each run: a limestone skin 0.20 m proud of the lidar wall line with real recessed openings (glass on
#    the massing plane, 0.17 m reveals), stone sills, aluminium lites, the storey bands seen in Street View, a
#    base course, a string course at the plinth roof, parapets with copings; the tower's top storey is the grey
#    ribbed metal penthouse; the greenhouse and skylight cores are glass;
# 4. the Fifth Ave portal (custom), front steps, lanterns, rails, the GEORGE HUBBARD CLAPP inscription;
# 5. box UVs (1 unit = 1 m), triangle report, lidar check, save.
#
# Imagery (reference only, nothing saved or traced): Street View Oct 2024 on Fifth Ave in front of the forecourt
# (portal, pavilion, SE faces of both wings, tower penthouse), Sep 2022 on Tennyson Ave (SW plinth and W wing),
# Aug 2021 on Ruskin Ave (NE face of the E wing and the tower, 4 exhaust stacks); Google 3D top-down.
# Frames: grid G (massing.py) x = u cos - v sin, y = u sin + v cos, TH = 43.2 deg. Every wall run has its own
# frame: s along the edge (CCW ring order), w outward (w = 0 on the massing / lidar wall), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "clapp_hall", "CLAPP_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py", encoding="utf-8").read(), MS)       # fresh massing (no verify / save)
G, rectG, rectW = MS["G"], MS["rectG"], MS["rectW"]
VOLS = MS["V"]
MASS = bpy.data.collections[TOP + "_MASSING"]
top_coll = bpy.data.collections[TOP]

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------ constants (NOTES.md "Facades")
SK = 0.20                 # limestone skin, proud of the lidar wall line
WG = 0.03                 # glass plane (in front of the massing wall)
Z_FLOOR = 9.30            # ground floor / portal landing (DEM 9.2-9.3 at the front wall)
Z_PH = 27.60              # tower: limestone up to here, grey ribbed metal penthouse above (Street View, 5 storeys)
# Langley Hall's bridge (its own hero) lands on the tower's NW face over u -373.0..-363.1 from its soffit at 15.0 up:
# no Clapp facade there above Z_BRIDGE; below it the wall stands over the service drive and gets the skin.
LANGLEY = rectG(-373.0, -363.1, 561.8, 572.0)
Z_BRIDGE = 15.0
PARAPET = {"M_PlinthW": 0.30, "M_PlinthSW": 0.30, "M_PlinthE": 0.30, "M_PlinthSE": 0.30, "M_Pavilion": 0.30,
           "M_Portal": 0.30, "M_WWing_Step": 1.00, "M_EWing": 1.05, "M_WWing": 0.45, "M_WWing_Ridge": 0.30,
           "M_Tower": 0.15, "M_TowerTop": 0.15, "M_TowerTopN": 0.15, "M_StackHousing": 0.10}
TOWER = {"M_Tower", "M_TowerTop", "M_TowerTopN"}
GLASSY = {"M_EWing_CoreN_W", "M_EWing_CoreN", "M_EWing_RidgeN"}      # only the E wing's N bay is a greenhouse
SKIP = {"M_PlinthW_Unit", "M_WWing_Glass", "M_EWing_RidgeS"} | {f"M_Stack_{k}" for k in range(4)}

LIME, MEMB, METAL, DARK = "MAT_Limestone", "MAT_RoofMembrane", "MAT_MetalPanel", "MAT_MetalDark"
GLASS, FRAME, VAULT, PANEL = "MAT_Glass", "MAT_MullionSilver", "MAT_SkylightVaultGlass", "MAT_WhitePanel"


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


mat(LIME, (0.72, 0.64, 0.50), 0.85)               # textured Indiana limestone (massing.py colour)
mat(METAL, (0.74, 0.73, 0.70), 0.50, 0.3)         # grey ribbed penthouse cladding, rooftop housing, units
mat(GLASS, (0.16, 0.19, 0.21), 0.08, 0.25)        # window glass (shared name)
mat(FRAME, (0.80, 0.81, 0.80), 0.35, 0.7)         # aluminium windows, stainless doors, rails (shared name)
mat(VAULT, (0.55, 0.64, 0.66), 0.10, 0.10)        # greenhouse / skylight glazing (light; night lighting by name)
mat(PANEL, (0.88, 0.88, 0.86), 0.50)              # light spandrel panels, penthouse panel strips (shared name)


# ------------------------------------------------------------------ massing tweaks (lidar roof unchanged)
def prism(name, ring, z0, z1, wallmat=LIME, topmat=MEMB, top_z=None):
    """Closed prism; top_z(x, y) optionally slopes the top."""
    area = 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
    if area < 0:
        ring = ring[::-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    tp = [bm.verts.new((x, y, top_z(x, y) if top_z else z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(tp)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], tp[(i + 1) % n], tp[i]))
    mats = [wallmat] + ([topmat] if topmat != wallmat else [])
    ft.material_index = mats.index(topmat)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    MASS.objects.link(ob)
    return ob


P_X0, P_X1, P_Y0, P_Y1 = -655.0, -640.0, 111.5, 138.5
Z_PAV, Z_PORTAL, Z_PORTAL_FRONT = 16.57, 17.54, 18.20
DOOR_Y = 112.40                                   # door plane: 0.9 m behind the front wall (1.1 m behind the skin)
Z_OPEN = 13.10                                    # head of the three portal openings (Street View: ~3.8 m)
OPEN_X = [(-652.0 + 3.3 * k, -650.1 + 3.3 * k) for k in range(3)]      # 1.9 m openings, 1.4 m inner piers
PIER_X = [(-653.0, -652.0), (-650.1, -648.7), (-646.8, -645.4), (-643.5, -642.5)]
zb_pav = MS["ground_min"](rectW(P_X0, P_X1, P_Y0, P_Y1)) - 1.0
notched = [(P_X0, P_Y0)]
for a, b in OPEN_X:
    notched += [(a, P_Y0), (a, DOOR_Y), (b, DOOR_Y), (b, P_Y0)]
notched += [(P_X1, P_Y0), (P_X1, P_Y1), (P_X0, P_Y1)]
prism("M_Pavilion_Base", notched, zb_pav, Z_OPEN)
prism("M_Pavilion", rectW(P_X0, P_X1, P_Y0, P_Y1), Z_OPEN, Z_PAV)
# the W wing's north-light glass slope (M_WWing_Glass) is built by massing.py with its ridged top
_s, _c = math.sin(math.radians(MS["TH"])), math.cos(math.radians(MS["TH"]))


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


def compass(n):
    h = math.degrees(math.atan2(n.x, n.y)) % 360
    return ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][int((h + 22.5) // 45) % 8]


def skin(wall, b, s0, s1, z0, z1, holes, m, w_out=SK, w_in=0.0):
    """Face at w_out over s0..s1 x z0..z1 with rectangular holes (a, b, za, zb), each with reveals to w_in."""
    H = [(max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)) for h in holes]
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
    for (a, bb, za, zb) in H:
        wall.rect_s(b, a, w_in, w_out, za, zb, 1, m)
        wall.rect_s(b, bb, w_in, w_out, za, zb, -1, m)
        wall.rect_z(b, a, bb, w_in, w_out, zb, -1, m)
        wall.rect_z(b, a, bb, w_in, w_out, za, 1, m)


def lites(wall, a, b, za, zb, nx, ny, w=WG + 0.005, fw=0.07, mw=0.05):
    """Aluminium frame + muntins on a window a..b x za..zb (non-colliding detail)."""
    d = wall.det
    wall.box(d, a, b, w, w + 0.06, zb - fw, zb, FRAME, "FTD")
    wall.box(d, a, b, w, w + 0.06, za, za + fw, FRAME, "FTD")
    wall.box(d, a, a + fw, w, w + 0.06, za + fw, zb - fw, FRAME, "FR")
    wall.box(d, b - fw, b, w, w + 0.06, za + fw, zb - fw, FRAME, "FL")
    for k in range(1, nx):
        x = a + (b - a) * k / nx
        wall.box(d, x - mw / 2, x + mw / 2, w, w + 0.04, za + fw, zb - fw, FRAME, "FLR")
    for k in range(1, ny):
        z = za + (zb - za) * k / ny
        wall.box(d, a + fw, b - fw, w, w + 0.04, z - mw / 2, z + mw / 2, FRAME, "FTD")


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
    nm = vol["name"]
    ring = [tuple(p) for p in vol["poly"]]
    if area(ring) < 0:
        ring = ring[::-1]
    zb0 = zb_pav if nm == "M_Pavilion" else float(OBJ[nm]["z_base"])      # the pair Base + M_Pavilion as one
    SOLIDS.append((nm, ring, zb0, float(vol["top"])))
# the pavilion split: H() sees the full rectangle; the generic pass skips its front (custom portal below)
SOLIDS.append(("LANGLEY", [tuple(p) for p in LANGLEY], 0.0, 35.0))


def H_out(x, y):
    best = None
    for nm, ring, zb, zt in SOLIDS:
        if pip(x, y, ring):
            best = zt if best is None else max(best, zt)
    return best


def H_in_above(x, y, ztop):
    """Is there a volume over (x, y) that continues above ztop (stacked on or overlapping this one)?"""
    for nm, ring, zb, zt in SOLIDS:
        if zb <= ztop + 0.1 and zt > ztop + 0.1 and pip(x, y, ring):
            return True
    return False


STEP = 0.25
RUNS = []
for nm, ring, zb, zt in SOLIDS:
    if nm in SKIP or nm == "LANGLEY":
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
            if pip(*e.xy(s, 0.35), LANGLEY):                     # under Langley's bridge: dress up to its soffit
                gzz = min(gz(*e.xy(s, 1.0)), gz(*e.xy(s, 2.0)))
                samp.append(("L", s, max(gzz - 0.3, zb), True))
                continue
            ho = H_out(*e.xy(s, 0.35))
            if ho is None:
                gzz = min(gz(*e.xy(s, 1.0)), gz(*e.xy(s, 2.0)))
                zlo, grd = max(gzz - 0.3, zb), gzz - 0.3 >= zb
            else:
                zlo, grd = max(ho, zb), False
            samp.append((round(zlo * 20) / 20 if not grd else None, s, zlo, grd))
        # group: ground samples together, roof samples by their height
        j = 0
        while j < k:
            key = samp[j][0]
            jj = j
            while jj + 1 < k and samp[jj + 1][0] == key:
                jj += 1
            s0, s1 = j * e.L / k, (jj + 1) * e.L / k
            grd = samp[j][3]
            zlo = min(x[2] for x in samp[j:jj + 1]) if grd else samp[j][2]
            ztr = min(zt, Z_BRIDGE) if key == "L" else zt
            if ztr - zlo > 0.25:
                RUNS.append(dict(vol=nm, a=a, b=b, L=e.L, s0=s0, s1=s1, zlo=zlo, ztop=ztr, ground=grd,
                                 start=j == 0, end=jj == k - 1, conv0=conv0, conv1=conv1))
            j = jj + 1
print("RUNS", len(RUNS))

# ------------------------------------------------------------------ window bands (absolute z, Street View)
# A: ground storey (sill 10.25, head 12.05, 1.35 wide, 3x3 lites); B: two storeys over the plinth roof, one tall
# bay per 3.4 m: lower window 13.55-15.55, light spandrel to 16.65, upper window to 18.65 (Ruskin Ave, both
# wings); C / D: storeys 4 and 5 (tower windows 1.3 x 2.1; small 1.0 m attic windows on the W wing tiers).
WIN = 0
STATS = {"windows": 0}


def bays(L, spacing, width, margin=0.55):
    n = int(round((L - 2 * margin) / spacing))
    while n > 0 and (L - 2 * margin) / n < width + 0.7:
        n -= 1
    return [margin + (L - 2 * margin) * (k + 0.5) / n for k in range(n)] if n > 0 else []


def dress(r):
    """Limestone skin, openings, courses and parapet for one exposed wall run."""
    nm = r["vol"]
    wall = Wall(r["a"], r["b"])
    s0, s1, zlo, zt = r["s0"], r["s1"], r["zlo"], r["ztop"]
    tower = nm in TOWER
    # skin extents: + SK at convex corners, - SK at concave corners, flush elsewhere (end caps close it)
    e0 = (SK if r["conv0"] else -SK) if r["start"] else 0.0
    e1 = (SK if r["conv1"] else -SK) if r["end"] else 0.0
    a0, a1 = s0 - e0, s1 + e1
    sm = (s0 + s1) / 2
    inner_cont = H_in_above(*wall.xy(sm, -0.5), zt)
    ph = 0.0 if inner_cont else PARAPET.get(nm, 0.35)
    if nm in GLASSY:                                            # greenhouse walls: glazing on the massing wall
        L = s1 - s0
        n = max(1, int(round(L / 1.2)))
        if nm != "M_EWing_RidgeN" and zt - 0.6 > zlo + 0.1:      # N bay: limestone up to 0.6 m below the eaves
            wall.box(wall.skin, a0, a1, 0.0, SK, zlo, zt - 0.6, LIME, "FTLR")
            wall.box(wall.skin, a0 - 0.03, a1 + 0.03, 0.0, SK + 0.05, zt - 0.72, zt - 0.6, LIME, "FTDLR")
            zlo = zt - 0.6
        wall.rect_w(wall.skin, s0, s1, zlo, zt, WG, 1, VAULT)
        for k2 in range(n + 1):
            x = s0 + L * k2 / n
            wall.box(wall.det, max(s0, x - 0.04), min(s1, x + 0.04), WG, WG + 0.08, zlo, zt, FRAME, "FLR")
        wall.box(wall.det, s0, s1, WG, WG + 0.08, zt - 0.08, zt, FRAME, "FTD")
        wall.box(wall.det, s0, s1, WG, WG + 0.08, zlo, zlo + 0.35, FRAME, "FTD")
        return
    if nm == "M_StackHousing":
        wall.box(wall.skin, a0, a1, 0.0, 0.05, zlo, zt, METAL, "F")
        wall.box(wall.det, a0, a1, -0.2, 0.08, zt, zt + ph, METAL, "FTB")
        return
    zsplit = Z_PH if tower else 99.0
    holes = []
    L = s1 - s0
    # ---- openings by band
    def put(width, za, zb, nx, ny, spacing, spandrel=None):
        nonlocal holes
        for c in bays(L, spacing, width):
            c = s0 + c
            a, b = c - width / 2, c + width / 2
            if r["ground"] and max(gz(*wall.xy(c, 1.5)), gz(*wall.xy(c, 3.0))) > za - 0.45:
                continue                                        # buried by the slope (NW / N corner)
            holes.append((a, b, za, zb))
            wall.rect_w(wall.skin, a, b, za, zb, WG, 1, GLASS)
            if spandrel:
                for (sa, sb) in spandrel:
                    wall.rect_w(wall.det, a, b, sa, sb, WG + 0.02, 1, PANEL)
                lites(wall, a, b, za, spandrel[0][0], nx, ny)
                lites(wall, a, b, spandrel[-1][1], zb, nx, ny)
            else:
                lites(wall, a, b, za, zb, nx, ny)
            wall.box(wall.skin, a - 0.08, b + 0.08, WG, SK + 0.07, za - 0.10, za, LIME, "FTDLR")   # stone sill
            STATS["windows"] += 1
    ok = lambda za, zb: zlo <= za - 0.45 and zb + 0.45 <= min(zt, zsplit)
    if ok(10.25, 12.05):
        put(1.35, 10.25, 12.05, 3, 3, 3.4)
    if zlo <= 13.1 and zt >= 19.3 and ok(13.55, 18.65):
        put(1.45, 13.55, 18.65, 3, 4, 3.4, spandrel=[(15.55, 16.65)])
    elif zlo <= 13.3 and ok(13.55, 15.55):
        put(1.35, 13.55, 15.55, 3, 3, 3.4)
    if tower:
        ne = wall.n.dot(Vector((_c, _s, 0.0))) > 0.9                # Ruskin Ave face: 3 narrow openings per storey
        tw, tsp = (1.0, max(3.6, (L - 1.1) / 3)) if ne else (1.30, 3.6)
        if ok(20.90, 23.00):
            put(tw, 20.90, 23.00, 1 if ne else 2, 3, tsp)
        if ok(24.50, 26.60):
            put(tw, 24.50, 26.60, 1 if ne else 2, 3, tsp)
    else:
        if ok(21.40, 22.90):
            put(1.05, 21.40, 22.90, 2, 2, 3.4)
        if zlo <= 24.0 and ok(25.00, 26.15):
            put(1.00, 25.00, 26.15, 2, 2, 3.4)
    # ---- skin, limestone below zsplit, metal penthouse above
    zl_top = min(zt, zsplit)
    if zl_top > zlo:
        skin(wall, wall.skin, a0, a1, zlo, zl_top, holes, LIME)
        wall.rect_s(wall.skin, a0, 0.0, SK, zlo, zl_top, -1, LIME)          # end caps
        wall.rect_s(wall.skin, a1, 0.0, SK, zlo, zl_top, 1, LIME)
    if zt > zsplit:
        zp0 = max(zlo, zsplit)
        wall.rect_w(wall.skin, a0, a1, zp0, zt, 0.06, 1, METAL)
        wall.rect_s(wall.skin, a0, 0.0, 0.06, zp0, zt, -1, METAL)
        wall.rect_s(wall.skin, a1, 0.0, 0.06, zp0, zt, 1, METAL)
        if zlo < zsplit:                                         # limestone cornice under the penthouse
            wall.box(wall.skin, a0 - 0.05, a1 + 0.05, 0.0, SK + 0.12, zsplit - 0.30, zsplit, LIME, "FTDLR")
    # ---- base course, string course
    if r["ground"]:
        wall.box(wall.skin, a0 - (0.08 if r["start"] and r["conv0"] else 0), a1 + (0.08 if r["end"] and r["conv1"] else 0),
                 0.0, SK + 0.08, zlo, 9.75, LIME, "FTLR")
    if zlo < 12.2 and zt > 13.5:
        wall.box(wall.skin, a0, a1, 0.0, SK + 0.10, 12.55, 12.85, LIME, "FTDLR")
    # ---- parapet / coping
    if ph > 0:
        cm = METAL if (tower or zt > zsplit) else LIME
        if cm == LIME and ph >= 0.25:
            wall.box(wall.skin, a0, a1, -0.30, SK, zt, zt + ph - 0.10, LIME, "FBLR")
            wall.box(wall.skin, a0 - 0.04, a1 + 0.04, -0.34, SK + 0.06, zt + ph - 0.10, zt + ph, LIME, "FBTDLR")
        else:
            wall.box(wall.skin, a0, a1, -0.25, 0.10, zt, zt + ph, cm, "FBTLR")


for r in RUNS:
    if r["vol"] == "M_Pavilion" and abs(r["a"][1] - P_Y0) < 0.01 and abs(r["b"][1] - P_Y0) < 0.01:
        continue                                                 # the Fifth Ave front: custom below
    if r["vol"] == "M_Portal" and abs(r["a"][1] - P_Y0) < 0.01 and abs(r["b"][1] - P_Y0) < 0.01:
        continue
    dress(r)

# ---- penthouse panel strips: once per tower face, continuous over the 30.41 ledge split (Street View: ribs, no
#      windows). (a, b) in grid G, bottom, top; each strip starts above whatever roof is in front of it.
T_U0, T_U1, T_V0, T_V1, V_NW = -377.0, -359.2, 543.9, 560.1, 561.8
for (ga, gb, zb_, zt_) in (((T_U0, T_V0), (T_U1, T_V0), Z_PH + 0.3, 32.3),            # SE
                           ((T_U1, T_V0), (T_U1, V_NW), Z_PH + 0.3, 32.3),            # NE
                           ((T_U0, T_V1), (T_U0, T_V0), Z_PH + 0.3, 32.3),            # SW
                           ((T_U1, V_NW), (-363.3, V_NW), Z_PH + 0.3, 32.3),          # NW, N corner (full height)
                           ((-363.3, T_V1), (T_U0, T_V1), 30.41 + 0.3, 32.3)):        # NW, above the ledge
    wl = Wall(G(*ga), G(*gb))
    for c in bays(wl.L, 2.3, 0.6, margin=0.6):
        hb = H_out(*wl.xy(c, 0.35))
        z0_ = max(zb_, (hb or 0.0) + 0.1)
        if zt_ - z0_ > 0.8:
            wl.box(wl.det, c - 0.35, c + 0.35, 0.06, 0.09, z0_, zt_, PANEL, "FLRTD")

# ================================================================== FIFTH AVE FRONT: pavilion + stone portal
fw = Wall((P_X0, P_Y0), (P_X1, P_Y0), "S")                      # s = x + 655, outward -y
X = lambda x: x - P_X0
ZG = 8.30
# flanks (blank limestone, base course, parapet 0.3)
for xa, xb, ea, eb in ((P_X0, -653.0, SK, 0.0), (-642.5, P_X1, 0.0, SK)):
    skin(fw, fw.skin, X(xa) - ea, X(xb) + eb, ZG, Z_PAV, [], LIME)
    fw.box(fw.skin, X(xa) - ea - 0.08 * (ea > 0), X(xb) + eb + 0.08 * (eb > 0), 0.0, SK + 0.08, ZG, Z_FLOOR + 0.45,
           LIME, "FTLR")
    fw.box(fw.skin, X(xa) - ea, X(xb) + eb, -0.30, SK, Z_PAV, Z_PAV + 0.20, LIME, "FBLR")
    fw.box(fw.skin, X(xa) - ea - 0.04, X(xb) + eb + 0.04, -0.34, SK + 0.06, Z_PAV + 0.20, Z_PAV + 0.30, LIME,
           "FBTDLR")
# portal face: skin from the landing to the 18.2 front parapet, three deep openings
ps0, ps1 = X(-653.0), X(-642.5)
holes = [(X(a), X(b), Z_FLOOR, Z_OPEN) for a, b in OPEN_X]
skin(fw, fw.skin, ps0, ps1, ZG, Z_PORTAL_FRONT, holes, LIME, SK, -(DOOR_Y - P_Y0))
fw.rect_s(fw.skin, ps0, 0.0, SK, Z_PAV + 0.30, Z_PORTAL_FRONT, -1, LIME)     # returns above the flank parapets
fw.rect_s(fw.skin, ps1, 0.0, SK, Z_PAV + 0.30, Z_PORTAL_FRONT, 1, LIME)
fw.box(fw.skin, ps0 - 0.04, ps1 + 0.04, -1.0, SK + 0.06, Z_PORTAL_FRONT - 0.10, Z_PORTAL_FRONT + 0.02, LIME, "FBTDLR")
fw.box(fw.skin, ps0, ps1, -1.0, 0.0, Z_PORTAL, Z_PORTAL_FRONT - 0.10, LIME, "BLR")          # front parapet body
# piers: 0.25 m proud, shield blocks at their heads, lanterns on the inner faces of the outer bays
for k, (xa, xb) in enumerate(PIER_X):
    fw.box(fw.skin, X(xa), X(xb), SK, SK + 0.25, Z_FLOOR, 17.05, LIME, "FTLR")
    c = (X(xa) + X(xb)) / 2
    fw.box(fw.skin, c - 0.30, c + 0.30, SK + 0.25, SK + 0.40, 16.20, 16.95, LIME, "FTDLR")   # carved shield block
    fw.box(fw.skin, c - 0.36, c + 0.36, SK + 0.25, SK + 0.32, 16.95, 17.10, LIME, "FTDLR")
for c in (X(-652.2), X(-649.9), X(-645.6), X(-643.3)):          # lanterns flanking the outer doorways
    fw.box(fw.det, c - 0.04, c + 0.04, SK + 0.25, SK + 0.55, 12.45, 12.52, DARK, "FTDLR")      # bracket
    fw.box(fw.det, c - 0.14, c + 0.14, SK + 0.42, SK + 0.70, 11.85, 12.40, DARK, "FTDLRB")
# square stone panels over the openings
for a, b in OPEN_X:
    c = (X(a) + X(b)) / 2
    fw.box(fw.skin, c - 0.45, c + 0.45, SK, SK + 0.05, 14.10, 15.00, LIME, "FTDLR")
# doors: two stainless/glass leaves + transom in each opening, on the door plane
wd = -(DOOR_Y - P_Y0) + 0.02
for a, b in OPEN_X:
    a, b = X(a), X(b)
    fw.rect_w(fw.skin, a, b, Z_FLOOR, Z_OPEN, wd, 1, GLASS)
    zd = Z_FLOOR + 2.25
    for x in (a, (a + b) / 2, b):                               # stiles
        fw.box(fw.det, x - 0.06, x + 0.06, wd, wd + 0.06, Z_FLOOR, zd, FRAME, "FLRT")
    fw.box(fw.det, a, b, wd, wd + 0.08, zd, zd + 0.12, FRAME, "FTD")                           # transom bar
    fw.box(fw.det, a, b, wd, wd + 0.06, Z_FLOOR, Z_FLOOR + 0.25, FRAME, "FT")                  # kick plates
    fw.box(fw.det, (a + b) / 2 - 0.04, (a + b) / 2 + 0.04, wd, wd + 0.05, zd + 0.12, Z_OPEN, FRAME, "FLR")
    fw.box(fw.det, a, b, wd, wd + 0.05, zd + 0.85, zd + 0.91, FRAME, "FTD")
    for x in (a + 0.25, b - 0.25):                              # push bars
        fw.box(fw.det, x - 0.15, x + 0.15, wd + 0.06, wd + 0.10, Z_FLOOR + 1.0, Z_FLOOR + 1.05, FRAME, "FTDLR")
# inscription over the portal (carved letters; the last word is behind a tree in every Street View pano)
sg = MB()
fw.box(sg, X(-652.6), X(-642.9), SK, SK + 0.02, 17.32, 17.86, LIME, "FTDLR")
ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
ob["text"] = "GEORGE HUBBARD CLAPP HALL"
ob["cm_collide"] = 0

# ---- front steps and landing: 5 risers of 0.15 m from the forecourt (8.55) to the 9.30 landing, 0.40 m treads
#      (Street View: 5 risers across the whole front, a deep landing, two rails in the middle and one at each end)
st = mb("FACADE_S")
fst = Wall((-656.4, 0.0), (-638.6, 0.0), "S")                   # world-aligned helper: s = x + 656.4, w = -y
Y = lambda y: -y
Y_LAND = P_Y0 - SK
Y_STEP0, TREAD, RISE = 105.00, 0.40, 0.15
for k in range(5):
    fst.box(st, 0.0, fst.L, Y(Y_LAND), Y(Y_STEP0 + TREAD * k), 7.90, 8.55 + RISE * (k + 1), LIME, "FTLR")
Y_TOP = Y_STEP0 + TREAD * 4                                       # 106.60: front edge of the landing
# landing in the door recesses (the base prism is notched to the door plane)
for a, b in OPEN_X:
    fst.box(st, a + 656.4, b + 656.4, Y(DOOR_Y), Y(Y_LAND), 8.9, Z_FLOOR, LIME, "T")
# low cheek blocks at both ends
for sa, sb in ((-0.45, 0.0), (fst.L, fst.L + 0.45)):
    fst.box(st, sa, sb, Y(Y_LAND), Y(Y_STEP0 - 0.15), 7.90, 9.60, LIME, "FTLR")
# hand rails: two in the middle (on the inner piers' axes) and one inside each cheek (cm_collide 0)
rails = MB()
for x in (-656.1, -649.4, -646.1, -638.9):
    s = x + 656.4
    for y, zb_ in ((Y_STEP0 - 0.15, 8.55), (Y_TOP + 0.10, Z_FLOOR), (108.40, Z_FLOOR)):
        fst.box(rails, s - 0.025, s + 0.025, Y(y) - 0.025, Y(y) + 0.025, zb_, zb_ + 0.90 if y < 106 else Z_FLOOR + 0.90,
                FRAME, "FBLR")
    p = [fst.P(s, Y(Y_STEP0 - 0.15), 8.55 + 0.93), fst.P(s, Y(Y_TOP + 0.10), Z_FLOOR + 0.93),
         fst.P(s, Y(108.40), Z_FLOOR + 0.93)]
    for (p0, p1) in zip(p, p[1:]):
        side = Vector((0.03, 0, 0))
        up = Vector((0, 0, 0.03))
        rails.face([p0 - side + up, p1 - side + up, p1 + side + up, p0 + side + up], (0, 0, 1), FRAME)
        rails.face([p0 - side - up, p1 - side - up, p1 - side + up, p0 - side + up], (-1, 0, 0), FRAME)
        rails.face([p0 + side - up, p1 + side - up, p1 + side + up, p0 + side + up], (1, 0, 0), FRAME)

# ================================================================== ROOFS
rf = mb("ROOFS")
# greenhouse roofs: glazing just above the flat massing tops, mullion grid (E wing core and ridges)
for nm in sorted(GLASSY):
    for n2, ring, zb, zt in SOLIDS:
        if n2 != nm:
            continue
        rf.face([Vector((x, y, zt + 0.03)) for x, y in ring], (0, 0, 1), VAULT)
        # mullions along u every 1.2 m (grid G)
        us = [(-x * 0 + x * _c + y * _s) for x, y in ring]
        vs = [(-x * _s + y * _c) for x, y in ring]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        nmul = max(1, int((u1 - u0) / 1.2))
        for k in range(nmul + 1):
            u = u0 + (u1 - u0) * k / nmul
            q = [G(u - 0.04, v0), G(u + 0.04, v0), G(u + 0.04, v1), G(u - 0.04, v1)]
            mb("WINDOW_DETAIL").face([Vector((x, y, zt + 0.07)) for x, y in q], (0, 0, 1), FRAME)
# W wing north-light glass slope: glazing bars down both slopes (every ~1.16 m) and a ridge cap
GPROF = [(552.90, 27.20), (553.80, 28.10), (559.40, 25.30)]
for k in range(11):
    u = -396.10 + 11.6 * k / 10
    ua, ub = max(u - 0.04, -396.10), min(u + 0.04, -384.50)
    for (va, za), (vb, zb2) in zip(GPROF, GPROF[1:]):
        q = [(*G(ua, va), za + 0.04), (*G(ub, va), za + 0.04), (*G(ub, vb), zb2 + 0.04), (*G(ua, vb), zb2 + 0.04)]
        mb("WINDOW_DETAIL").face(q, (0, 0, 1), FRAME)
for (va, za) in ((553.80, 28.10), (559.40, 25.30)):              # ridge cap and eaves gutter
    q = [(*G(-396.10, va - 0.08), za + 0.06), (*G(-384.50, va - 0.08), za + 0.06), (*G(-384.50, va + 0.08), za + 0.06),
         (*G(-396.10, va + 0.08), za + 0.06)]
    mb("WINDOW_DETAIL").face(q, (0, 0, 1), FRAME)
# exhaust stack caps (Street View: banded caps) and roof hatches / vents seen top-down
for vc in (551.3, 553.5, 555.6, 557.6):
    c = G(-361.50, vc)
    w2 = Wall((c[0] - 0.85, c[1]), (c[0] + 0.85, c[1]), "ROOF")
    w2.box(rf, 0, 1.7, -0.85, 0.85, 37.40, 37.55, DARK, "FBTDLR")
    w2.box(rf, 0.05, 1.65, -0.8, 0.8, 36.30, 36.45, METAL, "FBTLR")
for (u, v, zt_) in ((-372.0, 549.0, 32.57), (-368.0, 556.0, 32.57), (-389.0, 546.6, 26.79), (-381.0, 546.6, 26.79)):
    c = G(u, v)
    w2 = Wall((c[0] - 0.6, c[1]), (c[0] + 0.6, c[1]), "ROOF")
    w2.box(rf, 0, 1.2, -0.6, 0.6, zt_, zt_ + 0.6, METAL, "FBTLR")                     # vents / hatches
# two small exhaust pipes on the E wing roof (Ruskin Ave view)
for (u, v) in ((-370.0, 518.2), (-368.8, 518.2)):
    c = G(u, v)
    w2 = Wall((c[0] - 0.1, c[1]), (c[0] + 0.1, c[1]), "ROOF")
    w2.box(mb("WINDOW_DETAIL"), 0, 0.2, -0.1, 0.1, 19.85, 21.7, METAL, "FBTLR")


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
    cname = key if key in ("ROOFS", "ENTRANCE", "WINDOW_DETAIL") or key.startswith("FACADE_") else key
    if key == "WINDOW_DETAIL":
        cname = "WINDOW_DETAIL"
    if key.startswith("FACADE_ROOF"):
        cname = "ROOFS"
    o = bpy.data.objects.new(f"F_{key}", b.mesh(f"F_{key}"))
    coll(cname).objects.link(o)
    if key == "WINDOW_DETAIL":
        o["cm_collide"] = 0
o = bpy.data.objects.new("F_Rails", rails.mesh("F_Rails"))
o["cm_collide"] = 0
coll("RAIL_DETAIL").objects.link(o)
coll("FACADE_S").objects.link(ob)                               # SIGN_1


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
print("TRIS", total, json.dumps(tris), "WINDOWS", STATS["windows"])
mats = sorted({m.name for o in _all(top_coll) if o.type == "MESH" for m in o.data.materials if m})
print("MATERIALS", len(mats), mats)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
