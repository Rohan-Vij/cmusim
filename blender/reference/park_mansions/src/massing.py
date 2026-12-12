# Park Mansions (5023 Frew St / OSM way/544174646) massing for CMU Sim.
# Re-runnable; rebuilds PARK_MANSIONS > PARK_MANSIONS_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/park_mansions.blend \
#       --python blender/reference/park_mansions/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/park_mansions/ref.json with
# src/fit.py (edge extremes per slice), src/zstat.py (z percentiles in a box), src/grid.py (coded max-z grid) and
# src/hgrid.py (coded height-above-DEM grid); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -19.2 deg (CW) from world (OSM edges -19.0..-19.3, lidar faces agree):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs to bearing 109.2 (ESE, toward Frew St), v to bearing 19.2 (NNE, toward Tech St / Highmark Center).
# Building: Park Mansions, 10-storey luxury apartment block (1926-27, condominiums today, 108 units). Dark
#   red-brown brick shaft on a light limestone / cast-stone base, stone-trimmed top storey and cornice band, raised
#   corner pavilions with copper-capped parapet piers, flat roof with a long brick penthouse spine. Google 3D.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "park_mansions", "PARK_MANSIONS", "PARK_MANSIONS_MASSING"

TH = -19.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof outline (fit.py, roof returns z > 64, per 0.25-1 m slice extremes, p50; wall returns z 60-64 agree):
#   S face: SW corner pavilion u 514.70..519.85 at v -367.40; middle u 519.85..532.10 at v -366.02;
#           SE corner pavilion u 532.10..537.38 at v -367.30   (pavilions project 1.3 m)
#   E face: SE pavilion u 537.38 (v -367.30..-356.60); S block u 536.30 (-356.60..-352.10);
#           light-court face u 533.03 [532.91..533.16] (-352.10..-330.10); N block u 536.00 (-330.10..-325.60);
#           NE pavilion u 536.90 (-325.60..-314.72)
#   N face: NE pavilion u 531.70..536.90 at v -314.72; middle u 519.40..531.70 at v -315.98;
#           NW pavilion u 514.28..519.40 at v -314.85
#   W face: N part u 514.28 (v -314.85..-330.20); u 516.75 (-330.20..-336.10); centre recess u 519.65
#           (-336.10..-346.30); u 516.80 (-346.30..-352.15); S part u 514.70 (-352.15..-367.40)
#   (W face N vs S differ by 0.4 m in the lidar, kept as measured.)
OUTLINE = [
    (514.70, -367.40), (519.85, -367.40), (519.85, -366.02), (532.10, -366.02), (532.10, -367.30),
    (537.38, -367.30), (537.38, -356.60), (536.30, -356.60), (536.30, -352.10), (533.03, -352.10),
    (533.03, -330.10), (536.00, -330.10), (536.00, -325.60), (536.90, -325.60), (536.90, -314.72),
    (531.70, -314.72), (531.70, -315.98), (519.40, -315.98), (519.40, -314.85), (514.28, -314.85),
    (514.28, -330.20), (516.75, -330.20), (516.75, -336.10), (519.65, -336.10), (519.65, -346.30),
    (516.80, -346.30), (516.80, -352.15), (514.70, -352.15),
]

# Roof levels (zstat.py, interior boxes): membrane p50 66.42-66.54 everywhere (SW 66.42, SE 66.45, NW 66.45,
#   NE 66.46, centre 66.54). Parapet ring p50 67.32-67.43 on every face (S middle 67.25-67.39, N middle 67.36,
#   E court 67.32, W recess 67.34-67.36).
Z_ROOF = 66.47
Z_PARAPET, PARAPET_W = 67.40, 0.40

# Corner pavilions (grid.py 0.33 m, base 66.8 step 0.25): each pavilion's outer end face carries a raised parapet
#   band ~1.6 m deep, top p50 68.1 (max 68.3), and its long-side face a raised pier ~1.4 x 3 m at the inner end,
#   top 68.2 (copper caps in Google 3D). (name, u0, u1, v0, v1, top)
RAISED = [
    ("M_PavSW_End", 514.70, 519.85, -367.40, -365.75, 68.10),
    ("M_PavSW_Pier", 514.70, 516.10, -359.90, -356.60, 68.20),
    ("M_PavSE_End", 532.10, 537.38, -367.30, -365.70, 68.10),
    ("M_PavSE_Pier", 535.95, 537.38, -359.40, -356.60, 68.20),
    ("M_PavNW_End", 514.28, 519.40, -316.50, -314.85, 68.10),
    ("M_PavNW_Pier", 514.28, 515.70, -325.40, -322.60, 68.20),
    ("M_PavNE_End", 531.70, 536.90, -316.40, -314.72, 68.10),
    ("M_PavNE_Pier", 535.50, 536.90, -325.60, -322.60, 68.20),
]

# Rooftop penthouse spine (fit/ext of returns z > 69.8, 1-99 % extremes; zstat tops):
#   S penthouse  u 523.32..528.25, v -357.22..-353.66, top p50 70.86 (coping 71.0-71.1)
#   S corridor   u 523.25..526.43, v -353.23..-343.9,  top p50 70.68 (edges 70.9)
#   centre block u 526.3..529.80,  v -343.97..-338.66, top p50 71.20 (p95 71.41), vent to 72.46 at u ~528.6, v -340.5
#   N corridor   u 523.07..526.28, v -338.38..-329.36, top p50 70.77
#   N penthouse  u 523.02..527.92, v -329.08..-324.81, top p50 70.86
#   chimney N    u 524.78..526.43, v -321.36..-319.56, top 69.5-69.9
#   chimney S    u 525.13..526.35, v -362.43..-360.48, top 69.1-69.45
SPINE = [  # (name, u0, u1, v0, v1, top, material)
    ("M_PenthouseS", 523.20, 528.35, -357.35, -353.50, 70.95, "MAT_BrickBrown"),
    ("M_CorridorS", 523.15, 526.45, -353.50, -343.90, 70.75, "MAT_BrickBrown"),
    ("M_PenthouseC", 526.35, 529.90, -344.00, -338.55, 71.25, "MAT_BrickBrown"),
    ("M_CorridorN", 523.00, 526.35, -338.55, -329.20, 70.80, "MAT_BrickBrown"),
    ("M_PenthouseN", 522.95, 528.05, -329.20, -324.70, 70.95, "MAT_BrickBrown"),
    ("M_ChimneyN", 524.70, 526.50, -321.45, -319.45, 69.80, "MAT_BrickBrown"),
    ("M_ChimneyS", 525.05, 526.45, -362.55, -360.40, 69.40, "MAT_BrickBrown"),
    ("M_VentC", 528.20, 529.10, -341.00, -340.10, 72.40, "MAT_MetalPanel"),
]

# Low pieces (hgrid.py height above DEM + zstat.py on raw points):
#   E entrance pavilion on the light court (Frew St side): u 532.69..535.36, v -345.22..-336.67, flat top p50 44.50
#     (parapet p95 45.2), ground 35.2-35.4 -> ~9 m, two storeys of limestone base.
#   E entrance terrace / canopy in front of it: u 534.26..537.82, v -346.01..-338.06, top p50 38.46 (p5-p95 38.36-38.84,
#     flat), ~3 m above the DEM.
#   W terrace (balustraded, light stone in Google 3D) in the W recess: u 514.48..516.54, v -342.93..-329.99,
#     top p50 35.32 (flat), ground ~31.8 -> ~3.5 m.
#   W vestibule block against the W centre recess: u 516.78..519.13, v -338.89..-335.78, top p50 41.17 (~9 m).
E_PAV = (533.03, 535.40, -345.40, -336.60, 44.55)
E_PAV_PARAPET = 45.15
E_TERRACE = (535.40, 537.45, -346.00, -338.10, 38.45)
W_TERRACE = (514.28, 516.75, -343.20, -330.20, 35.35)
W_VEST = (516.75, 519.65, -339.10, -336.10, 41.17)

# Not modelled (NOTES.md): trees W and NW of the tower (crowns to z ~52, u 500-513), trees S of the S face on the
#   Frew St slope (u 513-521 and 533-547, v -368..-377, 4-9 m), shrubs / low walls on the E side N of the terrace
#   (u 533-536, v -334.7..-329.1, 2-3 m, not flat), Highmark Center (neighbour W).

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
    "MAT_BrickBrown": ((0.27, 0.15, 0.11, 1), 0.88, 0.0),    # shaft: dark red-brown brick (Google 3D, all faces)
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.8, 0.0),      # base storeys, top-storey trim, terraces (shared name)
    "MAT_RoofMembrane": ((0.20, 0.20, 0.21, 1), 0.85, 0.0),  # dark grey flat roof (imagery; shared name)
    "MAT_CopperRoof": ((0.36, 0.55, 0.47, 1), 0.6, 0.3),     # verdigris parapet caps on the pavilions (shared name)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # roof vent (shared name)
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
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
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
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def ear_clip(ring):
    """triangulate a simple CCW polygon (list of (u, v)) -> list of CCW index triples."""
    idx = list(range(len(ring)))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = ring[i0], ring[i1], ring[i2]
            if cross(a, b, c) <= 1e-9:
                continue                                   # reflex or collinear corner
            if any(cross(a, b, ring[q]) >= -1e-9 and cross(b, c, ring[q]) >= -1e-9 and cross(c, a, ring[q]) >= -1e-9
                   for q in idx if q not in (i0, i1, i2)):
                continue                                   # another vertex inside the ear
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
    tris.append(tuple(idx))
    return tris


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slots: 0 walls, 1 top, 2 bottom.
    The caps are ear-clipped in (u, v) so concave outlines are filled correctly."""
    bm = bmesh.new()
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in ring_uv]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in ring_uv]
    n = len(ring_uv)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = 0
    if n == 4:
        bm.faces.new(hi).material_index = 1
        bm.faces.new(list(reversed(lo))).material_index = 2
    else:
        for a, b, c in ear_clip(ring_uv):
            bm.faces.new([hi[a], hi[b], hi[c]]).material_index = 1
            bm.faces.new([lo[c], lo[b], lo[a]]).material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in (wall, top, bottom or wall):
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2)))
    return ob


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", roof=None):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, roof or wall)


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1."""
    inner = inset(outer, d)
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])      # outer face
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])      # inner face
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])      # top
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])      # bottom
    return add_mesh(name, V, F, [mat])


def signed_area(ring):
    return 0.5 * sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
                     for i in range(len(ring)))


assert signed_area(OUTLINE) > 0, "OUTLINE must be CCW"

# ---- tower ----
z_ground = ground_min([G(u, v) for u, v in OUTLINE]) - 1.0
prism("M_Tower", OUTLINE, z_ground, Z_ROOF, "MAT_BrickBrown", "MAT_RoofMembrane")
ring_wall("M_Parapet", OUTLINE, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickBrown")
for nm, u0, u1, v0, v1, zt in RAISED:
    box(nm, u0, u1, v0, v1, Z_PARAPET - 0.10, zt, "MAT_Limestone", "MAT_CopperRoof")

# ---- rooftop spine ----
for nm, u0, u1, v0, v1, zt, mat in SPINE:
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt, mat, "MAT_RoofMembrane" if mat == "MAT_BrickBrown" else mat)

# ---- low pieces ----
for nm, (u0, u1, v0, v1, zt), mat in (("M_EntrancePavilionE", E_PAV, "MAT_Limestone"),
                                      ("M_TerraceW", W_TERRACE, "MAT_Limestone"),
                                      ("M_VestibuleW", W_VEST, "MAT_Limestone")):
    zg = ground_min([G(u, v) for u, v in rect(u0, u1, v0, v1)]) - 1.0
    box(nm, u0, u1, v0, v1, zg, zt, mat, "MAT_RoofMembrane")
# (facade pass) the E "terrace" is the main door's suspended copper marquee (user photosphere Apr 2024, E driveway):
# a thin slab at the lidar top over open paving, so it is no longer a solid block down to the ground.
E_CANOPY_Z0 = 38.00
box("M_TerraceE", *E_TERRACE[:4], E_CANOPY_Z0, E_TERRACE[4], "MAT_CopperRoof", "MAT_CopperRoof")
pu0, pu1, pv0, pv1, pz = E_PAV
ring_wall("M_EntrancePavilionE_Parapet", rect(pu0 + 0.05, pu1, pv0, pv1), 0.30, pz - 0.10, E_PAV_PARAPET,
          "MAT_Limestone")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps({k: v for k, v in r.items() if k != "worst_cells"}))
    print("WORST", json.dumps(r.get("worst_cells", [])[:25]))
    bpy.ops.wm.save_mainfile()
