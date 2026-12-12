"""Wesley W. Posvar Hall (University of Pittsburgh, formerly Forbes Quadrangle), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/posvar_hall.blend \
        --python blender/reference/posvar_hall/src/massing.py

Rebuilds POSVAR_HALL > POSVAR_HALL_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/154268802, 230 S Bouquet St.  1975-78, brutalist, concrete; consortium incl. Johnstone Newcomer & Valentour
under Max Abramowitz.  "Five stories" (height cap so it would not compete with the Carnegie Institute).

Plan frame TH = 18.6 deg CCW from east (all long OSM edges are 18.5-18.8 deg):  u runs ENE (along Forbes Ave),
v runs NNW.   x = u cos TH - v sin TH,  y = u sin TH + v cos TH.   Numbers are from the 2024 USGS 3DEP lidar points
(ref.json, analysed in src/_an*.py, _edges.py, _units.py) unless marked EST.  See NOTES.md.

  M_Ground        ground storey, ground .. 7.0 (EST), south faces recessed to the OSM line under the cantilever (EST)
  M_Main          storeys 2-5 on the lidar outline, 7.0 .. lower roof 24.77
  M_Upper         setback top tier (north bar, south bar + SW cooling block, west spine, cross-link), .. 30.07
  M_Parapet_Low   0.5 m parapet ring on the lower roof edge, top 25.5
  M_Parapet_Up    0.4 m parapet ring on the top tier, top 30.6
  M_Sky_1..5      galleria lean-to skylights between the bars, glazing 25.75 (north) .. 27.0 (south), v -128..-133.5
  M_RoofBox_W     raised roof box on the west wing (26.27, rim 26.9) + M_Bump_W (25.97)
  M_CT_Frame_A..C cooling-tower casings on the SW block (walls to 33.4), M_CT_Fan_1..6 fan decks (31.65) + shrouds (33.35)
  M_Units         14 rooftop units on the top tier (31.4-31.5)
  M_Piers         projecting concrete piers on an ~18.3 m grid (N/S faces top 24.25, SW block / west face 29.2-29.3)
  M_Pav_1..3      one-storey pavilions along the north (Hillman plaza) face, roof 7.3, parapet 7.85
  M_Notch         low volume in the re-entrant corner between the west wing and the main block, 11.5
  M_Link_NW       link block / enclosed passageway running NW from the west wing toward David Lawrence Hall, 24.77
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/posvar_hall/ref.json"
SLUG_COLL = "POSVAR_HALL"

TH = math.radians(18.6)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers (lidar)
Z_LOW = 24.77        # lower roof (west wing, ledge ring round the top tier, east notch), median of 3600 cells
Z_LOW_PAR = 25.50    # lower-roof parapet / rim
Z_UP = 30.07         # top tier roof
Z_UP_PAR = 30.60     # top tier parapet
Z_G = 7.0            # EST: top of the ground storey (2.4 grade + 4.6 m)

# lidar outline of storeys 2-5 (CCW).  North face v -99.2 (OSM -98.9), east u -732.5 (OSM -733.3), south v -150.2
# (OSM -148.3), SW block south v -163.3 (OSM -160.8), west u -868.0 / west wing -871.3, wing north end v -45.5.
BASE = [(-868.0, -163.3), (-808.0, -163.3), (-808.0, -150.2), (-732.5, -150.2), (-732.5, -99.2), (-834.3, -99.2),
        (-834.3, -109.5), (-842.0, -109.5), (-842.0, -45.5), (-871.3, -45.5), (-871.3, -127.0), (-868.0, -127.0)]
# ground storey: south faces at the OSM line, i.e. recessed ~2 m under the cantilevered upper floors (EST; the lidar
# can't see under the overhang, Google 3D shows a dark colonnade at the base of both south faces)
GROUND = [(-868.0, -160.8), (-808.0, -160.8), (-808.0, -148.3), (-732.5, -148.3)] + BASE[4:]

# top tier: north bar v -102.0 (u -832..-735.5, deeper to v -126 west of u -772), south bar v -133.3..-147.0
# (u -868..-735.5) with the SW cooling block flush to v -163.3 (u -868..-808), joined by the west spine
# (u -850.5..-844.5) and a cross-link (u -795.5..-772.0).  Between them a lower-roof courtyard (UP_HOLE) holds
# skylights 2-4.  Outline of the whole tier = UPPER, built from the four pieces below.
VB = -133.3
UPPER = [(-868.0, -163.3), (-808.0, -163.3), (-808.0, -147.0), (-735.5, -147.0), (-735.5, VB), (-772.0, VB),
         (-772.0, -116.0), (-735.5, -116.0), (-735.5, -102.0), (-832.0, -102.0), (-832.0, -112.5), (-845.0, -112.5),
         (-845.0, -102.5), (-850.5, -102.5), (-850.5, VB), (-868.0, VB)]
UP_S = [(-868.0, -163.3), (-808.0, -163.3), (-808.0, -147.0), (-735.5, -147.0), (-735.5, VB), (-868.0, VB)]
UP_N = [(-850.5, -126.0), (-772.0, -126.0), (-772.0, -116.0), (-735.5, -116.0), (-735.5, -102.0), (-832.0, -102.0),
        (-832.0, -112.5), (-845.0, -112.5), (-845.0, -102.5), (-850.5, -102.5)]
UP_SPINE = (-850.5, -844.5, VB, -126.0)
UP_LINK = (-795.5, -772.0, VB, -126.0)
UP_HOLE = (-844.5, -795.5, VB, -126.0)

# galleria skylights (glass lets part of the lidar through): u spans, v -128 (low) .. -133.5 (high, against the bar)
SKY_V = (-128.0, VB)
SKY_Z = (25.75, 27.0)
SKY_U = [(-866.0, -850.5), (-844.5, -830.5), (-828.0, -812.5), (-809.5, -795.5), (-772.0, -757.5)]

ROOFBOX_W = (-865.5, -845.0, -65.5, -50.0, 26.27, 26.90)
BUMP_W = (-858.0, -853.5, -49.8, -47.8, 25.97)       # review: 0.3 m south of the first fit

# cooling towers: three casings (2 fans each), fan centres on v -155.3
CT_FRAMES = [(-867.2, -847.4), (-846.7, -827.6), (-826.2, -809.4)]
CT_V = (-160.4, -149.8)
CT_TOP = 33.40
FAN_U = [-862.8, -853.2, -843.3, -833.3, -823.3, -813.8]
FAN_V = -155.3
FAN_R_IN, FAN_R_OUT = 3.0, 3.55
FAN_DECK, FAN_TOP = 31.65, 33.35

UNITS = [(-853.0, -849.0, -146.0, -141.0, 31.50),     # review: lidar cluster u -853..-849, v -146..-141 (-848.2, -845.2, -126.3, -123.3, 31.20),
         (-835.2, -831.2, -145.8, -140.8, 31.48), (-835.2, -830.2, -119.3, -114.8, 31.46),
         (-816.7, -812.2, -109.3, -104.8, 31.46), (-816.7, -811.7, -145.3, -140.8, 31.48),
         (-809.7, -805.2, -109.8, -104.8, 31.46), (-809.2, -805.2, -145.3, -140.8, 31.46),
         (-780.7, -775.2, -109.8, -104.8, 31.42), (-779.7, -775.2, -144.8, -140.3, 31.42),
         (-762.2, -757.2, -109.3, -104.8, 31.46), (-761.7, -757.2, -144.8, -140.3, 31.45),
         (-756.2, -750.2, -108.8, -104.8, 31.44), (-755.7, -750.7, -144.8, -140.3, 31.44)]

# projecting piers (lidar tops; 1.2 m wide).  (u0, u1, v0, v1, top)
PW = 0.6
PIERS = []
for uc in (-829.6, -811.2, -793.1, -774.7, -756.4, -738.2):        # north face, out to v -97.6
    PIERS.append((uc - PW, uc + PW, -99.6, -97.6, 24.25))
for uc in (-792.3, -774.4, -756.0, -737.9):                         # south face, out to v -151.8 (to the ground wall)
    PIERS.append((uc - PW, uc + PW, -151.8, -148.0, 24.25))
for uc in (-865.8, -848.0, -829.4, -811.3):                         # SW block south face, out to v -165.0
    PIERS.append((uc - PW, uc + PW, -165.0, -160.5, 29.20))
for vc in (-160.9, -148.1, -135.5):                                 # west face, out to u -870.0
    PIERS.append((-870.0, -867.6, vc - PW, vc + PW, 29.30))
for vc in (-113.9, -101.1):                                         # west wing west face (EST projection)
    PIERS.append((-872.9, -870.9, vc - PW, vc + PW, 24.25))

PAVS = [(-810.6, -794.0), (-792.2, -775.6), (-773.9, -753.6)]       # north pavilions, v -99.2 .. -93.0
PAV_V = (-99.4, -93.0)
PAV_TOP, PAV_PAR = 7.30, 7.85

NOTCH = (-842.0, -834.3, -109.5, -101.5, 11.5)
LINK = [(-871.0, -64.0), (-873.2, -64.0), (-881.8, -45.3), (-877.6, -43.3), (-874.0, -50.8), (-871.0, -50.8)]

MATS = {
    "MAT_Concrete": (0.66, 0.64, 0.60, 1),
    "MAT_RoofMembrane": (0.55, 0.55, 0.53, 1),
    "MAT_GlassAtrium": (0.20, 0.26, 0.30, 1),
    "MAT_MetalGrey": (0.45, 0.46, 0.47, 1),
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def dem_at(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - X0) / CELL)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / CELL)), 0), NY - 1)
    return float(DZ[j, i])


def gz(ring, buf=1.0):
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    best = min(dem_at(u, v) for u in np.linspace(min(us) - buf, max(us) + buf, 24)
               for v in np.linspace(min(vs) - buf, max(vs) + buf, 24))
    return best - 0.6


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.15 if "Glass" in n else 0.85

PLAN = {}


def finish(name, bm, wall_mat, roof_mat, roof_min_nz=0.3):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > roof_min_nz else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def area(ring):
    return 0.5 * sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
                     for i in range(len(ring)))


def ccw(ring):
    return ring if area(ring) > 0 else ring[::-1]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def add_prism(bm, ring, z0, ztop):
    ring = ccw(ring)
    f = ztop if callable(ztop) else (lambda u, v: ztop)
    n = len(ring)
    lo = [bm.verts.new((*W(u, v), z0)) for u, v in ring]
    hi = [bm.verts.new((*W(u, v), f(u, v))) for u, v in ring]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def prism(name, ring, z0, ztop, wall_mat="MAT_Concrete", roof_mat="MAT_RoofMembrane"):
    """Closed prism over a plan ring (u, v); ztop is a number or a function (u, v) -> z."""
    PLAN[name] = [W(u, v) for u, v in ccw(ring)]
    bm = bmesh.new()
    add_prism(bm, ring, z0, ztop)
    return finish(name, bm, wall_mat, roof_mat)


def boxes(name, items, z0=None, wall_mat="MAT_Concrete", roof_mat="MAT_RoofMembrane"):
    """One object of several closed boxes: items are (u0, u1, v0, v1, top[, bottom])."""
    bm = bmesh.new()
    for it in items:
        u0, u1, v0, v1, top = it[:5]
        bot = it[5] if len(it) > 5 else (z0 if z0 is not None else gz(rect(u0, u1, v0, v1)))
        add_prism(bm, rect(u0, u1, v0, v1), bot, top)
    return finish(name, bm, wall_mat, roof_mat)


def offset_in(ring, t):
    """Inward miter offset of a CCW ring (inward = left of each edge)."""
    ring = ccw(ring)
    n = len(ring)
    out = []
    for i in range(n):
        p0, p1, p2 = np.array(ring[i - 1]), np.array(ring[i]), np.array(ring[(i + 1) % n])
        d1 = (p1 - p0) / np.linalg.norm(p1 - p0)
        d2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        n1 = np.array([-d1[1], d1[0]])
        n2 = np.array([-d2[1], d2[0]])
        a, b = p0 + n1 * t, p1 + n2 * t
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            out.append(tuple(p1 + n1 * t))
            continue
        s = ((b[0] - a[0]) * d2[1] - (b[1] - a[1]) * d2[0]) / den
        out.append(tuple(a + d1 * s))
    return out


def add_ring_wall(bm, ring, t, z0, z1):
    """Closed wall of thickness t inside the outline ring (outer face on the ring); t < 0 puts the wall outside
    the ring (a parapet round a courtyard hole)."""
    outer = ccw(ring)
    inner = offset_in(outer, t)
    n = len(outer)
    ol = [bm.verts.new((*W(u, v), z0)) for u, v in outer]
    oh = [bm.verts.new((*W(u, v), z1)) for u, v in outer]
    il = [bm.verts.new((*W(u, v), z0)) for u, v in inner]
    ih = [bm.verts.new((*W(u, v), z1)) for u, v in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ol[i], ol[j], oh[j], oh[i]))      # outer face
        bm.faces.new((il[j], il[i], ih[i], ih[j]))      # inner face
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))      # top
        bm.faces.new((ol[j], ol[i], il[i], il[j]))      # bottom


def ring_wall(name, rings, t, z0, z1, wall_mat="MAT_Concrete", roof_mat="MAT_Concrete"):
    bm = bmesh.new()
    for r in rings:
        add_ring_wall(bm, r, t, z0, z1)
    return finish(name, bm, wall_mat, roof_mat)


def circle(uc, vc, r, n=12):
    return [(uc + r * math.cos(2 * math.pi * k / n), vc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ------------------------------------------------------------------------------------------------ build
Z0 = gz(BASE)
print(f"ground base z0 = {Z0:.2f}")

prism("M_Ground", GROUND, Z0, Z_G)
prism("M_Main", BASE, Z_G, Z_LOW)
# M_Upper from non-overlapping rectangles (quads only: the concave UP_N ngon triangulated into self-overlapping
# roof faces, review).  Same plan as UP_S + UP_N + spine + link.
UP_RECTS = [(-868.0, -808.0, -163.3, VB), (-808.0, -735.5, -147.0, VB),            # UP_S
            (-850.5, -845.0, -126.0, -102.5), (-845.0, -832.0, -126.0, -112.5),     # UP_N
            (-832.0, -772.0, -126.0, -102.0), (-772.0, -735.5, -116.0, -102.0),
            UP_SPINE, UP_LINK]
bm = bmesh.new()
for r in UP_RECTS:
    add_prism(bm, rect(*r), Z_LOW, Z_UP)
finish("M_Upper", bm, "MAT_Concrete", "MAT_RoofMembrane")
PLAN["M_Upper"] = [W(u, v) for u, v in ccw(UPPER)]
ring_wall("M_Parapet_Low", [BASE], 0.5, Z_LOW, Z_LOW_PAR)
bm = bmesh.new()
add_ring_wall(bm, UPPER, 0.4, Z_UP, Z_UP_PAR)
add_ring_wall(bm, rect(*UP_HOLE), -0.4, Z_UP, Z_UP_PAR)     # review: no overlap with the courtyard walls
finish("M_Parapet_Up", bm, "MAT_Concrete", "MAT_Concrete")

# galleria skylights: lean-to against the south bar, low edge on the north
for k, (u0, u1) in enumerate(SKY_U, 1):
    vn, vs = SKY_V
    zn, zs = SKY_Z
    prism(f"M_Sky_{k}", rect(u0, u1, vs, vn), Z_LOW - 0.3,
          lambda u, v, vn=vn, vs=vs, zn=zn, zs=zs: zn + (vn - v) / (vn - vs) * (zs - zn),
          wall_mat="MAT_Concrete", roof_mat="MAT_GlassAtrium")

u0, u1, v0, v1, top, rim = ROOFBOX_W
prism("M_RoofBox_W", rect(u0, u1, v0, v1), Z_LOW - 0.3, top)
ring_wall("M_RoofBox_W_Rim", [rect(u0, u1, v0, v1)], 0.4, top, rim)
u0, u1, v0, v1, top = BUMP_W
prism("M_Bump_W", rect(u0, u1, v0, v1), Z_LOW - 0.3, top)

# cooling towers
for k, (u0, u1) in enumerate(CT_FRAMES):
    ring_wall(f"M_CT_Frame_{'ABC'[k]}", [rect(u0, u1, *CT_V)], 0.6, Z_UP - 0.2, CT_TOP,
              wall_mat="MAT_Concrete", roof_mat="MAT_Concrete")
for k, uc in enumerate(FAN_U, 1):
    bm = bmesh.new()
    add_prism(bm, circle(uc, FAN_V, FAN_R_IN), Z_UP - 0.2, FAN_DECK)
    add_ring_wall(bm, circle(uc, FAN_V, FAN_R_OUT), FAN_R_OUT - FAN_R_IN, Z_UP - 0.2, FAN_TOP)
    finish(f"M_CT_Fan_{k}", bm, "MAT_MetalGrey", "MAT_MetalGrey")

boxes("M_Units", [(u0, u1, v0, v1, top, Z_UP - 0.2) for (u0, u1, v0, v1, top) in UNITS],
      wall_mat="MAT_MetalGrey", roof_mat="MAT_MetalGrey")
boxes("M_Piers", [p + (Z0,) for p in PIERS])

for k, (u0, u1) in enumerate(PAVS, 1):
    r = rect(u0, u1, *PAV_V)
    prism(f"M_Pav_{k}", r, gz(r), PAV_TOP)
    ring_wall(f"M_Pav_{k}_Rim", [r], 0.3, PAV_TOP, PAV_PAR)

u0, u1, v0, v1, top = NOTCH
prism("M_Notch", rect(u0, u1, v0, v1), gz(rect(u0, u1, v0, v1)), top)

prism("M_Link_NW", LINK, gz(LINK), Z_LOW)
ring_wall("M_Link_NW_Rim", [LINK], 0.4, Z_LOW, Z_LOW_PAR)

# plan polygons (world x, y) for the facade pass
(ROOT / "blender/reference/posvar_hall/src/_plan.json").write_text(json.dumps(
    {k: [[round(x, 3), round(y, 3)] for x, y in v] for k, v in PLAN.items()}, indent=1))

tris = 0
for o in coll.objects:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
print(f"massing objects {len(coll.objects)}, triangles {tris}")
bpy.ops.wm.save_mainfile()
