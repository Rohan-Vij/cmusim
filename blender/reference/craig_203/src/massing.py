# 203 S. Craig St. (OSM way/172658859) massing for CMU Sim.
# Re-runnable; rebuilds CRAIG_203 > CRAIG_203_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_203.blend \
#       --python blender/reference/craig_203/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_203/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fits.py fits the
# roof planes, src/stacks.py lists the chimney returns). NOTES.md has the tables.
# Frames (identical to craig_205, the twin next door, so the two models share one grid):
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +4.957 deg CCW from world:
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (rear, away from S. Craig St: the street front faces -u), +v = north (toward 201 S. Craig).
# Building: an old 2.5-storey brick house on the E side of S. Craig St (CMU). Street front: yellow-painted brick
# with a decorated front gable (yellow clapboard, dark charcoal trim, bracketed cornice), entrance "203" on the S
# with a stoop. Side walls dark red brick. Roof (brown asphalt shingle): a main gable/hip roof with the ridge along
# u, hipped at both ends; a front gable over the N part of the street end (its N slope is the main N plane); a rear
# gable over the S half of the rear; a cross gable on each side (S: two short ones, the first continuing 205's N cross
# gable; N: a wide one with a tall chimney at its face); three brick chimneys on the N side.
# 205 S. Craig (craig_205) is S across a ~0.3 m gap at the eaves; 201 S. Craig (private, way/173057992) is ~1 m N.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_203", "CRAIG_203", "CRAIG_203_MASSING"

TH = 4.957
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main roof (fits.py, 87 / 145 returns, med |res| 0.03 m):
#   S slope z = -163.452 + 1.1550 v (49 deg), N slope z = 203.772 - 1.1715 v (49.5 deg) -> ridge v 157.86-157.94,
#   planes meet at 18.81-18.86; raw ridge returns 18.66-18.74 (rounded cap). Ridge set 18.80.
#   The planes reach the eave height 14.90 at v 154.42 (S) and 161.22 (N).
#   W hip (17 returns, 0.025): z = 283.701 + 1.0317 u -> eave 14.90 at u -260.54, ridge (18.80) at -256.76.
#   E hip (16 returns, 0.035): z = -240.324 - 1.0378 u -> eave 14.90 at u -245.93, ridge at -249.73.
RIDGE_V, RIDGE_Z = 157.88, 18.80
EAVE_S_V, EAVE_N_V = 154.42, 161.22
EAVE_W_U, EAVE_E_U = -260.54, -245.93
RIDGE_W_U, RIDGE_E_U = -256.76, -249.73
Z_EAVE = 14.90
# Eave boxes (prof.py): S: flat 14.75-14.94 from the plane's foot out to v 152.95 (the open gap to 205 is
#   152.65-152.95, wall returns down to z 9.4 in it); N: flat 14.77-14.90 out to v 161.75; E: to u -245.85;
#   W: the S part of the street end ends at u -260.6..-261.0.
GUTTER_S_V, GUTTER_N_V = 152.95, 161.75
GUTTER_E_U, GUTTER_W_U = -245.85, -260.85
Z_GUTTER = 14.85
# Walls: N wall returns (z 9.4-12.75) at v 160.8-161.2 -> 161.05. The S wall is not seen (the gap to 205 is too
#   narrow); set with the same eave overhang as the N (0.7 m) and the OSM width (7.24 m): 153.70. Street wall at
#   -260.70 (front gable face -260.75 with its rake to -260.95; Street View: the gable face is flush with the wall);
#   rear wall 0.3 m inside the E gutter.
WALL = (-260.70, -246.15, 153.70, 161.05)
FASCIA_D = 0.28
# Front gable over the N part of the street end (Street View Sep 2026: the decorated yellow gable, apex N of the
# facade centre; lidar u -261.1..-259.4): S slope 1.15 from the ridge v 158.85 (raw peak 17.66 at v 158.84-158.97)
# down to 14.9 at v 156.45, a short flat eave to 156.25; the N slope is the main N plane (17.68 at v 158.85).
FG_RIDGE_V, FG_RIDGE_Z = 158.85, 17.66
FG_EAVE_S_V, FG_EDGE_S_V = 156.45, 156.25
FG_RAKE_U, FG_END_U = -260.95, -257.50
# Rear gable over the S half of the rear (fits.py: S z = -160.918 + 1.1378 v, N z = 192.402 - 1.1131 v, 21 / 25
# returns, 0.045 / 0.018 -> ridge v 156.97, z 17.68); returns reach u -246.0; the N half of the rear is the E hip.
RG_RIDGE_V, RG_RIDGE_Z = 156.97, 17.68
RG_EAVE_S_V, RG_EAVE_N_V = 154.53, 159.47
RG_RAKE_U, RG_END_U = -245.90, -250.00
# Cross gables (max-return ridge per 0.4 m slice, sides ~1.0/m):
#   S1: 205's N cross gable continues across the gap to v 153.75: ridge u -252.75, z 17.70 (= craig_205's
#       M_CrossGable_N, which stops at v 152.85), then a dip (max 16.5) at v 153.8-154.2.
#   S2: 203's own: ridge u -252.10, z 17.53 at v 154.2-156.2, dies into the main S slope at v ~156.6.
#   N:  ridge u -253.20, z 17.80 (17.5-17.9) at v 159-161, sides 1.0 (16.5 at u -254.5, 16.0 at -251.5 at v 161),
#       from the main N slope to the N eave line 161.75, with the tall chimney C2 at its face.
# (name, ridge u, ridge z, slope, v0, v1)
# Export fix (review defect 1): S1 starts at v 152.84, 1 cm inside craig_205's N cross gable (which ends at v 152.85),
# so the ridge the lidar shows unbroken across the gap has no open slot; this also buries M_Eave_S's fascia segment
# under S1 (M_Eave_S itself still ends at 152.95: the eave gap to 205 is real).
S1_V0 = 152.84
CROSS = [("M_CrossGable_S1", -252.75, 17.70, 1.0, S1_V0, 153.80),
         ("M_CrossGable_S2", -252.10, 17.53, 1.0, 153.80, 157.00),
         ("M_CrossGable_N", -253.20, 17.80, 1.0, 158.60, GUTTER_N_V)]
# Chimneys (stacks.py, returns 2-4.7 m above the N plane; Street View: brick, the front one N of the front gable):
# (name, u0, u1, v0, v1, top)
CHIMNEYS = [("M_Chimney_1", -258.65, -257.25, 160.35, 161.10, 18.38),
            ("M_Chimney_2", -253.40, -252.35, 160.90, 161.55, 19.45),
            ("M_Chimney_3", -248.85, -248.00, 160.55, 161.20, 17.70)]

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


_g = ring_ground(*WALL)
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
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),          # side + rear walls, chimneys: dark red brick (= craig_205)
    "MAT_PaintedBrickYellow": ((0.58, 0.36, 0.08, 1), 0.85, 0.0),  # street wall: mustard-painted brick (SV, ~sRGB 200/160/78)
    "MAT_SidingYellow": ((0.62, 0.40, 0.10, 1), 0.85, 0.0),     # gable faces: mustard clapboard, a shade lighter (SV)
    "MAT_RoofShingleBrown": ((0.36, 0.23, 0.18, 1), 0.85, 0.0),  # all pitched roofs: brown asphalt shingle (shared)
    "MAT_TrimCharcoal": ((0.20, 0.20, 0.22, 1), 0.8, 0.0),      # fascias, rakes, soffits, cornice (Street View)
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mi=0, side_mi=0, west_mi=None):
    """Box in G. Side faces in order S (v0), E (u1), N (v1), W (u0); west_mi overrides the W (street) face."""
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1]).material_index = side_mi
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = west_mi if (i == 3 and west_mi is not None) else side_mi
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


ROOF = ["MAT_RoofShingleBrown", "MAT_TrimCharcoal", "MAT_SidingYellow"]
Z_SOFFIT = round(Z_EAVE - FASCIA_D, 2)

# ---- walls: dark red brick, yellow-painted street wall ----
add_box("M_Main_Walls", *WALL, Z_BASE, Z_SOFFIT, ["MAT_BrickRed", "MAT_PaintedBrickYellow"], west_mi=1)

# ---- main roof: ridge along u, hipped at both ends, closed solid with a boxed fascia ----
u0, u1, v0, v1 = EAVE_W_U, EAVE_E_U, EAVE_S_V, EAVE_N_V
bm = bmesh.new()
b = [bm.verts.new(P(u, v, Z_SOFFIT)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
t = [bm.verts.new(P(u, v, Z_EAVE)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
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
finish("M_Main_Roof", bm, ROOF[:2])

# ---- box eaves / gutters round the main roof ----
add_box("M_Eave_S", GUTTER_W_U, GUTTER_E_U, GUTTER_S_V, EAVE_S_V + 0.02, Z_SOFFIT, Z_GUTTER, ROOF[:2], 0, 1)
add_box("M_Eave_N", GUTTER_W_U, GUTTER_E_U, EAVE_N_V - 0.02, GUTTER_N_V, Z_SOFFIT, Z_GUTTER, ROOF[:2], 0, 1)
add_box("M_Eave_W", GUTTER_W_U, EAVE_W_U + 0.02, EAVE_S_V + 0.02, EAVE_N_V - 0.02, Z_SOFFIT, Z_GUTTER, ROOF[:2], 0, 1)
add_box("M_Eave_E", EAVE_E_U - 0.02, GUTTER_E_U, EAVE_S_V + 0.02, EAVE_N_V - 0.02, Z_SOFFIT, Z_GUTTER, ROOF[:2], 0, 1)


def zN(v):
    return RIDGE_Z - (RIDGE_Z - Z_EAVE) * (v - RIDGE_V) / (EAVE_N_V - RIDGE_V)


# ---- front gable (N part of the street end); its N slope is the main N plane ----
fgs = [(FG_EDGE_S_V, Z_SOFFIT), (EAVE_N_V, Z_SOFFIT), (EAVE_N_V, Z_EAVE), (FG_RIDGE_V, FG_RIDGE_Z),
       (FG_EAVE_S_V, Z_EAVE), (FG_EDGE_S_V, Z_EAVE)]
prism("M_FrontGable_Roof", fgs, "u", FG_RAKE_U, FG_END_U, ROOF, [1, 1, 0, 0, 1, 1], cap_mi=2)

# ---- rear gable (S half of the rear) ----
rgs = [(EAVE_S_V + 0.03, Z_SOFFIT), (RG_EAVE_N_V, Z_SOFFIT), (RG_EAVE_N_V, Z_EAVE), (RG_RIDGE_V, RG_RIDGE_Z),
       (RG_EAVE_S_V, Z_EAVE), (EAVE_S_V + 0.03, Z_EAVE)]
prism("M_RearGable_Roof", rgs, "u", RG_END_U, RG_RAKE_U, ROOF, [1, 1, 0, 0, 1, 1], cap_mi=2)

# ---- cross gables (gable ends on the S and N eave lines) ----
for name, xu, xz, xsl, xv0, xv1 in CROSS:
    half = (xz - Z_EAVE) / xsl
    xs = [(xu - half, Z_SOFFIT), (xu + half, Z_SOFFIT), (xu + half, Z_EAVE), (xu, xz), (xu - half, Z_EAVE)]
    # S1 / S2 end caps are the seam with 205 and the valley between them, not gable walls: roofing, not siding
    # (review defect 4; replaces the 1 cm F_*_Cap_skin / F_S_XGable_skin roofing skins that z-fought at range)
    prism(name, xs, "v", xv0, xv1, ROOF, [1, 1, 0, 0, 1], cap_mi=0 if name[-2:] in ("S1", "S2") else 2)
    print(name, "u", round(xu - half, 2), "..", round(xu + half, 2))

# ---- chimneys ----
for name, cu0, cu1, cv0, cv1, ctop in CHIMNEYS:
    add_box(name, cu0, cu1, cv0, cv1, Z_SOFFIT, ctop, ["MAT_BrickRed"])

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
