# 213 S. Craig St. (OSM way/173057618) massing for CMU Sim. Not CMU (cmu:false). OSM: building=commercial,
# amenity=dentist (a dental office). The Winthrop St corner house of the row 207 / 209 / 211 / 213.
# Re-runnable; rebuilds CRAIG_213 > CRAIG_213_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_213.blend \
#       --python blender/reference/craig_213/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_213/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fit.py fits planes).
# NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.07 deg CCW from world: the same frame as craig_207 / craig_211, so the row's numbers
#       line up. u = x cos + y sin, v = -x sin + y cos; x = u cos - v sin, y = u sin + v cos.
#       +u = east (rear, Zebina Way side; the S. Craig front faces -u), +v = north (toward 211). -v = Winthrop St.
# Building: the S end of the row of four flat-roofed 19th-c. brick row houses, on the NE corner of S. Craig and
# Winthrop:
#   - main block (front 10 m): two brick storeys + a slate mansard storey on the street front with one gabled dormer,
#     box cornice at the mansard foot, crowned flat roof behind. The S (Winthrop) side wall is a brick parapet with a
#     white coping: it follows the mansard at the front corner, runs level at 16.7 and drops in a scroll at the rear
#     corner; the roof ramps up to it over the last 0.5 m. Two chimneys on the S wall;
#   - rear ell along the N party wall (the S half of the gable shared with 211's ell, ridge on the party line), its
#     S wall set back 1.5 m from the main block's S face, a corbelled cornice; chimney on its rear wall;
#   - a narrow brick bay at the W end of the ell's S wall (the tall stair window), corbelled out over
#   - a one-storey wood-sided addition across the ell's S side, shed roof down to Winthrop St.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_213", "CRAIG_213", "CRAIG_213_MASSING"

TH = 5.07
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# N side: the party wall with 211 at v 127.95 (craig_211's V_S, lidar-backed: the two ell roofs meet in a ridge at
#   v 127.90, z 15.76-15.78; front roof coping bump at v 127.75-128.25). OSM 128.00.
# S side (Winthrop St face): roof returns stop at v 122.00 (16.60-16.71 at v 122.00-122.14, 15 returns along the
#   whole length; nothing south of 121.99 above 10 m except the addition). OSM 122.13.
V_S, V_N = 121.98, 127.95
# Street front: the row's line (craig_207 / craig_211): box cornice + gutter top 13.67-13.85 from u -266.1 to
#   -265.6 here (211: to -266.30), brick face u -265.98, one continuous cornice line along the row (Street View).
U_CORNICE, U_WALL = -266.32, -265.98
Z_EAVE = 13.76                      # cornice top / mansard foot (median 13.73-13.78 at u -266.0..-265.6, as at 211)
Z_CORNICE_BOT = 13.20               # Street View: the cornice band sits on the 2nd-floor window heads, as at 211
# Mansard: 13.78 at u -265.65, 13.91 at -265.5, 14.10 at -265.35, 14.30 at -265.2, 14.44 at -265.05, 14.76 at -264.9,
#   15.14 at -264.75, flat roof 16.21-16.28 from -264.45 (strips v 122.6-124 and 126-127.9): the same section as 211
#   (foot -265.62, top -264.38).
U_MANS_FOOT, U_MANS_TOP = -265.62, -264.38
# Flat main roof behind the mansard (370 returns u -264.2..-256.3, v 123.0..127.8, med |res| 0.019; 211's fit runs
#   on across the party line within 0.02 m, so the row reads as one roof): use craig_211's crowned surface,
#   z = 16.31029 - 0.0058756 (u+260) - 0.0073376 (u+260)^2 (+ tiny v term) -> 16.20 at the mansard top, crown 16.31,
#   16.17 at the rear wall. Check here: p50 16.20-16.26 at u -264.3..-263.7 and 16.20-16.22 at u -257..-256.25.
# Main block rear wall: roof p50 16.16-16.22 to u -256.1, mixed at -255.95, the ell plane from -255.5 -> u -255.80
#   (= 211).
U_MAIN_REAR = -255.80


def z_main(u, v=125.0):
    d = u + 260.0
    return 16.31029 - 0.0058756 * d - 0.0073376 * d * d - 0.000365 * (v - 130.9)


U_CROWN = -260.0 - 0.0058756 / (2 * 0.0073376)
# S parapet (Winthrop face). Level part: p50 16.66-16.68 at v 122.0-122.2 over u -264..-256.6. The roof ramps up to
#   it: p50 16.62 at v 122.3, 16.56 at 122.4, 16.48 at 122.5, 16.39 at 122.6, 16.30 at 122.8, roof 16.25-16.28 from
#   122.9. Front corner: the end wall follows the mansard 0.2-0.3 m proud (14.23-14.25 at u -265.66..-265.48,
#   15.14 at -264.84, v 122.0-122.1; 14.18 at (-265.59, 122.33)) and turns up in a curve to the level top (Street View:
#   white coping, scrolled). Rear corner: 16.56-16.58 to u -255.9, then down (15.96 at -255.8, Street View: the coping
#   drops in a scroll onto the ell's bay).
V_PAR = 122.33                      # parapet thickness (top flat 16.70 to here)
V_RAMP = 122.88                     # the roof ramp meets the main roof here
Z_PAR = 16.70
PAR_TOP = [(U_WALL, 13.98), (-265.62, 14.05), (-265.35, 14.40), (-265.05, 14.85), (-264.80, 15.35),
           (-264.55, 15.95), (-264.30, 16.45), (-264.00, Z_PAR), (-256.30, Z_PAR), (-256.05, 16.58),
           (-255.92, 16.35), (U_MAIN_REAR, 16.20)]
Z_RAMP_EDGE = 16.62                 # ramp top at V_PAR
# Chimneys on the S parapet: S1 8 returns 17.22-17.42 at u -262.45..-261.94, v 122.27..122.77; S2 6 returns
#   17.19-17.41 at u -257.78..-257.34, v 122.37..122.76 (roof returns 16.30-16.33 from v 122.8 behind them). They mirror 211's N
#   chimneys (u -262.75..-261.95, -258.15..-257.25).
CHIMNEYS = [("M_Chimney_S1", -262.55, -261.85, V_S, 122.76, 17.42),
            ("M_Chimney_S2", -257.90, -257.22, V_S, 122.80, 17.41)]
# Gabled dormer in the mansard: returns 0.6-1.4 m above the mansard at v 124.47..125.76, peak 15.84 at v 125.04 /
#   15.79 at 125.22 -> centre 125.12; same build as 211's (1.12 wide, eaves 15.30, ridge 15.80).
DORMER_V = (124.54, 125.70)
DORMER_U = (-265.60, -264.45)
DORMER_EAVE, DORMER_RIDGE = 15.30, 15.84
# Rear ell along the N party wall: roof plane z = -48.96476 - 0.00531 u + 0.49569 v (162 returns u -255.4..-250.3,
#   v 123.4..127.85, med |res| 0.021), 26 deg down to the S: 15.76 at the ridge on the party line (= 211's ell, so the
#   ridge meets), 13.84 at v 124.0; from there to the S wall it flattens (13.78-13.93 at v 123.5-124.1: the corbelled
#   cornice / gutter). S wall at v 123.45 (first returns 123.5; Street View: brick wall with two windows and a
#   corbelled cornice, set back from the main block's S face). Rear wall u -249.90 (= 211: returns to -249.95, ground
#   6.3-6.9 from -249.8).
V_ELL_S = 123.45
U_ELL_REAR = -249.90
Z_ELL_RIDGE, Z_ELL_EAVE = 15.76, 13.84


def v_ell(zz, u=-253.0):
    return (zz + 48.96476 + 0.00531 * u) / 0.49569


# Ell chimney at the rear wall: 9 returns 16.00-16.09 at u -250.63..-250.02, v 125.66..126.50; ell roof returns at
#   (-250.68, 125.58) and (-250.76, 126.10) bound it.
CHIMNEY_REAR = ("M_Chimney_Rear", -250.70, U_ELL_REAR, 125.62, 126.56, 16.09)
# Brick bay at the W end of the ell's S wall (Street View Nov 2024, Winthrop St: a tall window in a wall plane that
#   projects from the ell wall on stepped brick corbels, above the wood addition): a flat top at 13.75-14.07 over
#   u -255.3..-254.1, v 122.1..123.6 (higher returns toward u -255.5 are the main block's rear corner); the
#   addition's roof is seen at 9.29-9.54 from u -254.85 -> bay u -255.82..-254.35, S face v 122.20, top 13.90.
BAY = (-255.82, -254.35, 122.20, V_ELL_S + 0.02, 9.30, 13.90)
# One-storey wood-sided addition across the ell's S side (Street View: dark brown horizontal boards, a window to
#   Winthrop St, metal flashing up to the ell wall): shed roof, 35 returns z = 9.21 + 0.36 (v - 121.95)
#   (9.19-9.30 at v 121.86-122.1, 9.36-9.41 at 122.45-122.6, 9.50-9.53 at 122.75-122.8, 9.72 at 123.23), u -254.85..
#   -249.88. No returns at v 122.8..123.4 (shadowed strip next to the ell wall). Extended W to the main block's rear
#   wall (Street View: the boards start at the main block's corner). S face v 121.85.
ADD_U = (-255.82, -249.95)
ADD_V = (121.85, V_ELL_S + 0.02)


def z_add(v):
    return 9.21 + 0.36 * (v - 121.95)


# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.5):
    out = []
    for k in range(41):
        t = k / 40
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


_g = ring_ground(U_CORNICE, U_ELL_REAR, ADD_V[0], V_N)
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)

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

# Shared names / values with craig_207 / craig_211 so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),          # all brick walls (Street View; = craig_211)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),             # front mansard: dark grey slate (= craig_211)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # flat / ell / addition roofs
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # dormer, the S parapet's white coping (= craig_211)
    "MAT_PaintNavy": ((0.09, 0.11, 0.22, 1), 0.6, 0.0),         # box cornice: dark navy (= craig_211)
    "MAT_WoodDeck": ((0.36, 0.29, 0.21, 1), 0.85, 0.0),         # timber (= craig_211's porches): rear-yard retaining wall
    # export pass, review L2: the addition's boards are a weathered dark warm brown (Street View J3mpv h325), not
    # WoodDeck's tan; own material so craig_211's porches keep MAT_WoodDeck
    "MAT_WoodSidingBrown": ((0.12, 0.07, 0.04, 1), 0.85, 0.0),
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


def finish(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zs = [v.co.z for v in bm.verts]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def P(u, v, z):
    return (*G(u, v), z)


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mi=0, side_mi=0):
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1]).material_index = side_mi
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = side_mi
    return finish(name, bm, mats)


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    """Closed prism: `section` is a list of (s, z) across the extrusion axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the two
    end caps take cap_mi."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    f = bm.faces.new(r0)
    f.material_index = cap_mi
    f = bm.faces.new(r1[::-1])
    f.material_index = cap_mi
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        f.material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


def lofted(name, stations, mats, top_mi, side_mi):
    """Closed solid between two v-lines: stations = [(u, v0, v1, z_bot, z_top_at_v0, z_top_at_v1), ...] ordered by u.
    Top faces take top_mi, the rest side_mi."""
    bm = bmesh.new()
    rows = []
    for u, v0, v1, zb, zt0, zt1 in stations:
        rows.append([bm.verts.new(P(u, v0, zb)), bm.verts.new(P(u, v1, zb)),
                     bm.verts.new(P(u, v1, zt1)), bm.verts.new(P(u, v0, zt0))])
    bm.faces.new(rows[0][::-1]).material_index = side_mi
    bm.faces.new(rows[-1]).material_index = side_mi
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new([a[i], b[i], b[j], a[j]])
            f.material_index = top_mi if i == 2 else side_mi
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


# ---- main block: brick walls to the cornice, slate mansard on the street front, crowned flat roof ----
z_top_front = z_main(U_MANS_TOP)
main = [(U_WALL, Z_BASE), (U_MAIN_REAR, Z_BASE), (U_MAIN_REAR, z_main(U_MAIN_REAR)), (U_CROWN, z_main(U_CROWN)),
        (U_MANS_TOP, z_top_front), (U_MANS_FOOT, Z_EAVE), (U_WALL, Z_EAVE)]
# materials: 0 brick, 1 slate, 2 roof membrane, 3 navy (the ledge on top of the wall behind the cornice)
prism("M_Main", main, "v", V_S, V_N, ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_PaintNavy"],
      [0, 0, 2, 2, 1, 3, 0], cap_mi=0)
print("main roof z: mansard top", round(z_top_front, 2), "crown", round(z_main(U_CROWN), 2), "at u",
      round(U_CROWN, 2), "rear", round(z_main(U_MAIN_REAR), 2))
# box cornice at the mansard foot (projects 0.34 m from the brick); the red end brackets are facade detail
add_box("M_Cornice", U_CORNICE, U_WALL + 0.02, V_S, V_N, Z_CORNICE_BOT, Z_EAVE, ["MAT_PaintNavy"])

# ---- S parapet: brick, white coping on top; profile along u, V_S..V_PAR thick ----
# bottom = M_Main's top polyline exactly (no coplanar overlap with the main block's faces)
def main_top(u):
    top = [(U_WALL, Z_EAVE), (U_MANS_FOOT, Z_EAVE), (U_MANS_TOP, z_top_front), (U_CROWN, z_main(U_CROWN)),
           (U_MAIN_REAR, z_main(U_MAIN_REAR))]
    for (a, za), (b, zb) in zip(top, top[1:]):
        if a <= u <= b:
            return za + (zb - za) * (u - a) / (b - a)
    return top[-1][1]


def par_top(u):
    for (a, za), (b, zb) in zip(PAR_TOP, PAR_TOP[1:]):
        if a <= u <= b:
            return za + (zb - za) * (u - a) / (b - a)
    return PAR_TOP[-1][1]


par_us = sorted(set([u for u, _ in PAR_TOP] + [U_MANS_FOOT, U_MANS_TOP, U_CROWN]))
par = [(u, V_S, V_PAR, main_top(u), par_top(u), par_top(u)) for u in par_us]
lofted("M_Parapet_S", par, ["MAT_BrickRed", "MAT_TrimWhite"], top_mi=1, side_mi=0)
# roof ramp behind the parapet: from 16.62 at V_PAR down to the main roof at V_RAMP, on M_Main's roof stations
ramp = [(uu, V_PAR - 0.02, V_RAMP, main_top(uu) - 0.3, Z_RAMP_EDGE, main_top(uu))
        for uu in (U_MANS_TOP, U_CROWN, U_MAIN_REAR + 0.02)]
lofted("M_RoofRamp_S", ramp, ["MAT_RoofMembraneDark"], top_mi=0, side_mi=0)
# chimneys stand 0.02 proud of the S face so their faces never coincide with the parapet's
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:
    add_box(nm, cu0, cu1, cv0 - 0.02, cv1, main_top(cu0) - 0.3, cz, ["MAT_BrickRed"])

# gabled dormer: section in (v, z) extruded along u from the front face back into the mansard
dv0, dv1 = DORMER_V
dmid = (dv0 + dv1) / 2
dsec = [(dv0, Z_EAVE + 0.1), (dv1, Z_EAVE + 0.1), (dv1, DORMER_EAVE), (dmid, DORMER_RIDGE), (dv0, DORMER_EAVE)]
prism("M_Dormer", dsec, "u", DORMER_U[0], DORMER_U[1], ["MAT_TrimWhite", "MAT_Slate"], [0, 0, 1, 1, 0], cap_mi=0)

# ---- rear ell along the N party wall: S half of the gable shared with 211, roof down to the S ----
v_eave = v_ell(Z_ELL_EAVE)
v_ridge = min(v_ell(Z_ELL_RIDGE), V_N)
esec = [(V_ELL_S, Z_BASE), (V_N, Z_BASE), (V_N, Z_ELL_RIDGE), (v_ridge, Z_ELL_RIDGE), (v_eave, Z_ELL_EAVE),
        (V_ELL_S, Z_ELL_EAVE)]
prism("M_Ell", esec, "u", U_MAIN_REAR - 0.02, U_ELL_REAR, ["MAT_BrickRed", "MAT_RoofMembraneDark"],
      [0, 0, 1, 1, 1, 0], cap_mi=0)
print("ell roof: ridge", Z_ELL_RIDGE, "to v", round(v_ridge, 2), "eave", Z_ELL_EAVE, "at v", round(v_eave, 2))
nm, cu0, cu1, cv0, cv1, cz = CHIMNEY_REAR
add_box(nm, cu0, cu1, cv0, cv1, Z_ELL_EAVE + 0.49569 * (cv0 - v_eave) - 0.3, cz, ["MAT_BrickRed"])

# ---- brick bay at the ell's W end, over the addition ----
bu0, bu1, bv0, bv1, bz0, bz1 = BAY
add_box("M_Bay", bu0, bu1, bv0, bv1, bz0, bz1, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mi=1)

# ---- one-storey wood addition, shed roof down to the S ----
asec = [(ADD_V[0], Z_BASE), (ADD_V[1], Z_BASE), (ADD_V[1], z_add(ADD_V[1])), (ADD_V[0], z_add(ADD_V[0]))]
prism("M_Addition", asec, "u", ADD_U[0], ADD_U[1], ["MAT_WoodSidingBrown", "MAT_RoofMembraneDark"], [0, 0, 1, 0], cap_mi=0)
print("addition roof", round(z_add(ADD_V[0]), 2), "->", round(z_add(ADD_V[1]), 2))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b_ in built:
    print("built", b_)
print("Z_GROUND", round(Z_GROUND_MIN, 2), "..", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
