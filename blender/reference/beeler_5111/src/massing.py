# 5111 Beeler St (OSM way/544174442) massing for CMU Sim. CMU-owned house (1951, 2 storeys + tuck-under garage, brick).
# Re-runnable; rebuilds BEELER_5111 > BEELER_5111_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5111.blend \
#       --python blender/reference/beeler_5111/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/beeler_5111/ref.json
# (src/prof.py writes src/_pts.npy; src/prof2.py prints fine z-max maps; src/walls2.py the wall-return stacks;
#  NOTES.md has the tables and the plane fits).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (597.25, -79.822) (the OSM rectangle's centre), rotated TH = 30.5 deg (the OSM
#       rectangle and the lidar wall stacks agree to < 0.3 deg). u = dx cos + dy sin (+u = NE, along Beeler St),
#       v = -dx sin + dy cos (+v = NW, away from Beeler St). The street front faces -v (SE).
#   Heights below are absolute Z (world).
# Building: a 1951 brick house on the NW side of Beeler St, next to the Forbes-Beeler Apartments lot. Hipped dark grey
# shingle roof with the ridge along the street; a NE gable end (brick, facing 5117); a shallow front-gable bay on the
# NE half of the front (garage door at the drive level, a window on each floor, salmon siding in the gable); the front
# half of the house is 2.1 m wider to the SW than the rear half (lidar: SW wall u -5.79 in front, -3.70 behind), with
# its own hip; an exterior brick chimney on the SW wall of the rear half, just behind that step.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "beeler_5111", "BEELER_5111", "BEELER_5111_MASSING"

OX, OY, TH = 597.25, -79.822, 30.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured walls (walls2.py: vertical stacks of returns z 23-27.3 under the eaves) ----------------
#   NE wall u 4.01 (45 returns, median |res| 0.04), rear wall v 4.17 (59, 0.05), SW wall of the rear half u -3.70
#   (15 returns -3.8..-3.6), SW wall of the front half u -5.78 (22, 0.02), front wall v -3.47 (26, 0.06),
#   front face of the gable bay v -3.84 (45, 0.06). Bay SW side: from the bay roof's SW eave (u 0.30) minus 0.3 m.
MAIN = (-3.70, 4.01, -3.47, 4.17)       # u0, u1, v0, v1: full-depth block
WING = (-5.78, -3.50, -3.47, 0.48)      # front half, 2.1 m wider to the SW; rear wall under its rear eave (v 0.82)
BAY = (0.30, 4.01, -3.84, -3.30)        # front-gable bay, 0.37 m proud of the front wall (face returns u 0.25..4.0)

# ---------------- roof (plane fits over the raw returns, NOTES.md) ----------------
#   Main rear slope  z = 30.716 - 0.707 v (232 returns, median |res| 0.025)
#   Main front slope z = 30.212 + 0.718 v (u -0.3..0.4; 0.013) - the SW half's front slope is the same plane
#       (z = 30.255 + 0.705 v, 94 returns): one continuous front slope from u -6.1 to the NE gable.
#   Ridge (intersection) v 0.35, z 30.46; ridge returns p50/p90 30.35 / 30.41.
#   Eaves (last returns per 0.33 m row): front v -3.88, rear v 4.45, edge z ~27.5-27.8 (gutters ride ~0.2 above the
#   planes); NE rake u 4.18 (returns reach u 4.16, 0.15 past the NE wall, full ridge profile there: a GABLE end).
#   SW hip of the rear half: eave edge u -4.05 (returns 27.64 at u -3.7); ridge level reached at u ~0.3.
#   Front half: own hip at the SW, z = 31.664 + 0.674 u (69 returns, 0.03) -> eave edge u -6.15; rear slope falls
#   NW to an eave at v 0.82 (27.7 at v 0.71); its ridge v -1.53 z 29.15 lies on the main front plane.
#   Bay: front gable, ridge u 2.15 z 29.0 (returns 28.93-28.98 at v -3.7..-2.5), SW slope 0.66 (eave u -0.10),
#   NE slope 0.75 to u 4.14; rake edge v -4.02 (nothing above 23 m beyond v -4.0).
Z_EAVE = 27.50          # top of the eave edge (plane value at the eave line)
FASCIA = 0.22           # roof edge depth: soffit = Z_EAVE - FASCIA
RIDGE_V, RIDGE_Z = 0.35, 30.46
EAVE_F, EAVE_R = -3.88, 4.45
HIP_SW, RIDGE_U0 = -4.05, 0.30          # main roof: SW hip eave edge, where the ridge starts
GABLE_NE, RAKE_NE = MAIN[1], 4.18      # roof returns end at u 4.16
W_HIP, W_EAVE_R = -6.15, 0.82           # front half: SW hip eave edge, rear eave
W_SLOPE = (RIDGE_Z - Z_EAVE) / (RIDGE_V - EAVE_F)     # front slope 0.70, shared with the main front plane
W_RIDGE_V = (Z_EAVE + W_SLOPE * W_EAVE_R - (RIDGE_Z - W_SLOPE * RIDGE_V)) / (2 * W_SLOPE)
W_RIDGE_Z = RIDGE_Z - W_SLOPE * (RIDGE_V - W_RIDGE_V)
W_RIDGE_U0 = -3.70                       # SW hip of the front half: 31.664 + 0.674 u reaches the ridge at u -3.6
B_RIDGE_U, B_RIDGE_Z = 2.15, 29.00      # centred on the bay walls
B_EAVE_U0, B_EAVE_U1 = -0.10, GABLE_NE + 0.09   # SW slope 0.66; NE end stops inside the NE skin (review: the
#   real bay is flush with the NE wall and its roof dies into the main roof; M_Rake_NE finishes the corner)
B_FRONT, B_RAKE = BAY[2], -4.02

# Chimney (16 returns > 29.2 m): top 31.03-31.22 (cap ~31.15) over u -3.95..-3.21, v 0.35..1.50; it straddles the
# rear half's SW wall (u -3.70): an exterior chimney on that wall, just behind the step to the wider front half.
CHIMNEY = (-3.95, -3.21, 0.35, 1.50, 31.15)

# Not modelled (NOTES.md): the 3.6-5.0 m returns NE of the house (trees / shrubs along 5117's drive), the evergreen at
# the SW front corner (crown to z ~26.5), the 2-3 m returns in front of the bay (bushes by the drive), the fence and
# retaining walls along the SW lot line.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.0):
    out = []
    for k in range(21):
        t = k / 20
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (the drive in front of the garage is lowest).
_g = ring_ground(WING[0], MAIN[1], BAY[2], MAIN[3])
Z_GROUND_MIN = min(_g)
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
for me in [m for m in bpy.data.meshes if m.users == 0]:
    bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),        # walls, NE gable, chimney: red-orange brick
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),    # all roof slopes: dark grey asphalt shingle
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),       # soffits, fascias, rake boards
    "MAT_SidingSalmon": ((0.62, 0.36, 0.31, 1), 0.8, 0.0),    # bay gable: salmon horizontal siding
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


def hull(name, pts, link=False):
    """Closed convex solid through grid points [(u, v, z), ...]; coplanar triangles merged."""
    bm = bmesh.new()
    vs = [bm.verts.new((*G(u, v), z)) for u, v, z in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def box(name, u0, u1, v0, v1, z0, z1):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)])


def union(target, others):
    """Exact boolean union of closed solids into target; others are deleted."""
    for i, o in enumerate(others):
        md = target.modifiers.new(f"U{i}", "BOOLEAN")
        md.operation, md.solver, md.object = "UNION", "EXACT", o
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear()
    target.data = me
    me.materials.clear()   # new_from_object leaves an empty slot 0; later appends must land at 0..n
    me.name = target.name
    bpy.data.meshes.remove(old)
    for o in others:
        m = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(m)
    bm = bmesh.new()
    bm.from_mesh(target.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    # concave n-gons (L-shaped tops, notched slopes) -> triangles, so every consumer sees the same surface
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(target.data)
    bm.free()
    return target


def to_local_uv(co):
    dx, dy = co.x - OX, co.y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


Z_SOF = Z_EAVE - FASCIA
Z_WALL_TOP = Z_SOF + 0.08      # walls run up inside the roof solid

# ---- walls: one closed body (full-depth block + wider front half + bay) ----
body = box("M_Body", *MAIN, Z_BASE, Z_WALL_TOP)
union(body, [box("tmp_wing", *WING, Z_BASE, Z_WALL_TOP), box("tmp_bay", *BAY, Z_BASE, Z_WALL_TOP)])
body.data.materials.append(bpy.data.materials["MAT_BrickRed"])

# ---- roof: main hip/gable solid + front-half hip solid + bay gable solid + rake boards, one closed union ----
main_roof = hull("M_Roof", [
    (HIP_SW, EAVE_F, Z_SOF), (HIP_SW, EAVE_R, Z_SOF), (GABLE_NE, EAVE_F, Z_SOF), (GABLE_NE, EAVE_R, Z_SOF),
    (HIP_SW, EAVE_F, Z_EAVE), (HIP_SW, EAVE_R, Z_EAVE), (GABLE_NE, EAVE_F, Z_EAVE), (GABLE_NE, EAVE_R, Z_EAVE),
    (RIDGE_U0, RIDGE_V, RIDGE_Z), (GABLE_NE, RIDGE_V, RIDGE_Z)])
wing_roof = hull("tmp_wroof", [
    (W_HIP, EAVE_F, Z_SOF), (W_HIP, W_EAVE_R, Z_SOF), (0.0, EAVE_F, Z_SOF), (0.0, W_EAVE_R, Z_SOF),
    (W_HIP, EAVE_F, Z_EAVE), (W_HIP, W_EAVE_R, Z_EAVE), (0.0, EAVE_F, Z_EAVE), (0.0, W_EAVE_R, Z_EAVE),
    (W_RIDGE_U0, W_RIDGE_V, W_RIDGE_Z), (0.0, W_RIDGE_V, W_RIDGE_Z)])
# bay: gable along v from its front wall back into the main roof (its ridge meets the main front plane at v -1.72)
B_BACK = RIDGE_V - (RIDGE_Z - B_RIDGE_Z) / W_SLOPE + 0.3
Z_SOF_B = Z_SOF - 0.03     # bay soffit just under the main soffit (no coplanar faces)
bay_roof = hull("M_Bay_Roof", [
    (B_EAVE_U0, B_FRONT, Z_SOF_B), (B_EAVE_U1, B_FRONT, Z_SOF_B), (B_EAVE_U0, B_BACK, Z_SOF_B), (B_EAVE_U1, B_BACK, Z_SOF_B),
    (B_EAVE_U0, B_FRONT, Z_EAVE), (B_EAVE_U1, B_FRONT, Z_EAVE), (B_EAVE_U0, B_BACK, Z_EAVE),
    (B_EAVE_U1, B_BACK, Z_EAVE), (B_RIDGE_U, B_FRONT, B_RIDGE_Z), (B_RIDGE_U, B_BACK, B_RIDGE_Z)])


def main_z(v):
    return RIDGE_Z - (RIDGE_Z - Z_EAVE) * ((RIDGE_V - v) / (RIDGE_V - EAVE_F) if v <= RIDGE_V
                                            else (v - RIDGE_V) / (EAVE_R - RIDGE_V))


def bay_z(u):
    return B_RIDGE_Z - (B_RIDGE_Z - Z_EAVE) * ((B_RIDGE_U - u) / (B_RIDGE_U - B_EAVE_U0) if u <= B_RIDGE_U
                                                else (u - B_RIDGE_U) / (B_EAVE_U1 - B_RIDGE_U))


def chevron(name, along, a0, a1, prof):
    """Closed chevron prism: profile [(t, z), ...] (t = v if along == 'u' else u), extruded along u or v."""
    pt = (lambda a, t, z: (a, t, z)) if along == "u" else (lambda a, t, z: (t, a, z))
    bm = bmesh.new()
    A = [bm.verts.new((*G(*pt(a0, t, z)[:2]), z)) for t, z in prof]
    B = [bm.verts.new((*G(*pt(a1, t, z)[:2]), z)) for t, z in prof]
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new([A[i], A[j], B[j], B[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# rake boards: the roof edge (FASCIA deep, 2 cm proud of the shingles) carried past the gable walls; separate closed
# solids overlapping their roof by 0.1 m (no coplanar faces with it).
RK = 0.02
rakes = [
    chevron("M_Rake_NE", "u", GABLE_NE - 0.10, RAKE_NE,
            [(EAVE_F, Z_EAVE + RK), (RIDGE_V, RIDGE_Z + RK), (EAVE_R, Z_EAVE + RK),
             (EAVE_R, Z_SOF - 0.01), (RIDGE_V, RIDGE_Z - FASCIA), (EAVE_F, Z_SOF - 0.01)]),
    chevron("M_Rake_Bay", "v", B_RAKE, B_FRONT + 0.10,
            [(B_EAVE_U0, Z_EAVE + RK), (B_RIDGE_U, B_RIDGE_Z + RK), (B_EAVE_U1, Z_EAVE + RK),
             (B_EAVE_U1, Z_SOF_B - 0.01), (B_RIDGE_U, B_RIDGE_Z - FASCIA), (B_EAVE_U0, Z_SOF_B - 0.01)]),
]
union(main_roof, [wing_roof])   # shared front plane: one clean solid

# materials by face: slopes = shingle; the NE gable triangle (plane u = GABLE_NE) = brick; the bay gable triangle
# (plane v = B_FRONT) = salmon siding; soffits, fascias and rake faces = white trim.
for ob in [main_roof, bay_roof] + rakes:
    me = ob.data
    for n in ("MAT_RoofShingle", "MAT_TrimWhite", "MAT_BrickRed", "MAT_SidingSalmon"):
        me.materials.append(bpy.data.materials[n])
    for p in me.polygons:
        nz = p.normal.z
        cu, cv = to_local_uv(p.center)
        if nz > 0.3:
            p.material_index = 0
        elif abs(nz) < 0.05 and abs(cu - GABLE_NE) < 0.02:
            p.material_index = 2
        elif abs(nz) < 0.05 and abs(cv - B_FRONT) < 0.02 and B_EAVE_U0 < cu < B_EAVE_U1:
            p.material_index = 3
        else:
            p.material_index = 1

# ---- chimney: exterior, from the base to the measured cap ----
cu0, cu1, cv0, cv1, ctop = CHIMNEY
ch = box("M_Chimney", cu0, cu1, cv0, cv1, Z_BASE, ctop)
ch.data.materials.append(bpy.data.materials["MAT_BrickRed"])

built = []
for o in coll.objects:
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
    o["z_base"], o["z_top"] = round(min(zs), 2), round(max(zs), 2)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    built.append((o.name, round(min(zs), 2), round(max(zs), 2), len(o.data.polygons), "non-manifold edges", nm))
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("W_RIDGE", round(W_RIDGE_V, 3), round(W_RIDGE_Z, 3), "W_SLOPE", round(W_SLOPE, 3), "B_BACK", round(B_BACK, 2))
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(g["result"].get("worst_cells", [])[:12]))
    bpy.ops.wm.save_mainfile()
