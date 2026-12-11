# 205 S. Craig St. (OSM way/172944549) massing for CMU Sim.
# Re-runnable; rebuilds CRAIG_205 > CRAIG_205_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_205.blend \
#       --python blender/reference/craig_205/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_205/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fit.py and
# src/cross.py fit the roof planes, src/stacks.py lists returns above the roof envelope). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +4.957 deg CCW from world (the OSM outline's long edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (rear, away from S. Craig St: the street front faces -u), +v = north (toward 203 S. Craig).
# Building: an old 2.5-storey house on the E side of S. Craig St (CMU, map code 2SC): a grey slate roof (ridge along
# u, 49 deg slopes) hipped at the rear and hipped on the front S half, with a front gable on the N half of the street
# end, and a cross gable through the middle (gable ends on the N and S walls). A two-storey flat-roofed storefront
# addition fills the front yard to the sidewalk (buff brick ground floor with a big storefront window, red vertical
# cladding above with a ribbon window, dark cornice, a railing with coloured diamond panels on the parapet).
# 207 S. Craig (Crepes Parisiennes, flat roof 16.4) is attached on the S; 203 S. Craig (craig_203) is N across a
# ~0.4 m gap at the eaves.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_205", "CRAIG_205", "CRAIG_205_MASSING"

TH = 4.957
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main roof planes (fit.py, med |res| 0.03 m), ~49 deg:
#   S slope z = -154.122 + 1.1557 v (u -257..-255.5) / -148.345 + 1.1155 v (u -250..-248)
#   N slope z =  192.633 - 1.1631 v (u -257..-255.5) /  190.934 - 1.1508 v (u -250..-248)
#   -> ridge v 149.50; raw ridge returns peak 18.45-18.58 (rounded ridge cap), planes meet at 18.69. Ridge set 18.60.
# Eaves (prof.py, on-plane returns per 0.25 m): S: the 49 deg plane reaches z 14.88 at v 146.22, then a flat box
#   gutter / eave 14.80-14.94 out to v 145.70 (gap 145.5-145.75, then 207's parapet at 16.4-16.6).
#   N: on-plane returns to v 152.6 (z 14.97), then a gap down to z 9.4 at v 152.6-153.0, then 203's eave (14.77).
RIDGE_V, RIDGE_Z = 149.50, 18.60
SLOPE_S, SLOPE_N = 1.134, 1.157
EAVE_S_V, EAVE_N_V = 146.22, 152.65          # where the 49 deg planes stop (z 14.88 / 14.96)
GUTTER_S_V = 145.70                          # outer edge of the S box gutter
# Rear (E) hip: on-plane returns of the N half (30, med |res| 0.027): z = -268.118 - 1.1494 u (49 deg, as the sides)
#   -> reaches 14.88 at u -246.21 and the ridge (18.6) at -249.45 (raw ridge returns 18.4-18.5 to u -249.5). Then a
#   flat box gutter 14.74-14.88 out to u -245.65 (OSM E edge -245.63; nothing E of -245.6 but the big rear tree,
#   z 17-22, whose crown hangs over the hip's S half).
EAVE_E_U, RIDGE_E_U, GUTTER_E_U = -246.21, -249.45, -245.65
# Front (W) hip on the S half: 18 returns u -260.2..-257.2, v 146.3..148.4: z = 270.721 + 0.9833 u (44.5 deg, med |res|
# 0.024) -> eave (14.88) u -260.18, ridge end -256.40. The flat addition roof (14.1) runs E to u -260.2 there.
EAVE_W_U, RIDGE_W_U = -260.18, -256.40
# Front gable on the N half of the street end (Google 3D: grey gable face with a white-trimmed attic window above the
# addition roof; top-down: the N slope runs on to the street end while the S half is hipped).
#   N slope: z = 191.739 - 1.1573 v (60 returns, u -260.9..-258.5) = the main N plane (0.02 m apart at v 151).
#   S slope: z = -148.563 + 1.1034 v (22 returns, 48 deg) -> ridge v 150.53, z 17.53 (raw peak 17.40-17.47).
#   Gable face: returns to u -261.0 (17.3-17.4 at v 150.3-150.7), the addition roof (14.0-14.1) from u -261.33 W.
FG_RIDGE_V = 150.53
FG_RIDGE_Z = RIDGE_Z - SLOPE_N * (FG_RIDGE_V - RIDGE_V)     # 17.41, on the main N plane
FG_EAVE_S_V = 148.14                                         # S slope reaches 14.90
FG_FACE_U, FG_RAKE_U, FG_END_U = -261.00, -261.08, -256.50   # wall face, rake board, buried end
# Cross gables (cross.py / grid.py, 118 returns above the main planes), one on each slope, gable ends on the S and N
# walls; the two are 0.6 m apart in u (Google top-down: the S one sits a little further E):
#   S: ridge u -252.15, z 17.45-17.5 (v 146-147.5), sides ~1.0/m (16.0 at u -253.5, 15.6 at -250.25); full height at
#      v 146.0, so the gable face is on the S eave line v 145.72. Dies into the main S slope at v 148.5.
#   N: ridge u -252.75, z 17.6-17.73 (v 151-153), sides ~1.0/m (16.1 at u -254.5, 15.3-15.6 at -250.5). It continues
#      over the gap into 203's roof to v 155.5 (203's lane); this model stops at the middle of the gap, v 152.85.
# (name, ridge u, ridge z, slope, v0, v1)
CROSS = [("M_CrossGable_S", -252.15, 17.50, 1.0, 145.72, 149.50),
         ("M_CrossGable_N", -252.75, 17.70, 1.0, 149.50, 152.85)]
# Walls (no clean wall returns): 0.25-0.3 m inside the eaves. W wall of the main body at the hip eave (the addition
# roof reaches it); the front gable projects 0.55 m W of it over the addition roof.
MAIN_WALL = (EAVE_W_U + 0.05, GUTTER_E_U - 0.30, 145.95, 152.35)
FG_WALL = (FG_FACE_U, MAIN_WALL[0] + 0.01, FG_EAVE_S_V + 0.25, MAIN_WALL[3])
FASCIA_D = 0.26
# Storefront addition (Street View Sep 2026): flat roof z = 6.090 - 0.0319 u - 0.0025 v (235 returns, med |res|
# 0.010: 14.17 at the street, 14.07 at the house). W face: railing / coping returns 14.69-14.90 at u -266.1..-265.75,
# nothing W of -266.25 except a sign canopy ledge at z 10.0-10.1 (u -266.25..-265.75, v 145.8-148.5, the entrance
# with the "Carnegie Mellon University" sign). S edge: railing 14.84-14.94 at v 145.5-145.9 (207's parapet starts at
# v 145.25). N edge: railing 14.9-15.3 at v 153.0-153.1, the gap to 203 below it (z 8-12).
ADD = (-266.15, MAIN_WALL[0] + 0.01, 145.55, 153.15)
ADD_ROOF_Z = (14.17, 14.07)          # at the street (W) end, at the house (E) end
ADD_COPING_Z, ADD_COPING_W = 14.32, 0.30   # dark coping band; the coloured-diamond railing (top ~14.85) is facade detail
# Recessed entrance (facades pass, Street View Sep 2026 head-on: the door and a narrow sidelight sit back under the
# canopy between the storefront window and the buff-brick S pier; lidar: the canopy / recess-head returns at z 10.0-10.1
# run from u -266.25 back to -265.50, so the door plane is ~0.65 m behind the street face). Grid v from the head-on
# view (69 px/m at the storefront): storefront window v 152.60..148.60, recess v 148.60..146.40, S pier 146.40..145.55.
ENTRY_V = (146.40, 148.60)
ENTRY_D = 0.65
ENTRY_HEAD = 10.00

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


_g = ring_ground(ADD[0], MAIN_WALL[1], ADD[2], ADD[3])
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

# Shared names / values with the other heroes so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # main house walls: dark red brick (Street View, gap)
    "MAT_BuffBrick": ((0.62, 0.48, 0.32, 1), 0.9, 0.0),       # addition: buff / tan brick ground floor + N side
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),           # all pitched roofs: grey slate (Google 3D, top-down)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),       # fascias, rake boards, soffits (Google 3D: white trim)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # addition flat roof
    "MAT_TrimDark": ((0.12, 0.10, 0.09, 1), 0.8, 0.0),        # addition cornice / coping (Street View: dark band)
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),     # painted siding on the gable faces (review: Street View
                                                              # 5UmyR... h118 p28 + Google 3D W oblique); shared value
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


def zS(v):
    return RIDGE_Z - SLOPE_S * (RIDGE_V - v)


def zN(v):
    return RIDGE_Z - SLOPE_N * (v - RIDGE_V)


# ---- storefront addition: flat roof (slight fall to the house), dark coping on the W, S and N edges ----
au0, au1, av0, av1 = ADD
bm = bmesh.new()
zw, ze = ADD_ROOF_Z
ar0 = au0 + ENTRY_D                                        # the main block starts at the door plane
zr0 = zw + (ze - zw) * (ar0 - au0) / (au1 - au0)
lo = [bm.verts.new(P(u, v, Z_BASE)) for u, v in ((ar0, av0), (au1, av0), (au1, av1), (ar0, av1))]
hi = [bm.verts.new(P(u, v, z)) for (u, v), z in zip(((ar0, av0), (au1, av0), (au1, av1), (ar0, av1)), (zr0, ze, ze, zr0))]
bm.faces.new(hi).material_index = 1
bm.faces.new(lo[::-1])
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
finish("M_Addition", bm, ["MAT_BuffBrick", "MAT_RoofMembrane"])
# street strip in front of the door plane: the storefront part (N), the S pier and the head over the entrance recess
zst = round((zw + zr0) / 2, 3)
add_box("M_Addition_FrontN", au0, ar0, ENTRY_V[1], av1, Z_BASE, zst, ["MAT_BuffBrick", "MAT_RoofMembrane"], top_mi=1)
add_box("M_Addition_FrontS", au0, ar0, av0, ENTRY_V[0], Z_BASE, zst, ["MAT_BuffBrick", "MAT_RoofMembrane"], top_mi=1)
add_box("M_Addition_EntryHead", au0, ar0, ENTRY_V[0], ENTRY_V[1], ENTRY_HEAD, zst, ["MAT_BuffBrick", "MAT_RoofMembrane"],
        top_mi=1)
cw = ADD_COPING_W
add_box("M_Addition_CopingW", au0, au0 + cw, av0, av1, zw - 0.35, ADD_COPING_Z, ["MAT_TrimDark"])
add_box("M_Addition_CopingS", au0 + cw, au1, av0 - 0.01, av0 + cw, ze - 0.35, ADD_COPING_Z, ["MAT_TrimDark"])
add_box("M_Addition_CopingN", au0 + cw, au1, av1 - cw, av1, ze - 0.35, ADD_COPING_Z, ["MAT_TrimDark"])

# ---- main body walls + the front-gable bay wall over the addition roof ----
Z_SOFFIT = round(zS(EAVE_S_V) - FASCIA_D, 2)
add_box("M_Main_Walls", *MAIN_WALL, Z_BASE, Z_SOFFIT, ["MAT_BrickRed"])
add_box("M_FrontGable_Wall", *FG_WALL, ADD_ROOF_Z[1] - 0.05, Z_SOFFIT, ["MAT_SidingWhite"])   # review: painted siding

# ---- main roof: hipped at the rear and on the front, closed solid with a boxed fascia ----
zes, zen = zS(EAVE_S_V), zN(EAVE_N_V)
u0, u1, v0, v1 = EAVE_W_U, EAVE_E_U, EAVE_S_V, EAVE_N_V
bm = bmesh.new()
b = [bm.verts.new(P(u, v, Z_SOFFIT)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
t = [bm.verts.new(P(u, v, z)) for (u, v), z in zip(((u0, v0), (u1, v0), (u1, v1), (u0, v1)), (zes, zes, zen, zen))]
rw = bm.verts.new(P(RIDGE_W_U, RIDGE_V, RIDGE_Z))
re = bm.verts.new(P(RIDGE_E_U, RIDGE_V, RIDGE_Z))
bm.faces.new(b[::-1]).material_index = 1                       # soffit
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new([b[i], b[j], t[j], t[i]]).material_index = 1  # fascia
bm.faces.new([t[0], t[1], re, rw])                             # S slope
bm.faces.new([t[2], t[3], rw, re])                             # N slope
bm.faces.new([t[3], t[0], rw])                                 # W hip
bm.faces.new([t[1], t[2], re])                                 # E hip
finish("M_Main_Roof", bm, ["MAT_Slate", "MAT_TrimWhite"])
print("main eaves z", round(zes, 2), round(zen, 2), "ridge", RIDGE_V, RIDGE_Z, "soffit", Z_SOFFIT)

# S box gutter / eave from the plane's foot out to the measured edge
add_box("M_Eave_S", EAVE_W_U, GUTTER_E_U, GUTTER_S_V, EAVE_S_V + 0.02, Z_SOFFIT, zes, ["MAT_Slate", "MAT_TrimWhite"],
        top_mi=0, side_mi=1)
add_box("M_Eave_E", EAVE_E_U - 0.02, GUTTER_E_U, EAVE_S_V + 0.02, EAVE_N_V, Z_SOFFIT, zes, ["MAT_Slate", "MAT_TrimWhite"],
        top_mi=0, side_mi=1)

# ---- front gable on the N half of the street end ----
fgs = [(FG_EAVE_S_V, Z_SOFFIT), (EAVE_N_V, Z_SOFFIT), (EAVE_N_V, zen), (FG_RIDGE_V, FG_RIDGE_Z),
       (FG_EAVE_S_V, zS(EAVE_S_V))]
prism("M_FrontGable_Roof", fgs, "u", FG_RAKE_U, FG_END_U, ["MAT_Slate", "MAT_TrimWhite", "MAT_Slate"],
      [1, 1, 0, 0, 1], cap_mi=1)
print("front gable ridge", round(FG_RIDGE_V, 2), round(FG_RIDGE_Z, 2))

# ---- cross gables (gable ends on the S and N walls) ----
for name, xu, xz, xsl, xv0, xv1 in CROSS:
    half = (xz - zes) / xsl
    xs = [(xu - half, Z_SOFFIT), (xu + half, Z_SOFFIT), (xu + half, zes), (xu, xz), (xu - half, zes)]
    prism(name, xs, "v", xv0, xv1, ["MAT_Slate", "MAT_TrimWhite"], [1, 1, 0, 0, 1], cap_mi=1)
    print(name, "u", round(xu - half, 2), "..", round(xu + half, 2))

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
