# Phipps Center for Sustainable Landscapes (OSM way/392348779) massing for CMU Sim. Not CMU's: Phipps Conservatory
# and Botanical Gardens' net-zero education / research / office building (The Design Alliance Architects, opened
# 2012; LBC, LEED Platinum, WELL Platinum, SITES Platinum), cut into the hill SW of the conservatory's Tropical Forest
# wing, above the lagoon. Re-runnable; rebuilds PHIPPS_CSL > PHIPPS_CSL_MASSING, runs the lidar check and saves:
#   blender -b blender/phipps_csl.blend --python blender/reference/phipps_csl/src/massing.py
# Every number is measured from the USGS 3DEP lidar in ../ref.json (src/prof.py, src/mask.py, src/frame.py);
# see NOTES.md.
#
# Frame B = the bar, TH = -31.0 deg from east (OSM long edges: -31.0 / -31.1 deg):
#   u = x cos + y sin   (WNW -> ESE along the bar)
#   v = -x sin + y cos  (SSW -> NNE; +v = the hill / conservatory side, -v = the lagoon side)
#   x = u cos - v sin,  y = u sin + v cos
# The east parts (north wing, roof monitor) follow the world axes (OSM edges x -265.15 / -244.8 / -243.9, y -737).
#
# Everything is a closed, opaque volume (also the shadow-proxy source).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "phipps_csl", "PHIPPS_CSL", "PHIPPS_CSL_MASSING"

TH = math.radians(-31.0)
CT, ST = math.cos(TH), math.sin(TH)


def W(u, v):
    """frame B -> world (x, y)"""
    return (u * CT - v * ST, u * ST + v * CT)


BASE = -0.3       # lower (lagoon-side) grade 0.2-0.5 along the south face; walls start just below it
ROOF = 9.0        # level-2 roof (green roof), median 8.97-9.00; parapet lip 9.2
DECK = 8.9        # rooftop volumes start just under the green roof
UPPER = 12.85     # level-3 roof (white TPO), median 12.80-12.91

MATS = {
    "MAT_WoodCladding": ((0.42, 0.36, 0.30, 1), 0.85, 0.0),   # reclaimed barn siding (weathered grey-brown)
    "MAT_CSLGlass": ((0.30, 0.38, 0.42, 1), 0.08, 0.0),       # south curtain wall
    "MAT_GreenRoof": ((0.33, 0.42, 0.22, 1), 0.95, 0.0),      # planted roof (edible / native)
    "MAT_RoofMembrane": ((0.86, 0.86, 0.84, 1), 0.85, 0.0),   # white TPO (level 3, rooftop boxes)
    "MAT_SolarPanel": ((0.10, 0.12, 0.17, 1), 0.3, 0.2),      # PV on the monitor roof
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),       # sunshade shelf, stair tower
}

parent = bpy.data.collections[TOP]
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    return ob


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


def prism(name, pts, base, top, wallmat, topmat=None):
    """vertical prism over a world-xy polygon; top = constant or f(x, y) (planar for a sloped roof)."""
    topmat = topmat or wallmat
    mats = [wallmat] if topmat == wallmat else [wallmat, topmat]
    pts = ccw(pts)
    f = top if callable(top) else (lambda x, y: top)
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, base)) for x, y in pts]
    hi = [bm.verts.new((x, y, f(x, y))) for x, y in pts]
    bm.faces.new(lo[::-1])
    cap = bm.faces.new(hi)
    cap.material_index = mats.index(topmat)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return finish(name, bm, mats)


def boxb(name, u0, u1, v0, v1, top, base, wallmat, topmat=None):
    """box in frame B"""
    return prism(name, [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)], base, top, wallmat, topmat)


def prism_u(name, v0, v1, profile, base, wallmat, topmat=None):
    """side profile [(u, z), ...] (west -> east, the roof line) extruded across v0..v1 in frame B"""
    topmat = topmat or wallmat
    mats = [wallmat] if topmat == wallmat else [wallmat, topmat]
    ring = [(profile[0][0], base)] + list(profile) + [(profile[-1][0], base)]
    bm = bmesh.new()
    a = [bm.verts.new((*W(u, v0), z)) for u, z in ring]
    b = [bm.verts.new((*W(u, v1), z)) for u, z in ring]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], b[i], b[j], a[j]))
        roof = 1 <= i < n - 2   # edges between profile points
        f.material_index = mats.index(topmat if roof else wallmat)
    return finish(name, bm, mats)


built = []

# ================= levels 1-2: the bar (lagoon / south side all glass, ends and north in barn siding) =========
# walls: south v -790.55 (parapet lip -790.6, OSM -789.85), north v -777.4, west u 129.6 (no returns west of it;
# OSM 128.7), east u 180.0. Roof 9.0 (planted), 8.7 m over the lagoon-side grade = 2 storeys.
# Review fix (photos: Commons -1, -10, -11, ArchDaily): level 1 is recessed 1.5 m under the cantilevered level-2 wood
# box at the SE corner (south return u 171..180 to v -789.05, east end to u 178.5), so the bar is two volumes:
# level 1 (notched) and level 2 (the full box, its soffit exposed over the recess). The roof and plan are unchanged.
L2_FLOOR = 3.9
BAR1_PTS = [W(129.6, -790.55), W(171.0, -790.55), W(171.0, -789.05), W(178.5, -789.05), W(178.5, -777.4),
            W(129.6, -777.4)]
built.append(prism("M_BarL1", BAR1_PTS, BASE, L2_FLOOR, "MAT_WoodCladding"))
built.append(boxb("M_Bar", 129.6, 180.0, -790.55, -777.4, ROOF, L2_FLOOR, "MAT_WoodCladding", "MAT_GreenRoof"))

# horizontal shading shelf wrapped round the south face and the east end: 1.45 m deep at z 7.0
# (lidar: 7.0 +- 0.05 over u 128.8..180.8, v -792.0..-790.55; east end u 180.0..180.8, v -790.55..-781)
built.append(boxb("M_SunshadeS", 128.8, 180.8, -792.0, -790.55, 7.05, 6.85, "MAT_Concrete"))
built.append(boxb("M_SunshadeE", 180.0, 180.8, -790.55, -781.0, 7.05, 6.85, "MAT_Concrete"))

# ================= north wing (levels 1-2 under the 9.0 roof, built into the hill) =================
# OSM outline north of the bar: west edge u 153.8 (frame), then world x -265.15; north edge world y -737.1
# (9.0 returns end at y -737.5..-738, OSM -736.4); east edge world x -244.8 / -243.95.
NW_PTS = [W(153.8, -777.4), W(153.8, -770.9), (-265.15, -737.1), (-244.78, -737.1), (-244.85, -746.65),
          (-243.95, -746.66), (-243.95, -750.0), W(180.0, -771.9), W(180.0, -777.4)]
built.append(prism("M_NorthWing", NW_PTS, BASE, ROOF, "MAT_WoodCladding", "MAT_GreenRoof"))

# ================= level 3 (1,990 sf office/classroom block, white roof 12.85) =================
# west u 158.5, south v -779.35 (12.8 returns end at -779.3), east u 179.3 (bar SE end), NE corner on world
# x -243.65, north edge v -770.3 (west part) then along the monitor's north face (world y -745.6) to the NE corner.
UP_PTS = [W(158.5, -779.35), W(179.3, -779.35), W(179.3, -771.6), W(176.7, -767.2), W(171.7, -766.6),
          W(166.6, -769.7), W(165.8, -770.3), W(158.5, -770.3)]
# Review fix (photos Commons 2015-02/03): level 3 is a glass pavilion under a thin white roof that overhangs ~1 m.
# The lidar 12.8 surface ends at UP_PTS (12.8 returns stop at v -779.35 / u 158.5 / v -770.3), so that outline is the
# roof slab's edge and the glass walls stand 1.0 m inside it on the S, W and N (plaza) sides and on the NE diagonal
# (the entrance, recessed under the roof). The E side (stair / tower) and the monitor's N face stay flush.
L3_SLAB = 12.65


def _isect(p, d, q, e):
    """intersection of the lines p + s d and q + t e (world xy)"""
    den = d[0] * e[1] - d[1] * e[0]
    s = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + s * d[0], p[1] + s * d[1])


_P3, _P4 = UP_PTS[3], UP_PTS[4]                       # NE diagonal (entrance face), outside is NE
_dl = math.hypot(_P4[0] - _P3[0], _P4[1] - _P3[1])
_t = ((_P4[0] - _P3[0]) / _dl, (_P4[1] - _P3[1]) / _dl)
_n_in = (-_t[1], _t[0])                              # inward (left of P3 -> P4) = towards the SW
assert _n_in[1] < 0
_Q = (_P3[0] + _n_in[0], _P3[1] + _n_in[1])
L3_IN = [W(159.5, -778.35), W(179.3, -778.35), W(179.3, -771.6),
         _isect(_Q, _t, UP_PTS[2], (UP_PTS[3][0] - UP_PTS[2][0], UP_PTS[3][1] - UP_PTS[2][1])),
         _isect(_Q, _t, (-247.6, -745.6), (0.0, 1.0)),
         (-247.6, -745.6), (-253.6, -745.6),
         _isect((-253.6, -745.6), (0.0, 1.0), W(159.5, -771.3), W(1.0, 0.0)),
         W(159.5, -771.3)]
built.append(prism("M_Level3", L3_IN, DECK, L3_SLAB, "MAT_WoodCladding", "MAT_RoofMembrane"))
built.append(prism("M_L3Roof", UP_PTS, L3_SLAB, UPPER, "MAT_WoodCladding", "MAT_RoofMembrane"))
# glazed stair between the bar's east end and the tower (photo -11): full height to a thin white roof at ~12.95;
# below 9.0 it is the north wing's east face, above it this small volume (lidar 12.7-14 at u 179.3..180)
built.append(boxb("M_StairGlass", 179.3, 180.0, -777.4, -775.5, 12.95, DECK, "MAT_WoodCladding", "MAT_RoofMembrane"))

# roof monitor (world-aligned): x -253.6..-247.6, y -752.1..-745.6; roof rises south, 14.6 at the north face to 16.1
# (lidar profile 14.57 at y -745.8 .. 16.07 at y -751.8; flat across x at 15.5 for y -748..-751)
def mon_top(x, y):
    return 14.6 + (-745.6 - y) * (1.5 / 6.5)


built.append(prism("M_Monitor", [(-253.6, -752.1), (-247.6, -752.1), (-247.6, -745.6), (-253.6, -745.6)],
                   UPPER - 0.1, mon_top, "MAT_WoodCladding", "MAT_SolarPanel"))

# stair / lift tower at the SE corner (OSM notch u 178.6..180.0, v -775.15..-771.8), lidar top 13.7-14.0
built.append(boxb("M_StairSE", 178.0, 180.5, -775.5, -771.9, 14.05, BASE, "MAT_WoodCladding", "MAT_RoofMembrane"))

# ================= NW end =================
# arm north of the bar (OSM u 127..136.8, v -777.3..-772.3; lidar u 127.5..137.8, north edge v -772.9):
# roof 9.85 at the west end, rising 0.65 m/m over u 130.0..133.55 to 12.15 (a stair / ramp up the hill), flat east
built.append(prism_u("M_ArmNW", -777.4, -772.9, [(127.5, 9.85), (130.0, 9.85), (133.55, 12.15), (137.8, 12.15)],
                     BASE, "MAT_WoodCladding", "MAT_RoofMembrane"))
# white rooftop boxes on the bar's NW end (head house / mechanical): 11.7 and 10.8
built.append(boxb("M_RoofHouse", 129.6, 141.5, -783.1, -780.3, 11.7, DECK, "MAT_WoodCladding", "MAT_RoofMembrane"))
built.append(boxb("M_RoofHouse2", 129.6, 134.4, -780.3, -777.4, 10.8, DECK, "MAT_WoodCladding", "MAT_RoofMembrane"))
# small rooftop box (skylight / vent) u 145.4..147.6, v -782.0..-779.5, 10.25
built.append(boxb("M_RoofVent", 145.4, 147.6, -782.0, -779.5, 10.25, DECK, "MAT_RoofMembrane"))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for ob in built:
    print("built", ob.name, ob["z_base"], ob["z_top"], len(ob.data.polygons))
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst)[:2500] if worst else None)
    bpy.ops.wm.save_mainfile()
