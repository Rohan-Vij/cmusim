# Webster Hall (4415 Fifth Ave / OSM way/44157445) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds WEBSTER_HALL > WEBSTER_HALL_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/webster_hall.blend \
#       --python blender/reference/webster_hall/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/webster_hall/ref.json (copied to
# src/_pts.npy) with src/facefit.py (line fit through the outermost return per 1 m slice), src/zstat.py (z percentiles
# in a world box), src/fit.py / src/prof.py (edge and height profiles in a rotated frame) and src/grid.py / segs.py
# (coded height maps). See NOTES.md.
# Frame: world (X east, Y north, Z = NAVD88 - 272). The plan has three directions:
#   bar along Fifth Ave 5.47 deg; west wing / west party wall ~108.7-109.4 deg; east wing / N Dithridge St 114.6 deg.
# Building: Henry Hornbostel, 1926, opened as Webster Hall (residence hotel / apartments), 12 storeys of buff brick on
#   a two-storey rusticated stone base, a projecting verdigris copper cornice over the 9th storey and a three-storey
#   attic set back above it. U plan: a 60 m bar on Fifth Ave, two wings back along the west party wall and N Dithridge
#   St, a one/two-storey court block with a hipped skylight between them, and a 4-storey rear block on the north line.
import json
import math

import bpy
import bmesh

ROOT = bpy.path.abspath("//..").replace("\\", "/").rstrip("/")   # the checkout that holds the opened .blend
SLUG, TOP, COLL = "webster_hall", "WEBSTER_HALL", "WEBSTER_HALL_MASSING"


# ---------------- 2D line helpers ----------------
def line(p, ang):
    """(point, unit direction) for a line through p at angle ang (deg, CCW from east)."""
    a = math.radians(ang)
    return (p, (math.cos(a), math.sin(a)))


def shift(L, d):
    """move a line d metres to its LEFT (negative = right)."""
    (px, py), (dx, dy) = L
    return ((px - dy * d, py + dx * d), (dx, dy))


def X(L1, L2):
    """intersection of two lines."""
    (p, r), (q, s) = L1, L2
    den = r[0] * s[1] - r[1] * s[0]
    t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
    return (p[0] + t * r[0], p[1] + t * r[1])


def along(L, t):
    (px, py), (dx, dy) = L
    return (px + dx * t, py + dy * t)


def fillet(ring, k, r, n=6):
    """replace corner k of a ring by a circular arc of radius r tangent to both edges (n segments); works for convex
    and reflex corners."""
    P, Q, N = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    ax, ay = P[0] - Q[0], P[1] - Q[1]
    bx, by = N[0] - Q[0], N[1] - Q[1]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    ax, ay, bx, by = ax / la, ay / la, bx / lb, by / lb
    half = math.acos(max(-1.0, min(1.0, ax * bx + ay * by))) / 2
    t = r / math.tan(half)
    T1, T2 = (Q[0] + ax * t, Q[1] + ay * t), (Q[0] + bx * t, Q[1] + by * t)
    mx, my = ax + bx, ay + by
    lm = math.hypot(mx, my)
    cx, cy = Q[0] + mx / lm * r / math.sin(half), Q[1] + my / lm * r / math.sin(half)
    a1, a2 = math.atan2(T1[1] - cy, T1[0] - cx), math.atan2(T2[1] - cy, T2[0] - cx)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    arc = [(cx + r * math.cos(a1 + da * i / n), cy + r * math.sin(a1 + da * i / n)) for i in range(n + 1)]
    return ring[:k] + arc + ring[k + 1:]


# ---------------- measured lines (facefit.py, outermost returns, see NOTES.md) ----------------
A_BAR = 5.47      # Fifth Ave bar: S attic 5.50, S cornice 5.45, court face 5.43
A_WW = 108.9      # west wing / west party wall: cornice 108.66, wing attic face 109.40, wing court face 109.11
A_EW = 114.6      # east wing / N Dithridge St: cornice 114.76, attic face 114.55, court face 114.59
A_R = 22.0        # rear block, parallel to the OSM north line (OSM 21.96, lidar NW face 21.99, SE face 22.73)

# Copper cornice outer edges (z 39-42.6), the 9th-storey cornice that runs round the three street faces.
S_COR = line((-507.94, 206.34), A_BAR)            # Fifth Ave, resid p50 0.06
E_COR = line((-446.05, 214.20), A_EW)             # N Dithridge St, bar end to east wing N end, resid p50 0.06
W_COR = line((-521.96, 247.71), A_WW)             # west party wall, resid p50 0.10
# Shaft walls: the cornice projects about 0.9 m (crown 1.5-2 m wide at z 40.3-40.5 on the ends, ledge 39.8 behind
# it; the wall itself returns no points). Facade pass: confirm the projection on Street View.
# Facade pass: the Dithridge brick face returns points at w -0.6 from E_COR over z 16-36 (p50 of 300+ returns), so the
# cornice projects 0.6 m, not 0.9 (the same is assumed on Fifth Ave and the west wall, where the wall is occluded).
COR_PROJ = 0.6
# shift() moves a line to its LEFT: inside for S_COR (5.47 deg) and E_COR (114.6 deg), outside for W_COR (108.9 deg).
S_WALL, E_WALL, W_WALL = shift(S_COR, COR_PROJ), shift(E_COR, COR_PROJ), shift(W_COR, -COR_PROJ)

# Attic faces (z 48-52 / 42.5-48 roof edges = parapet outer faces).
S_ATT = line((-508.14, 208.52), A_BAR)            # 2.2 m behind the cornice edge
W_ATT_WING = line((-517.68, 247.95), A_WW)        # west wing attic, 4.1 m behind the cornice
W_ATT_BAR = shift(W_ATT_WING, 1.5)                # bar attic W end sits 1.5 m further west (facefit jump, fit.py)
E_ATT_WING = line((-455.89, 225.81), A_EW)        # east wing attic, 4.1 m behind the cornice
E_ATT_BAR = shift(E_ATT_WING, -2.0)               # bar attic E end 2.0 m further east (parapet line w = -2)
# Court faces (no setback: attic and shaft are flush).
N_BAR = line((-462.91, 224.02), A_BAR)            # bar court face, resid p50 0.03
W_IN = line((-502.61, 224.96), A_WW)              # west wing court face (fit 109.11), resid p50 0.06
E_IN = line((-473.11, 245.95), A_EW)              # east wing court face (fit 114.59), resid p50 0.05
# Wing ends (perpendicular to each wing).
W_NEND = line((-510.07, 252.05), A_WW - 90)       # west wing N end (attic, fit -161.27 = 18.73 deg)
E_ATT_NEND = line(along(E_ATT_WING, 25.5), A_EW - 90)   # east wing attic stops 25.5 m up the wing (profile)
E_NEND = line(along(E_ATT_WING, 42.5), A_EW - 90)       # east wing 9-storey shaft ends 42.5 m up the wing
# Rear block (z 25.37) between the west wing end and the OSM north line.
R_NW = line((-482.83, 274.08), A_R)               # NW face, resid p50 0.05
R_SE = line((-489.25, 260.00), A_R)               # SE edge (10.8 m from R_NW)
R_W = line((-524.53, 255.05), 104.5)              # W face, 1.5-3 m east of the Bellefield Towers wall (9 returns)
R_E = shift(E_IN, -1.6)                           # E end: R returns stop at x -480.8 (y 266) .. -483.5 (y 273), 111 deg

# ---------------- levels (zstat.py medians) ----------------
Z_LEDGE = 39.80        # shaft roof / ledge behind the cornice (W 39.80, E 39.82, E wing N part 39.80)
Z_COR_TOP = 40.45      # cornice crown (p95 40.5-40.56); W and E ends 40.3-40.5, Fifth Ave 40.1-40.25
Z_COR_BOT = 39.35      # cornice soffit (facade pass: over the 9th-storey arcade, whose arches crown at 39.35)
COR_W = 1.7            # cornice crown band width (outer edge to inner edge)
Z_BAR = 49.38          # bar attic roof (n 2265, p5-p95 49.33-49.43)
Z_BAR_PAR = 50.15      # bar parapet (50.10-50.18)
Z_WW = 48.99           # west wing attic roof (48.92-49.04)
Z_WW_PAR = 49.68       # west wing parapet (49.6-49.7)
Z_EW = 46.10           # east wing attic roof (46.06-46.11)
Z_EW_PAR = 46.80       # east wing parapet (46.8-46.87)
Z_JCT = 48.97          # block over the bar / east wing junction (export pass: grid.py 24.6 deg frame, flat 48.75-49.25
#                        from the bar's court face to 2.8 m up the wing attic face; zstat p50 48.94-48.96)
PAR_W = 0.6            # parapet ring width (roof edge strips 0.6-0.8 m wide)
Z_TOWER = 56.26        # tower roof (56.23-56.41)
Z_FLUE = 59.45         # two flues on the tower's south edge (59.4-59.5)
Z_COURT = 15.93        # court block flat roof, east half (15.88-15.95)
Z_STRIP = 20.44        # flat roof strip between skylight and east half, and its N widening (20.40-20.47)
Z_SKY_EAVE, Z_SKY_RIDGE = 17.60, 20.35   # hipped skylight: eaves 17.5-17.7, flat ridge strip 20.0-20.4
Z_LINK = 24.01         # rear link between the west wing end and the rear block (23.97-24.06)
Z_REAR = 25.37         # rear block roof (25.35-25.42)
Z_REAR_PAR = 25.70     # rear block parapet (25.6-25.76)
Z_NLOW = 13.95         # one-storey block N of the east wing end (13.90-14.17)
Z_SE = 15.27           # one-storey annex at the Fifth / Dithridge corner (15.21-15.35)
Z_STACK = 50.18        # stack at the west wing's NE corner (50.0-50.18, chimney seen in Google 3D)

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.88, 0.0),       # buff / cream brick walls (Google 3D, all sides)
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.8, 0.0),        # rusticated base (facade pass), shared value
    "MAT_CopperRoof": ((0.30, 0.55, 0.47, 1), 0.6, 0.3),       # verdigris copper cornice, shared value
    "MAT_RoofMembraneDark": ((0.30, 0.28, 0.26, 1), 0.85, 0.0),  # dark brown-grey flat roofs (top-down imagery)
    "MAT_SkylightGlass": ((0.35, 0.42, 0.46, 1), 0.2, 0.1),    # court skylight (pale grey ribbed in imagery)
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),         # brick stack (red-brown in Google 3D)
    "MAT_CanopyRed": ((0.62, 0.08, 0.09, 1), 0.7, 0.0),        # red fabric marquee fascias (Street View Dec 2024)
    # canopy soffits: export pass folds MAT_SoffitDark into the shared MAT_DarkBronze (review defect 11, one draw less)
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def add_mesh(name, verts, faces, mats, face_mats=None):
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2), [(round(p[0], 2), round(p[1], 2)) for p in verts[:len(verts) // 2]] if len(verts) <= 24 else len(verts)))
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def prism(name, ring, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) ring; slots: 0 walls, 1 top, 2 bottom."""
    ring = ccw(ring)
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def quad(L_a, L_b, L_c, L_d):
    """ring from four lines taken in order (corners = consecutive intersections)."""
    Ls = [L_a, L_b, L_c, L_d]
    return [X(Ls[i - 1], Ls[i]) for i in range(4)]


def ring_wall(name, ring, d, z0, z1, mat):
    """closed parapet ring: ring and its inward offset by d (mitred), from z0 to z1."""
    ring = ccw(ring)
    n = len(ring)
    Ls = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        Ls.append(shift(((x1, y1), ((x2 - x1) / L, (y2 - y1) / L)), d))
    inner = [X(Ls[i - 1], Ls[i]) for i in range(n)]
    V = ([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring] +
         [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])
    return add_mesh(name, V, F, [mat])


def hip(name, ring4, z_eave, z_ridge, ridge_half, mat_roof, mat_side, z_base, run_a=None, run_b=None):
    """hipped roof over a quadrilateral ring4 (corners 0-1-2-3, long sides 0-1 and 2-3) on a prism from z_base to
    z_eave. The ridge runs along the long axis, inset from the short ends by the same run as the side slopes (or by
    run_a at the 3-0 end / run_b at the 1-2 end), with a flat ridge strip 2*ridge_half wide."""
    p0, p1, p2, p3 = ring4
    mid_a = ((p0[0] + p3[0]) / 2, (p0[1] + p3[1]) / 2)     # short side 3-0 midpoint
    mid_b = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)     # short side 1-2 midpoint
    L = math.hypot(mid_b[0] - mid_a[0], mid_b[1] - mid_a[1])
    ax = ((mid_b[0] - mid_a[0]) / L, (mid_b[1] - mid_a[1]) / L)
    half_w = (math.hypot(p3[0] - p0[0], p3[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])) / 4
    run = half_w - ridge_half
    lf = (-ax[1], ax[0])
    ra_, rb_ = (run if run_a is None else run_a), (run if run_b is None else run_b)
    ra = (mid_a[0] + ax[0] * ra_, mid_a[1] + ax[1] * ra_)
    rb = (mid_b[0] - ax[0] * rb_, mid_b[1] - ax[1] * rb_)
    r = [(ra[0] - lf[0] * ridge_half, ra[1] - lf[1] * ridge_half), (rb[0] - lf[0] * ridge_half, rb[1] - lf[1] * ridge_half),
         (rb[0] + lf[0] * ridge_half, rb[1] + lf[1] * ridge_half), (ra[0] + lf[0] * ridge_half, ra[1] + lf[1] * ridge_half)]
    # which ridge corner sits over which eave corner: match by nearest
    V = [(x, y, z_base) for x, y in ring4] + [(x, y, z_eave) for x, y in ring4]
    rr = []
    for q in ring4:
        k = min(range(4), key=lambda i: (r[i][0] - q[0]) ** 2 + (r[i][1] - q[1]) ** 2)
        rr.append(r[k])
    V += [(x, y, z_ridge) for x, y in rr]
    F, FM = [[3, 2, 1, 0]], [1]
    for i in range(4):
        j = (i + 1) % 4
        F.append([i, j, 4 + j, 4 + i]); FM.append(1)                   # eave walls
        F.append([4 + i, 4 + j, 8 + j, 8 + i]); FM.append(0)           # roof slopes (degenerate tris collapse ok)
    F.append([8, 9, 10, 11]); FM.append(0)                             # ridge strip
    return add_mesh(name, V, F, [mat_roof, mat_side], FM)


# ---------------- shaft (9 storeys, U plan) ----------------
SW, SE = X(S_WALL, W_WALL), X(S_WALL, E_WALL)
NE_o, NE_i = X(E_WALL, E_NEND), X(E_IN, E_NEND)
C_SE, C_SW = X(E_IN, N_BAR), X(W_IN, N_BAR)
NW_i, NW_o = X(W_IN, W_NEND), X(W_WALL, W_NEND)
U_RING = [SW, SE, NE_o, NE_i, C_SE, C_SW, NW_i, NW_o]
# Fifth / Dithridge corner (acute, 70.9 deg) is rounded full height (Street View; OSM has a 4-point arc). Lidar: the
# cornice crown's apex sits 2.0 m in from the sharp corner along the bisector -> cornice radius 2.75; the wall is
# concentric (2.15); the bar attic's parapet apex -> radius ~2.6.
R_SE_COR, R_SE_ATT = 2.75, 2.6
R_SE_WALL = R_SE_COR - COR_PROJ
U_RING = fillet(U_RING, 1, R_SE_WALL, 8)
z_g = ground_min(U_RING) - 1.0
prism("M_Shaft", U_RING, z_g, Z_LEDGE, "MAT_BuffBrick", "MAT_RoofMembraneDark")

# ---------------- copper cornice band (three street faces) ----------------
S_CI, E_CI, W_CI = shift(S_COR, COR_W), shift(E_COR, COR_W), shift(W_COR, -COR_W)
_cse = [X(W_COR, S_COR), X(S_COR, E_COR), X(E_COR, E_NEND), X(E_CI, E_NEND), X(E_CI, S_CI), X(S_CI, W_COR)]
_cse = fillet(_cse, 4, R_SE_COR - COR_W, 8)        # inner (reflex) corner first, so index 1 stays put
_cse = fillet(_cse, 1, R_SE_COR, 8)
prism("M_CorniceSE", _cse, Z_COR_BOT, Z_COR_TOP, "MAT_CopperRoof", "MAT_CopperRoof")
prism("M_CorniceW", [X(S_COR, W_COR), X(W_CI, S_COR), X(W_CI, W_NEND), X(W_COR, W_NEND)],
      Z_COR_BOT, Z_COR_TOP, "MAT_CopperRoof", "MAT_CopperRoof")

# ---------------- attic (storeys 10-12) ----------------
N_BAR_IN = shift(N_BAR, -1.0)   # wing attics start 1 m inside the bar attic (overlap, no seam)
bar_att = fillet([X(S_ATT, W_ATT_BAR), X(S_ATT, E_ATT_BAR), X(E_ATT_BAR, N_BAR), X(W_ATT_BAR, N_BAR)], 1, R_SE_ATT, 8)
prism("M_AtticBar", bar_att, Z_LEDGE - 0.1, Z_BAR, "MAT_BuffBrick", "MAT_RoofMembraneDark")
ring_wall("M_ParapetBar", bar_att, PAR_W, Z_BAR - 0.1, Z_BAR_PAR, "MAT_BuffBrick")
ww_att = [X(W_ATT_WING, N_BAR_IN), X(W_IN, N_BAR_IN), X(W_IN, W_NEND), X(W_ATT_WING, W_NEND)]
prism("M_AtticW", ww_att, Z_LEDGE - 0.1, Z_WW, "MAT_BuffBrick", "MAT_RoofMembraneDark")
ww_par = [X(W_ATT_WING, N_BAR), X(W_IN, N_BAR), X(W_IN, W_NEND), X(W_ATT_WING, W_NEND)]
ring_wall("M_ParapetW", ww_par, PAR_W, Z_WW - 0.1, Z_WW_PAR, "MAT_BuffBrick")
ew_att = [X(E_ATT_WING, N_BAR_IN), X(E_IN, N_BAR_IN), X(E_IN, E_ATT_NEND), X(E_ATT_WING, E_ATT_NEND)]
prism("M_AtticE", ew_att, Z_LEDGE - 0.1, Z_EW, "MAT_BuffBrick", "MAT_RoofMembraneDark")
# export pass (review defect 5): the junction block's flat 49.0 roof runs 2.8 m up the wing attic face (lidar grid in
# the 24.6 deg frame, v 395-398), so the wing attic parapet starts there
JCT_N = line(along(E_ATT_WING, 2.8), A_EW - 90)
ew_par = [X(E_ATT_WING, JCT_N), X(E_IN, JCT_N), X(E_IN, E_ATT_NEND), X(E_ATT_WING, E_ATT_NEND)]
ring_wall("M_ParapetE", ew_par, PAR_W, Z_EW - 0.1, Z_EW_PAR, "MAT_BuffBrick")
prism("M_Junction", [X(shift(E_ATT_WING, -0.5), N_BAR_IN), X(E_IN, N_BAR_IN), X(E_IN, JCT_N), X(shift(E_ATT_WING, -0.5), JCT_N)],
      Z_EW - 0.1, Z_JCT, "MAT_BuffBrick", "MAT_RoofMembraneDark")

# ---------------- tower on the bar's court face (bar frame u -460.0..-452.1, v 263.8..272.0) ----------------
_c, _s = math.cos(math.radians(A_BAR)), math.sin(math.radians(A_BAR))


def B(u, v):
    """bar frame (u along Fifth Ave, v north) -> world"""
    return (u * _c - v * _s, u * _s + v * _c)


def brect(u0, u1, v0, v1):
    return [B(u0, v0), B(u1, v0), B(u1, v1), B(u0, v1)]


tw = brect(-460.0, -452.1, 263.8, 272.0)
z_tg = ground_min(brect(-460.0, -452.1, 267.0, 272.0)) - 1.0
prism("M_Tower", tw, z_tg, Z_TOWER, "MAT_BuffBrick", "MAT_RoofMembraneDark")
prism("M_FlueW", brect(-459.3, -457.8, 263.8, 264.6), Z_TOWER - 0.1, Z_FLUE, "MAT_BuffBrick", "MAT_RoofMembraneDark")
prism("M_FlueE", brect(-454.4, -453.4, 263.8, 264.9), Z_TOWER - 0.1, Z_FLUE, "MAT_BuffBrick", "MAT_RoofMembraneDark")

# ---------------- court block, skylight, rear link, rear block ----------------
# Court block (one storey + mezzanine, roof 15.93) fills the court between the wings up to the rear block.
R_SE_IN = shift(R_SE, 0.5)                           # tuck under the rear block
court = [C_SW, C_SE, X(E_IN, R_SE_IN), X(W_IN, R_SE_IN)]
z_cg = ground_min(court) - 1.0
prism("M_Court", court, z_cg, Z_COURT, "MAT_BuffBrick", "MAT_RoofMembraneDark")
# Hipped skylight (west-wing frame w 0.5..15.5 from the wing's court face, u -5.0..22 along it from W_IN's fit point).
# Export pass (review defect 4, lidar grid.py in the 18.9 deg wing frame): the skylight's south eave is square to the
# wing at u -5.0 (a 16.0-16.2 gutter of the court roof lies between it and the oblique bar face, 0.8 m wide at the
# west end, 3.7 m at the east), the flat ridge strip runs u -0.6..18.9, so the south hip run is 4.4 m and the north
# one 3.5 m (it was 6.3 at both ends).
SKY_E = shift(W_IN, -15.5)
SKY_S = line(along(W_IN, -5.0), A_WW - 90)
SKY_N = line(along(W_IN, 22.0), A_WW - 90)
sky = [X(shift(W_IN, -0.3), SKY_S), X(SKY_E, SKY_S), X(SKY_E, SKY_N), X(shift(W_IN, -0.3), SKY_N)]
# ring4 corners: 0 SW, 1 SE(along bar), 2 NE, 3 NW -> long sides are 1-2 / 3-0; reorder so 0-1 is long
hip("M_Skylight", [sky[1], sky[2], sky[3], sky[0]], Z_SKY_EAVE, Z_SKY_RIDGE, 1.2, "MAT_SkylightGlass",
    "MAT_BuffBrick", Z_COURT - 0.1, run_a=4.4, run_b=3.5)
# Flat strip at 20.44 east of the skylight (w 15.5..23.3 from W_IN), widening north (u > 17.8) to the east wing.
# Export pass (review defect 4): the lidar strip ends at wing-frame u -379.0 (w 23.6; was 25.0, 2 m too wide) and
# starts at u -1.9 (v 373.7) north of a lower 18.98 roof (zstat n 56, p5-p95 18.93-19.20) behind the tower; the
# widening starts at u 17.8 (lidar 'a' cells from v 393.5).
STRIP_E = shift(W_IN, -23.3)
STRIP_S = line(along(W_IN, -1.9), A_WW - 90)
STRIP_N0 = line(along(W_IN, 17.8), A_WW - 90)
strip = [X(SKY_E, STRIP_S), X(STRIP_E, STRIP_S), X(STRIP_E, STRIP_N0), X(E_IN, STRIP_N0), X(E_IN, R_SE_IN),
         X(SKY_E, R_SE_IN)]
prism("M_CourtStrip", strip, Z_COURT - 0.1, Z_STRIP, "MAT_BuffBrick", "MAT_RoofMembraneDark")
Z_STEP = 18.98
STEP_W = shift(W_IN, -16.6)                          # a 16.0-16.2 gutter (1 m) lies between it and the skylight
prism("M_CourtStep", [X(STEP_W, N_BAR), X(STRIP_E, N_BAR), X(STRIP_E, STRIP_S), X(STEP_W, STRIP_S)], Z_COURT - 0.1,
      Z_STEP, "MAT_BuffBrick", "MAT_RoofMembraneDark")
# Rear link at 24.01: between the west wing N end / skylight N end and the rear block, w 0..17 from W_IN.
link = [X(shift(W_IN, 0.6), SKY_N), X(shift(W_IN, -17.0), SKY_N), X(shift(W_IN, -17.0), R_SE_IN), X(shift(W_IN, 0.6), R_SE_IN)]
prism("M_RearLink", link, Z_COURT - 0.1, Z_LINK, "MAT_BuffBrick", "MAT_RoofMembraneDark")
# Rear block (4 storeys, roof 25.37): between R_NW and R_SE, from R_W to the east wing; on the west it also runs down
# to the west wing N end (x -525..-517 strip south of R_SE).
rear = [X(R_W, W_NEND), X(W_WALL, W_NEND), X(W_IN, W_NEND), X(W_IN, R_SE), X(R_E, R_SE), X(R_E, R_NW), X(R_W, R_NW)]
z_rg = ground_min(rear) - 1.0
prism("M_Rear", rear, z_rg, Z_REAR, "MAT_BuffBrick", "MAT_RoofMembraneDark")
ring_wall("M_ParapetRear", rear, 0.4, Z_REAR - 0.1, Z_REAR_PAR, "MAT_BuffBrick")

# ---------------- one-storey pieces ----------------
# North of the east wing end: roof 13.95 (lidar rows y 261-272: x from the rear block's E end -480.8 to -466.0, i.e.
# 4.2 m east of the cornice line, like the corner annex; the NW corner is chamfered from (-480.8, 266.2) to
# (-470.0, 272.9)).
NLOW_E = shift(E_COR, -4.2)
nlow = [X(R_E, E_NEND), X(NLOW_E, E_NEND), X(NLOW_E, line((-470.0, 272.9), A_EW - 90)), (-470.0, 272.9), (-480.8, 266.2)]
prism("M_NorthLow", nlow, ground_min(nlow) - 1.0, Z_NLOW, "MAT_BuffBrick", "MAT_RoofMembraneDark")
# Fifth / Dithridge corner annex: lidar x -447..-437, y 213-232, roof 15.27, against the bar's east end.
# (lidar rows: starts y 215.5, 2 m north of the Fifth Ave wall; outer edge 4.9 m east of the cornice line; ends 18 m up.)
SE_OUT = shift(E_WALL, -5.8)
SE_S = shift(S_WALL, 2.0)
SE_N = line(along(E_COR, 18.0), A_EW - 90)
se = [X(SE_S, E_WALL), X(SE_S, SE_OUT), X(SE_OUT, SE_N), X(E_WALL, SE_N)]
# Facade pass: Street View (Nov / Dec 2024, N Dithridge St) shows this is not a building but the long red marquee
# canopy over the Dithridge entrances ("APARTMENTS / WEBSTER HALL / OFFICES"), on slim posts, its top level with the
# base ledge; the lidar top (15.2-15.35) runs from t 0 to 18 m and out 4.7-5.0 m past the cornice line.
# export pass (review defect 10): soffit 1 cm under the base ledge's underside (14.85), which it met coplanar at the
# rounded corner
prism("M_CanopyE", se, Z_SE - 0.43, Z_SE, "MAT_CanopyRed", "MAT_RoofMembraneDark", "MAT_DarkBronze")
# Fifth Ave entrance marquee. Street View: red fascia "WEBSTER HALL" over the arched entrance, a pale flat top.
# Its front edge is not in the lidar: north of v 248.1 the strip up to the wall has no returns at all, not even ground
# (scan shadow of the 40 m front). The 38 returns once read as that edge (z 12.56-12.73, v 247.06-248.14, u -460.4..
# -455.6) are most likely a tall van or box truck at the kerb: the raw ground returns show the carriageway still falling
# to its gutter at v 247.0 right beside them, so they lie over the parking lane, 2.95-3.1 m above it, their outer side
# 2.3 m from the kerb line (streets.json, v 249.31-249.42 here).
# Satellite and Street View (current): cars park in front of the marquee and its front edge ends about 1 m behind the
# kerb, depth about 5 m +- 1. Our wall-to-kerb distance is 5.05 m, so the kerb governs: red box front at v 250.4 (4.0 m
# deep, 1.0-1.1 m behind the kerb), slab front at 250.25 (facades.py; 0.8-1.0 m behind it).
_cv0 = 250.4
prism("M_CanopyS", [X(line(B(-461.6, _cv0), A_BAR - 90), shift(S_WALL, -0.0)), X(line(B(-455.8, _cv0), A_BAR - 90), S_WALL),
                    B(-455.8, _cv0), B(-461.6, _cv0)], 12.25, 12.68, "MAT_CanopyRed", "MAT_SkylightGlass",
      "MAT_DarkBronze")

# West passage: a 4 m wide flat roof at 12.75 (2.5-3 m above the alley, returns 12.6-12.9, p50 per 3 m 12.62-12.89)
# filling the gap between the west wall and Bellefield Towers from 27 m south of the west wing's NW cornice corner
# to 16 m north of it (lidar w 0.5..4.5 west of the cornice line); the Fifth Ave end of the alley is open. Seen only
# as a dark strip from above in Google 3D: a covered service passage (owner unknown, see NOTES.md).
Z_PASSAGE = 12.75
PASS_W = shift(W_COR, 4.5)
PASS_S = line(along(W_COR, -27.0), A_WW - 90)
PASS_N = line(along(W_COR, 16.0), A_WW - 90)
pas = [X(W_WALL, PASS_S), X(PASS_W, PASS_S), X(PASS_W, PASS_N), X(W_WALL, PASS_N)]
prism("M_WestPassage", pas, ground_min(pas) - 1.0, Z_PASSAGE, "MAT_BuffBrick", "MAT_RoofMembraneDark")

# West annex at the Fifth Ave end of the alley: flat roof 15.45 (returns 15.38-15.49, 313 points) from 37 to 27.5 m
# south of the west wing's NW cornice corner, between the west wall and 4.5 m west of the cornice line (the mirror
# of the corner annex on Dithridge; facade pass: check Street View from Fifth Ave).
Z_WANNEX = 15.45
# Follow-up (Dec 2024 Street View from Fifth Ave west + the lidar): the brown-brick vestibule with the glazed doors and
# the step flight is Bellefield Towers' (its hero models that single 4401 Fifth Ave entrance, up to PASS_W). This
# block is a plain buff-brick wall recessed behind it, with no door; its roof returns (15.4-15.5) end 34.2-34.3 m south
# of the NW cornice corner (w 0.5-3.5 m) and the strip in front has no returns, so the S face sits there (y ~214.5),
# not level with the vestibule front (was -36.8).
WA_S = line(along(W_COR, -34.4), A_WW - 90)
WA_N = line(along(W_COR, -27.5), A_WW - 90)
wa = [X(W_WALL, WA_S), X(PASS_W, WA_S), X(PASS_W, WA_N), X(W_WALL, WA_N)]
# Owner unknown (not Webster Hall's); kept so the alley mouth is not left open. Buff brick with a light coping in the
# Dec 2024 Street View (the maroon brick is the Bellefield Towers vestibule west of it).
prism("M_WestAnnex", wa, ground_min(wa) - 1.0, Z_WANNEX, "MAT_BuffBrick", "MAT_RoofMembraneDark")

# ---------------- rooftop ----------------
# Brick stack at the west wing's NE corner (lidar x -512..-509, y 248-251, top 50.18; red-brown brick in Google 3D).
# (it straddles the wing's inner NE corner: 1 m inside the wing, 2 m out over the rear link)
_s0, _s1, _sn0, _sn1 = shift(W_IN, 1.0), shift(W_IN, -2.0), shift(W_NEND, -2.8), shift(W_NEND, 0.3)
stack = [X(_s0, _sn0), X(_s1, _sn0), X(_s1, _sn1), X(_s0, _sn1)]
prism("M_Stack", stack, Z_LINK - 0.1, Z_STACK, "MAT_BrickRed", "MAT_BrickRed")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_g, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
