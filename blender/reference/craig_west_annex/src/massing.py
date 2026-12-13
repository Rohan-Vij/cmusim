# 214 S Craig St (former KBox karaoke, NW corner of S Craig St and Winthrop St; OSM way/543159677) massing for CMU Sim.
# Slug craig_west_annex (the workflow's placeholder name; the building is a separate wood house, not part of Craig Hall,
# 300 S Craig or the Mellon Institute).
# Re-runnable; rebuilds CRAIG_WEST_ANNEX > CRAIG_WEST_ANNEX_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_west_annex.blend \
#       --python blender/reference/craig_west_annex/src/massing.py
# Every number comes from the USGS 3DEP 2024 lidar points in ref.json, via src/_q.py (rotated point grid, max/min-z
# maps, writes src/_pts.npy) and src/_planes.py (RANSAC roof planes). See NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.3 deg (CCW, the OSM long edges) about O = (-302, 101):
#       u = dx cos + dy sin, v = -dx sin + dy cos  (dx = x + 302, dy = y - 101).
#   +u = east = S Craig St front, -v = south = Winthrop St.
#   The OSM outline (u -7.65..6.18, v -4.67..5.19) sits ~1 m north of the lidar house (S eave v -5.95, N eave v 4.52).
#   The lidar wins.
# Building (Street View Sep 2026 from S Craig St; photosphere Apr 2024 from Winthrop St; Google top-down):
#   a 2.5-storey wood house clad in dark weathered cedar shakes on a rusticated stone foundation, white trim. Main floor
#   is raised about 1.4 m above the Craig St sidewalk: wooden deck with railing across the front, steps down at its S end.
#   Faded red "KBOX" letters on the front. KBox (Asian karaoke) opened 2012 and closed July 2024; the building still
#   stands in the Sep 2026 Street View.
#   Roof: hipped with a flat top deck (all four slopes ~41-43 deg, eaves z 13.0, deck z 16.0), plus a front (E) cross
#   gable (ridge E-W at v 1.4, z 15.8) and a S cross gable toward Winthrop St (ridge N-S at u 0.05, z 15.75).
#   Rear (W) wing, 1.5 storeys: its own E-W ridge (z 13.45 at v -0.95), slopes N and S, gable end W to the side yard.
#   Brick chimney on the N slope just behind the front gable.
import json
import math

import bpy
import bmesh
import mathutils

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_west_annex", "CRAIG_WEST_ANNEX", "CRAIG_WEST_ANNEX_MASSING"

TH = 5.3
OX, OY = -302.0, 101.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main hip planes (_planes.py, 0.12 m inliers):
#   N  z = 17.171 - 0.9223 v (208 pts, 42.7 deg)  -> z 13.0 at v 4.52, z 16.0 at v 1.27
#   S  z = 18.409 + 0.9235 v ( 82 pts, 42.7 deg)  -> z 13.0 at v -5.86 (raw S edge p0.5 -5.97), z 16.0 at v -2.61
#   W  z = 16.864 + 0.8494 u (126 pts, 40.4 deg)  -> z 13.0 at u -4.55, z 16.0 at u -1.01
#   E  z = 18.475 - 0.8778 u (123 pts, 41.3 deg)  -> z 13.0 at u 6.24 (raw E edge p99.5 6.24), z 16.0 at u 2.82
#   top deck z = 16.006 (106 pts, flat within 0.1 m over u -1.0..2.8, v -2.6..1.3)
MH = dict(u0=-4.55, u1=6.24, v0=-5.95, v1=4.52, ze=13.0, du0=-1.01, du1=2.82, dv0=-2.61, dv1=1.27, zd=16.0)
# Walls: the S cross gable's face (no rake overhang) is at v -5.65..-5.70 (raw S edge over u -2.5..2.5), so the S wall
# is v -5.65 and the hip eaves overhang ~0.3 m. Same overhang assumed on N and W. E wall 5.85 (front gable rake 6.0-6.1).
MW = dict(u0=-4.25, u1=5.85, v0=-5.65, v1=4.22)
# Front (E) cross gable: ridge points v p50 1.45, z p90 15.78 over u 3.0-5.6; N slope = the main N plane; rake (gable
# face) u 6.0 (raw roof edge p99.5 6.12 over v 1..3.5). Symmetric 42.7 deg slopes -> eaves z 13.0 at v -1.64 / 4.44.
FG = dict(ua=2.5, ub=6.0, vr=1.40, zr=15.80, vs=-1.64, vn=4.44, ze=13.0)
# S cross gable: ridge u p50 0.19 (p10/p90 -0.71/0.83), z p50/p90 15.73/15.84 over v -3.3..-6.1; profile at v -5.0:
# 13.9 (u -2.0), 15.7 (u 0), 13.6 (u 2.4) -> 45 deg, eaves z 13.0 at u -2.7 / 2.8. Face v -5.70; its ridge dies into
# the main S slope at v -2.9 (the box runs on to v -2.2, buried under the 16.0 deck).
SG = dict(va=-5.70, vb=-2.20, ur=0.05, zr=15.75, uw=-2.70, ue=2.80, ze=13.0)
# Rear wing: roof points u -8.39..-4.33 (p0.5 -8.34), v -5.92..0.48; z by v-row: 10.74 (v -5.8), 11.67 (-3.8),
# 12.70 (-2.2), 13.44 (-0.8), 13.31 (-1.2), 12.79 (+0.2) -> ridge v -0.95 z 13.45, slopes 0.558 (29 deg), S eave
# v -5.88 z 10.70. North of v 0.5 a tree crown hides it (no returns below 13.8): the N half is taken symmetric
# (N eave v 3.98) and the wing as deep as the main house; see NOTES.md uncertainties.
RW = dict(u0=-8.35, u1=-4.10, vr=-0.95, zr=13.45, vs=-5.88, vn=3.98, ze=10.70)
RWW = dict(u0=-8.15, u1=-4.10, v0=-5.65, v1=3.75)
# Chimney on the N slope behind the front gable: returns z 16.31-16.36 at u 3.38-4.15, v 3.32-4.38 (higher returns
# there are the tree). Kept inside the N wall line.
CHIM = dict(u0=3.45, u1=4.15, v0=3.30, v1=4.20, z1=16.35)
# Second chimney just W of the S gable peak (review: 10 returns z 16.04-16.49 at u -1.72..-0.64, v -5.49..-5.04;
# Apr 2024 Winthrop St photosphere: tall red-brick chimney behind the gable's W rake). Highest part of the house.
CHIM_S = dict(u0=-1.75, u1=-0.65, v0=-5.55, v1=-5.00, z1=16.45)
# Front deck: returns z 7.45-7.6 (rails to 8.7) at u 5.83-7.66, v -3.10..2.35. Deck top 7.50.
PORCH = dict(u0=MW["u1"] - 0.05, u1=7.65, v0=-3.10, v1=2.40, z1=7.50)

# Not modelled (NOTES.md): the large tree over the NW of the house (z to 28), the 0.7 m wide strip at z 11.6 running
# E-W at v 6.5-7.2 (x -314..-298) in the gap toward Craig Hall and the 8-9.7 m returns between it and the N wall
# (Craig Hall terrace rail / gap structures), the car parked in the W side yard (z 8.3 at u -12..-10.5).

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


def ground_stats(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    zs = []
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                zs.append(DZ[j * NX + i])
    return min(zs), max(zs)


def rect(u0, u1, v0, v1):
    return [G(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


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
    "MAT_WoodShingleBrown": ((0.17, 0.12, 0.09, 1), 0.9, 0.0),   # dark weathered cedar shakes, all walls (Street View)
    "MAT_RoofShingleDark": ((0.16, 0.17, 0.18, 1), 0.9, 0.0),    # dark grey asphalt shingle (top-down); = craig_404
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),          # fascias, soffits, window trim (Street View)
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),           # chimney: red brick (Street View)
    "MAT_WoodDeck": ((0.36, 0.29, 0.21, 1), 0.85, 0.0),          # front deck: weathered wood (= craig_211 porches)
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


BOX_FACES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    return add_mesh(name, verts, BOX_FACES, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None):
    """prism: closed polygon `poly` of (s, z) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v."""
    n = len(poly)

    def P(a, s, z):
        return (*G(a, s), z) if axis == "u" else (*G(s, a), z)

    verts = [P(a0, s, z) for s, z in poly] + [P(a1, s, z) for s, z in poly]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [cap_mat, cap_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mats[k] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


FASCIA = 0.18       # eave edge thickness (fascia + boxed soffit)


def add_roof(name, ring, tops, top_faces, top_mats, mats):
    """roof solid: `ring` = eave outline [(u, v, z)] (top of the fascia), extruded down FASCIA for the fascia, flat
    soffit underneath; `tops` = upper points (u, v, z); top_faces = loops over indices where 0..n-1 are the ring
    points and n.. the tops; top_mats = slot per top face. Fascia + soffit use slot 1."""
    n = len(ring)
    verts = [(*G(u, v), z) for u, v, z in ring]
    verts += [(*G(u, v), z) for u, v, z in tops]
    nb = len(verts)
    verts += [(*G(u, v), z - FASCIA) for u, v, z in ring]
    faces, fm = [], []
    for f, tm in zip(top_faces, top_mats):
        faces.append(f)
        fm.append(tm)
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, nb + k2, nb + k])
        fm.append(1)
    faces.append([nb + k for k in range(n)][::-1])
    fm.append(1)
    return add_mesh(name, verts, faces, list(mats), fm)


g_main = ground_stats(rect(MW["u0"], MW["u1"], MW["v0"], MW["v1"]))
g_rear = ground_stats(rect(RWW["u0"], RWW["u1"], RWW["v0"], RWW["v1"]))
g_porch = ground_stats(rect(PORCH["u0"], PORCH["u1"], PORCH["v0"], PORCH["v1"]), buf=0.5)
z_base = min(g_main[0], g_rear[0], g_porch[0]) - 0.5

WALL = "MAT_WoodShingleBrown"
ROOF = "MAT_RoofShingleDark"
TRIM = "MAT_TrimWhite"

# --- main house: shingle walls to the soffit, hipped roof with a flat top deck
add_box("M_Main_Walls", MW["u0"], MW["u1"], MW["v0"], MW["v1"], z_base, MH["ze"] - FASCIA + 0.02, [WALL])
H = MH
# Facade pass (Street View Sep 2026, lidar): the hip eave does NOT run across the two cross gables or the two wall
# dormers (front: shed dormer over the S stack window, lidar bump +0.45 m at u 5.6-6.2, v -4.0..-2.7; S: gable dormer
# at u 3.35-4.40, lidar 14.1-14.6). The eave is notched back to the gable / dormer face there, the soffit stays flat.
NOTCH_S = [(SG["uw"], SG["ue"], SG["va"]), (3.35, 4.40, -5.70)]       # (u_a, u_b, v of the notch line)
NOTCH_E = [(-4.05, -2.75, 5.86), (FG["vs"], FG["vn"], FG["ub"])]       # (v_a, v_b, u of the notch line)


def _zs(v):                     # main S slope through the eave ring and the deck edge
    return H["ze"] + (v - H["v0"]) * (H["zd"] - H["ze"]) / (H["dv0"] - H["v0"])


def _ze(u):                     # main E slope
    return H["ze"] + (H["u1"] - u) * (H["zd"] - H["ze"]) / (H["u1"] - H["du1"])


ring = [(H["u0"], H["v0"], H["ze"])]
for ua, ub, vn_ in NOTCH_S:
    ring += [(ua, H["v0"], H["ze"]), (ua, vn_, _zs(vn_)), (ub, vn_, _zs(vn_)), (ub, H["v0"], H["ze"])]
iSE = len(ring)
ring.append((H["u1"], H["v0"], H["ze"]))
for va, vb, un_ in NOTCH_E:
    ring += [(H["u1"], va, H["ze"]), (un_, va, _ze(un_)), (un_, vb, _ze(un_)), (H["u1"], vb, H["ze"])]
iNE = len(ring)
ring.append((H["u1"], H["v1"], H["ze"]))
iNW = len(ring)
ring.append((H["u0"], H["v1"], H["ze"]))
nR = len(ring)
# Built from convex pieces with explicit orientation (a notched ngon triangulated into slivers across the notches).
def _clip(poly, a, b, c):
    """keep the part of convex polygon [(u, v)] with a*u + b*v <= c"""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 1e-9:
            out.append(p)
        if (fp < -1e-9 and fq > 1e-9) or (fp > 1e-9 and fq < -1e-9):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _zn(v):
    return H["ze"] + (H["v1"] - v) * (H["zd"] - H["ze"]) / (H["v1"] - H["dv1"])


def _zw(u):
    return H["ze"] + (u - H["u0"]) * (H["zd"] - H["ze"]) / (H["du0"] - H["u0"])


polys = []                                     # (world points, normal hint (grid), material slot)
QE = [(H["u1"], H["v0"]), (H["u1"], H["v1"]), (H["du1"], H["dv1"]), (H["du1"], H["dv0"])]
QS = [(H["u0"], H["v0"]), (H["u1"], H["v0"]), (H["du1"], H["dv0"]), (H["du0"], H["dv0"])]
vb_ = sorted({H["v0"], H["v1"]} | {x for va, vb, _ in NOTCH_E for x in (va, vb)})
for vA, vB in zip(vb_, vb_[1:]):
    pc = _clip(_clip(QE, 0, -1, -vA), 0, 1, vB)
    for va, vb, un_ in NOTCH_E:
        if va - 1e-6 <= (vA + vB) / 2 <= vb + 1e-6:
            pc = _clip(pc, 1, 0, un_)
    if len(pc) > 2:
        polys.append(([(u, v, _ze(u)) for u, v in pc], (1, 0, 1), 0))
ub_ = sorted({H["u0"], H["u1"]} | {x for ua, ub, _ in NOTCH_S for x in (ua, ub)})
for uA, uB in zip(ub_, ub_[1:]):
    pc = _clip(_clip(QS, -1, 0, -uA), 1, 0, uB)
    for ua, ub, vn_ in NOTCH_S:
        if ua - 1e-6 <= (uA + uB) / 2 <= ub + 1e-6:
            pc = _clip(pc, 0, -1, -vn_)
    if len(pc) > 2:
        polys.append(([(u, v, _zs(v)) for u, v in pc], (0, -1, 1), 0))
polys.append(([(H["u1"], H["v1"], H["ze"]), (H["u0"], H["v1"], H["ze"]), (H["du0"], H["dv1"], H["zd"]),
               (H["du1"], H["dv1"], H["zd"])], (0, 1, 1), 0))                                   # N slope
polys.append(([(H["u0"], H["v1"], H["ze"]), (H["u0"], H["v0"], H["ze"]), (H["du0"], H["dv0"], H["zd"]),
               (H["du0"], H["dv1"], H["zd"])], (-1, 0, 1), 0))                                  # W slope
polys.append(([(H["du0"], H["dv0"], H["zd"]), (H["du1"], H["dv0"], H["zd"]), (H["du1"], H["dv1"], H["zd"]),
               (H["du0"], H["dv1"], H["zd"])], (0, 0, 1), 0))                                   # top deck
ZSF = H["ze"] - FASCIA
cu, cv = (H["u0"] + H["u1"]) / 2, (H["v0"] + H["v1"]) / 2
for k in range(nR):                                                                            # fascia
    (ua, va, za), (ub, vb, zb) = ring[k], ring[(k + 1) % nR]
    nu, nv = vb - va, -(ub - ua)                                                               # right of a->b
    polys.append(([(ua, va, za), (ub, vb, zb), (ub, vb, ZSF), (ua, va, ZSF)], (nu, nv, 0), 1))
ring_uv = [(u, v) for u, v, _ in ring]
gu = sorted({u for u, _ in ring_uv})
gv = sorted({v for _, v in ring_uv})
for vA, vB in zip(gv, gv[1:]):                                                                 # flat soffit, rows
    run = None
    for uA, uB in zip(gu, gu[1:]):
        inside = pip((uA + uB) / 2, (vA + vB) / 2, ring_uv)
        if inside and run is None:
            run = uA
        if (not inside or uB == gu[-1]) and run is not None:
            u_end = uB if inside else uA
            polys.append(([(run, vA, ZSF), (u_end, vA, ZSF), (u_end, vB, ZSF), (run, vB, ZSF)], (0, 0, -1), 1))
            run = None

bm = bmesh.new()
vmap = {}


def _bv(u, v, z):
    key = (round(u, 4), round(v, 4), round(z, 4))
    if key not in vmap:
        vmap[key] = bm.verts.new((*G(u, v), z))
    return vmap[key]


for pts, hint, mi in polys:
    P = [mathutils.Vector((*G(u, v), z)) for u, v, z in pts]
    nrm = mathutils.Vector((0, 0, 0))
    for i in range(1, len(P) - 1):
        nrm += (P[i] - P[0]).cross(P[i + 1] - P[0])
    hx, hy = G(hint[0], hint[1])
    hw = mathutils.Vector((hx - OX, hy - OY, hint[2]))
    if nrm.dot(hw) < 0:
        pts = pts[::-1]
    try:
        f = bm.faces.new([_bv(*p) for p in pts])
        f.material_index = mi
    except ValueError:
        pass
me = bpy.data.meshes.new("M_Main_Roof")
bm.to_mesh(me)
bm.free()
for m in (ROOF, TRIM):
    me.materials.append(bpy.data.materials[m])
ob = bpy.data.objects.new("M_Main_Roof", me)
ob["z_base"], ob["z_top"] = round(ZSF, 2), H["zd"]
coll.objects.link(ob)
built.append(("M_Main_Roof", round(ZSF, 2), H["zd"]))

# --- front (E) cross gable: prism along u; gable face at u = ub (wall shingle), W end buried under the deck
F = FG
add_extrude("M_FrontGable",
            [(F["vs"], F["ze"] - FASCIA), (F["vn"], F["ze"] - FASCIA), (F["vn"], F["ze"]), (F["vr"], F["zr"]), (F["vs"], F["ze"])],
            F["ua"], F["ub"], "u", [ROOF, TRIM, WALL], cap_mat=2, side_mats=[1, 1, 0, 0, 1])

# --- S cross gable toward Winthrop St: prism along v; gable face at v = va
S = SG
add_extrude("M_SouthGable",
            [(S["uw"], S["ze"] - FASCIA), (S["ue"], S["ze"] - FASCIA), (S["ue"], S["ze"]), (S["ur"], S["zr"]), (S["uw"], S["ze"])],
            S["va"], S["vb"], "v", [ROOF, TRIM, WALL], cap_mat=2, side_mats=[1, 1, 0, 0, 1])

# --- rear (W) wing: walls + its own E-W gable (gable end W; E end inside the main house)
R = RW
add_box("M_RearWing_Walls", RWW["u0"], RWW["u1"], RWW["v0"], RWW["v1"], z_base, R["ze"] - FASCIA + 0.02, [WALL])
add_extrude("M_RearWing_Roof",
            [(R["vs"], R["ze"] - FASCIA), (R["vn"], R["ze"] - FASCIA), (R["vn"], R["ze"]), (R["vr"], R["zr"]), (R["vs"], R["ze"])],
            R["u0"], R["u1"], "u", [ROOF, TRIM, WALL], cap_mat=2, side_mats=[1, 1, 0, 0, 1])
# --- brick chimney on the N slope
add_box("M_Chimney_N", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], 12.0, CHIM["z1"], ["MAT_BrickRed"])
add_box("M_Chimney_S", CHIM_S["u0"], CHIM_S["u1"], CHIM_S["v0"], CHIM_S["v1"], 13.0, CHIM_S["z1"], ["MAT_BrickRed"])

# --- raised front deck on S Craig St (solid skirt; rails, steps and posts are facade detail)
add_box("M_FrontDeck", PORCH["u0"], PORCH["u1"], PORCH["v0"], PORCH["v1"], z_base, PORCH["z1"], ["MAT_WoodDeck"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("GROUND main %.2f..%.2f rear %.2f..%.2f porch %.2f..%.2f base %.2f TRIS %d"
      % (*g_main, *g_rear, *g_porch, z_base, tris))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
