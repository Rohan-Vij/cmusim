# 207 S. Craig St. / Crepes Parisiennes (OSM way/173057615) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds CRAIG_207 > CRAIG_207_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_207.blend \
#       --python blender/reference/craig_207/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_207/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.07 deg CCW from world (the OSM outline's long edges, 5.074 / 5.104 deg):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (rear, Zebina Way side; the S. Craig St front faces -u), +v = north (toward 205 S. Craig).
#   NB craig_205 uses 4.957 deg: its v values are 0.51 m lower than this frame's at u -260 (v207 = v205 + 0.51).
# Building: a narrow 19th-c. brick row house (one of the row of four flat-roofed 3-storey houses between 205 and
# Winthrop St), Crepes Parisiennes on the ground floor:
#   - main block (front 10 m): two brick storeys + a slate mansard storey on the street front with one gabled dormer,
#     a cream box cornice at the mansard foot, flat roof behind (crowned 0.15 m), N firewall parapet and a chimney;
#   - shed block (middle 6 m): three storeys, roof sloping down to the N (15.9 at the S party wall, 13.9 at v 143.85),
#     a brick rear parapet; a light well / low roof (10.7) N of it;
#   - rear annex (last 5.4 m): one tall storey in tan siding, flat roof used as a deck (wood railing), two stainless
#     kitchen exhaust stacks (Street View, Zebina Way, Nov 2020).
# 209 S. Craig (way/173057616) shares the S party wall (same roof heights, no seam in the lidar); 205 S. Craig
# (craig_205, its storefront addition and its house) is N across a ~0.35-0.5 m gap.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_207", "CRAIG_207", "CRAIG_207_MASSING"

TH = 5.07
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Side walls. S: party wall with 209 at the OSM edge v 139.92 (roofs continue at the same height across it; the
#   annex's S edge returns stop at v 140.0-140.1, nothing at 139.75). N: the front roof's N parapet returns
#   (16.55-16.60) run at v 145.38-145.65 and the lower returns at v 145.5-145.75 (12-15 m, raw-point check 0.7-1.3 m
#   under a 145.72 edge) are the wall face; 205's S gutter (14.8) starts at v 146.2. OSM N edge 145.75. Set 145.66.
V_S, V_N = 139.92, 145.66
# Street front. The flat ledge at z 13.72-13.84 (n 9-11 per 0.25 m bin) runs from u -266.30 to -265.65: the top of
#   the box cornice + gutter at the mansard foot. Nothing at u -266.5..-266.3 above 7.8 m (wires only). Street View
#   (Sep 2026): the cream box cornice projects ~0.3 m from the brick; the brick face is set at u -265.98
#   (OSM -265.61; 205's addition face is u -265.86 in this frame, Street View shows the two about flush).
U_CORNICE, U_WALL = -266.32, -265.98
Z_EAVE = 13.75                      # cornice top / mansard foot (median 13.75)
Z_CORNICE_BOT = 13.20               # Street View: cornice band ~0.55 m tall above the 2nd-floor window heads
# Mansard (front slope of the main block): returns off the dormer give z = 14.2 at u -265.40, 15.7 at -264.60:
#   slope 1.88 (62 deg); foot (13.75) at u -265.65, top (16.25) at u -264.32.
U_MANS_FOOT, U_MANS_TOP = -265.65, -264.32
# Flat main roof behind the mansard: 412 returns u -264.4..-256.6, z = -659.356 - 5.18634 u - 0.0099556 u^2
#   + 0.00198 v (med |res| 0.013): crowned, 16.25 at the mansard top, 16.39 at u -260.47, 16.23 at -256.5.
#   Main block rear wall: the roof drops at u -256.25..-255.75 -> rear wall u -256.00.
U_MAIN_REAR = -256.00
U_CROWN = -260.47


def z_main(u, v=142.8):
    return -659.356 - 5.18634 * u - 0.0099556 * u * u + 0.00198 * v


# N firewall parapet over the flat roof: returns 16.55-16.60 at v 145.38-145.65, u -261.9..-257.3.
PARAPET_N = (U_MANS_TOP, U_MAIN_REAR, 145.45, V_N, 16.58)
# Chimney on the N party wall: 6 returns z 16.95-17.52 at u -262.79..-262.11, v 145.12-145.54.
CHIMNEY = (-262.92, -261.98, 145.02, V_N, 17.52)
# Gabled dormer centred in the mansard (Street View: white-trimmed gable, one sash): returns 0.6-1.4 m above the
#   mansard at v 142.23..143.34, u -265.60..-265.10; peak 15.81 at v 142.79; side eaves 15.3-15.5.
DORMER_V = (142.22, 143.36)
DORMER_U = (-265.60, -264.45)      # front face .. buried in the mansard (mansard z 16.0 there)
DORMER_EAVE, DORMER_RIDGE = 15.30, 15.85
# Shed block (middle third, three storeys): roof plane z = 85.342 - 0.4985 v - 0.0012 u (183 returns,
#   u -255.4..-250.6, med |res| 0.016): 15.89 at the S wall, 13.80 at its N edge v 144.10.
# Step behind the main block's rear wall: the 0.7 m strip u -256.0..-255.32 reads 15.0-15.7 (median 15.4) over the
#   shed's width, between the main roof (16.2) and the shed plane (raw-point check: shed model 1.2-1.4 m low there).
REAR_STEP = (-256.02, -255.32, 15.40)   # E edge: 15.2-15.55 returns to u -255.34, shed plane from -255.30
U_SHED_REAR = -249.85               # rear brick wall face: shed returns to u -250.3, annex deck from -249.8
V_SHED_N = 144.10                   # on-plane returns (13.73-13.84) to v 144.16; well returns from 144.12


def z_shed(v, u=-253.0):
    return 85.342 - 0.4985 * v - 0.0012 * u


# Rear parapet of the shed (brick, Street View: steps down to the N): returns 15.9-16.0 at v 140-141,
#   14.4-14.9 at v 142.5-143.5 in u -250.3..-249.85: about the shed plane + 0.25.
SHED_PARAPET = (-250.25, U_SHED_REAR, 0.25)
# Wedge behind the main block's N rear corner: u -256.0..-255.0, v 143.85..145.7; returns 15.0 at u -255.75,
#   14.3 at -255.25, 13.6 at -255.0 (sloping down to the E; a stair / skylight roof). N of the rear step.
WEDGE = (U_MAIN_REAR - 0.02, -255.00, V_SHED_N, V_N, 15.10, 13.65)
# Light-well / low roof N of the shed: 51 returns z 10.68-10.75 (median 10.71), u -255.18..-250.36, v 144.1..145.7.
WELL = (-255.00, U_SHED_REAR, V_SHED_N, V_N, 10.72)
# Rear annex: deck roof z 10.97 flat (u -249.8..-244.64, v 140.10..145.62, med |res| 0.02); railing returns to
#   12.0 on its edges (facade detail). E edge: last deck returns u -244.64-244.71, the big tree crown (z 16-20) over
#   it beyond; OSM -244.14. S edge v 140.0 (returns from 140.0), N edge 145.62.
ANNEX = (U_SHED_REAR, -244.50, V_S + 0.03, 145.68, 10.98)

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


_g = ring_ground(U_CORNICE, ANNEX[1], V_S, V_N)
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

# Shared names / values with the other heroes (craig_205 next door) so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),          # all brick walls (Street View Sep 2026; = craig_205)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),             # front mansard: grey slate (= craig_205)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # flat / shed roofs: dark rolled roofing (Google 3D)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # box cornice (cream-white), dormer trim (= craig_205)
    "MAT_SidingTan": ((0.66, 0.58, 0.45, 1), 0.85, 0.0),        # rear annex: tan horizontal siding (SV Zebina Wy 2020)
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


# ---- main block: brick walls to the cornice, slate mansard on the street front, crowned flat roof ----
# section in (u, z), extruded along v over the full width
z_top_front = z_main(U_MANS_TOP)
main = [(U_WALL, Z_BASE), (U_MAIN_REAR, Z_BASE), (U_MAIN_REAR, z_main(U_MAIN_REAR)), (U_CROWN, z_main(U_CROWN)),
        (U_MANS_TOP, z_top_front), (U_MANS_FOOT, Z_EAVE), (U_WALL, Z_EAVE)]
# materials: 0 brick, 1 slate, 2 roof membrane, 3 trim (the ledge on top of the wall behind the cornice)
prism("M_Main", main, "v", V_S, V_N, ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_TrimWhite"],
      [0, 0, 2, 2, 1, 3, 0], cap_mi=0)
print("main roof z: mansard top", round(z_top_front, 2), "crown", round(z_main(U_CROWN), 2), "rear",
      round(z_main(U_MAIN_REAR), 2))
# box cornice at the mansard foot (projects 0.34 m from the brick)
add_box("M_Cornice", U_CORNICE, U_WALL + 0.02, V_S, V_N, Z_CORNICE_BOT, Z_EAVE, ["MAT_TrimWhite"])
# N firewall parapet and the chimney on the N party wall
pu0, pu1, pv0, pv1, pz = PARAPET_N
add_box("M_Parapet_N", pu0, pu1, pv0, pv1, z_main(pu0) - 0.3, pz, ["MAT_BrickRed"])
cu0, cu1, cv0, cv1, cz = CHIMNEY
add_box("M_Chimney", cu0, cu1, cv0, cv1, z_main(cu0) - 0.3, cz, ["MAT_BrickRed"])
# gabled dormer: section in (v, z) extruded along u from the front face back into the mansard
dv0, dv1 = DORMER_V
dmid = (dv0 + dv1) / 2
dsec = [(dv0, Z_EAVE + 0.1), (dv1, Z_EAVE + 0.1), (dv1, DORMER_EAVE), (dmid, DORMER_RIDGE), (dv0, DORMER_EAVE)]
prism("M_Dormer", dsec, "u", DORMER_U[0], DORMER_U[1], ["MAT_TrimWhite", "MAT_Slate"], [0, 0, 1, 1, 0], cap_mi=0)

# ---- shed block: roof sloping down to the N, brick rear parapet ----
ssec = [(V_S, Z_BASE), (V_SHED_N, Z_BASE), (V_SHED_N, z_shed(V_SHED_N)), (V_S, z_shed(V_S))]
prism("M_Shed", ssec, "u", U_MAIN_REAR - 0.02, U_SHED_REAR, ["MAT_BrickRed", "MAT_RoofMembraneDark"], [0, 0, 1, 0],
      cap_mi=0)
spu0, spu1, spd = SHED_PARAPET
psec = [(V_S, z_shed(V_S) - 0.3), (V_SHED_N, z_shed(V_SHED_N) - 0.3), (V_SHED_N, z_shed(V_SHED_N) + spd),
        (V_S, z_shed(V_S) + spd)]
prism("M_Shed_Parapet", psec, "u", spu0, spu1, ["MAT_BrickRed"], [0, 0, 0, 0], cap_mi=0)
su0, su1, sz = REAR_STEP
add_box("M_RearStep", su0, su1, V_S, V_SHED_N, Z_BASE, sz, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mi=1)
print("shed roof z", round(z_shed(V_S), 2), "->", round(z_shed(V_SHED_N), 2))
# wedge behind the main block's N rear corner (sloping down to the E)
wu0, wu1, wv0, wv1, wz0, wz1 = WEDGE
prism("M_Wedge", [(wu0, Z_BASE), (wu1, Z_BASE), (wu1, wz1), (wu0, wz0)], "v", wv0, wv1,
      ["MAT_BrickRed", "MAT_RoofMembraneDark"], [0, 0, 1, 0], cap_mi=0)
# light well / low roof N of the shed
lu0, lu1, lv0, lv1, lz = WELL
add_box("M_LowRoof_N", lu0, lu1, lv0, lv1, Z_BASE, lz, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mi=1)

# ---- rear annex (tan siding, flat deck roof) ----
au0, au1, av0, av1, az = ANNEX
add_box("M_Annex", au0 - 0.02, au1, av0, av1, Z_BASE, az, ["MAT_SidingTan", "MAT_RoofMembraneDark"], top_mi=1)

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
