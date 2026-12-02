"""Hunt Library PASS 2: facades + roofs. Re-runnable; run headless after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hunt_library.blend \
        --python blender/reference/hunt_library/src/facades.py

Rebuilds HUNT_LIBRARY > HUNT_LIBRARY_FACADE_{SOUTH,NORTH,WEST,EAST}, HUNT_LIBRARY_ROOFS,
HUNT_LIBRARY_GLAZING_DETAIL and HUNT_LIBRARY_ROOF_DETAIL, edits a few massing volumes (once per massing build,
see massing_edits) and saves the .blend.

Plan numbers are in the massing grid G (TH = -15.5 deg, see massing.py). Every wall is a frame
(s along the face, w outward from the glass line, z = world Z).

The system (Street View Nov 2024 from Frew St, Nov 2017 at the north entrance; lidar, see ../NOTES.md "Facades"):
  * full-height natural-aluminium fins, trapezoid section (0.34 m face, 0.22 m at the glass, 0.65-0.80 m deep),
    pitch 1.425 m with a fin on the centre line of every face (lidar fin-band phase, |R| 0.88-0.93 on the ends):
    41 fins on each long side, 23 on each end, plus a solid corner post at each corner. They run from the
    ground to the underside of a 0.5 m aluminium cap (39.5-40.0). The crown is open: between the fin tops and
    under the cap there is sky (Street View from Frew St; no lidar returns at 38.5-39.5 at the glass line). Behind
    the glass line only a low deck curb (37.8-38.40) and an aluminium head bar (37.78-38.47) close the top.
  * teal-green glass between the fins. Per floor (3.875 m; floors 22.5, 26.375, 30.25, 34.125, deck 38.0): a
    floor bar, a tall vision light, a transom, a short clerestory light, a transom, then a short opaque teal
    spandrel light at the slab. Ground floor: an opaque teal base light under the vision light. Concrete
    plinth below floor 1 where the grade falls away (west end ~0.85 m).
  * north (lawn) entrance: four glazed door bays centred on the canopy; the canopy is a thin tapered blade
    (silver edge, dark perforated soffit) on one rust-red tapered pier.
  * south (Frew St) door with steps and two concrete cheek planters near the SW corner.
  * penthouse (Hunt Institute): aluminium sill panel, continuous window band with close-set mullions, fascia
    and a small projecting eave; standing-seam hip roof.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hunt_library/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL = "HUNT_LIBRARY"
MCOLL = COLL + "_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ numbers (massing.py + lidar + Street View)
GU0, GU1, GV0, GV1 = 231.0, 288.95, -392.9, -361.05          # glass line (massing M_Core)
OU0, OU1, OV0, OV1 = 230.2, 289.85, -394.0, -359.9           # cornice outer edge
PU0, PU1, PV0, PV1 = 232.0, 288.0, -392.0, -361.5            # parapet inner edge
HU0, HU1, HV0, HV1 = 235.3, 284.3, -387.2, -366.9             # penthouse walls (lidar wall line, review defect 2)
SU0, SU1, SV0, SV1 = 233.95, 286.1, -388.9, -365.0           # sunshade ring outer edge (the old wall outline)
Z_SHADE0, Z_SHADE1 = 41.95, 42.10                             # sunshade frame (lidar flat band 42.0-42.1)
Z_DECK, Z_CAPB, Z_TOP = 38.0, 39.5, 40.0
Z_CURB, Z_HEAD = 38.40, 38.47                                 # deck curb top / aluminium head bar top (open crown above)
Z_EAVE, Z_RIDGE, V_RIDGE = 42.45, 44.17, -377.05
FLOORS = [22.5 + 3.875 * i for i in range(4)]                # 22.5 (north entry grade 22.45-22.5), ..., deck 38.0
PITCH = 1.425
MU, MV = (GU0 + GU1) / 2, (GV0 + GV1) / 2                    # a fin sits on each face's centre line
FIN_FACE = {"S": 0.80, "N": 0.75, "W": 0.65, "E": 0.65}      # fin depth from the glass (lidar fin-face returns)
FIN_FRONT, FIN_BACK = 0.34, 0.22
INSET = 0.15                                                 # massing core / penthouse walls pushed in behind the glass
GLASS_W, SPAND_W = -0.06, -0.03

# per floor, relative to the floor line F: vision F+0.08..F+2.82, transom, clerestory ..F+3.35, transom, spandrel ..F+3.875
T1, T2 = 2.82, 3.35
BASE_TEAL = 0.50                                             # ground-floor opaque base light above floor 1

CANOPY = (248.3, 254.55, GV1, -349.0)                        # massing M_Canopy plan (lidar)
Z_CAN_TOP, Z_CAN_EDGE, Z_CAN_LOW = 26.0, 25.85, 25.40
PIER_V = -351.5                                              # canopy pier centre (Street View: straight ahead from the west pano at v -352.8)

ENTRY_BAYS_N = range(-8, -4)                                 # north door bays: between fins k and k+1 (u 248.6..254.3)
SOUTH_DOOR_KS = (-13, -12)                                   # south door bays (Street View Nov 2024: dark entrance glazing
SOUTH_STAIR_K = (-13, -10)                                   #   over ~2 bays); the stair spans bays k=-13..-11

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]


def grade(u, v):
    x, y = W(u, v)
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = max(0, min(NX - 2, int(math.floor(fx)))), max(0, min(NY - 2, int(math.floor(fy))))
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = dem["z"]
    a = z[j0 * NX + i0] * (1 - tx) + z[j0 * NX + i0 + 1] * tx
    b = z[(j0 + 1) * NX + i0] * (1 - tx) + z[(j0 + 1) * NX + i0 + 1] * tx
    return a * (1 - ty) + b * ty


# ------------------------------------------------------------------ materials (≤ 8 in all; shared names where shared)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat("MAT_AluminiumPanel", (0.86, 0.87, 0.88), 0.35, 0.2)     # natural aluminium, near-white silver (same as massing.py)
mat("MAT_GlassTeal", (0.16, 0.29, 0.30), 0.06, 0.3, cull=False)   # blue-green tinted vision glass
mat("MAT_SpandrelGlass", (0.33, 0.52, 0.50), 0.2, 0.1)       # opaque teal lights at the slabs and the ground-floor base
mat("MAT_Concrete", (0.70, 0.69, 0.66), 0.9)                 # plinth, steps, planters
mat("MAT_MetalPanelDark", (0.30, 0.31, 0.32), 0.5, 0.3)      # canopy soffit (dark perforated metal); shared name
mat("MAT_CortenSteel", (0.42, 0.21, 0.14), 0.85, 0.2)        # canopy pier (rust-red)
for n in ("MAT_RoofMetal", "MAT_RoofMembrane"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(self):
        self.v, self.f, self.mi, self.mats = [], [], [], []

    def _m(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _add(self, pts):
        base = len(self.v)
        self.v.extend(tuple(p) for p in pts)
        return base

    def poly(self, pts, m, out):
        """planar polygon (world points), oriented so its normal points along `out` (a world vector)."""
        n = newell(pts)
        if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0:
            pts = pts[::-1]
        b = self._add(pts)
        self.f.append(tuple(range(b, b + len(pts))))
        self.mi.append(self._m(m))

    def convex(self, pts, faces, m, mat_fn=None):
        """closed convex solid: faces are index lists into pts, each oriented away from the centroid."""
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        b = self._add(pts)
        for fc in faces:
            fp = [pts[i] for i in fc]
            n = newell(fp)
            fc_c = [sum(p[k] for p in fp) / len(fp) for k in range(3)]
            if sum(n[k] * (fc_c[k] - c[k]) for k in range(3)) < 0:
                fc = fc[::-1]
                n = [-q for q in n]
            self.f.append(tuple(b + i for i in fc))
            self.mi.append(self._m(mat_fn(n) if mat_fn else m))

    def box(self, P, s0, s1, w0, w1, z0, z1, m):
        """box in a frame P(s, w, z) -> world."""
        pts = [P(s, w, z) for s in (s0, s1) for w in (w0, w1) for z in (z0, z1)]
        self.convex(pts, BOX_FACES, m)

    def prism(self, P, ring, z0, z1, m):
        """vertical convex prism over a convex ring of (s, w) points."""
        n = len(ring)
        pts = [P(s, w, z0) for s, w in ring] + [P(s, w, z1) for s, w in ring]
        faces = [list(range(n)), list(range(n, 2 * n))]
        faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        self.convex(pts, faces, m)

    def emit(self, name, coll, nocollide=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(bpy.data.materials[m])
        for p, i in zip(me.polygons, self.mi):
            p.material_index = i
        me.update()
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        if nocollide:
            ob["cm_collide"] = 0
        return ob


BOX_FACES = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return n


def box_uv(me):
    """box-projected UVs, 1 unit = 1 m (objects sit at the identity transform)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


# ------------------------------------------------------------------ faces: frame (s along the face, w outward)
def frame(side):
    if side == "S":
        return lambda s, w, z: (*W(s, GV0 - w), z), (GU0, GU1), (0, -1)
    if side == "N":
        return lambda s, w, z: (*W(s, GV1 + w), z), (GU0, GU1), (0, 1)
    if side == "W":
        return lambda s, w, z: (*W(GU0 - w, s), z), (GV0, GV1), (-1, 0)
    return lambda s, w, z: (*W(GU1 + w, s), z), (GV0, GV1), (1, 0)


def out_vec(side):
    du, dv = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}[side]
    x0, y0 = W(0, 0)
    x1, y1 = W(du, dv)
    return (x1 - x0, y1 - y0, 0.0)


def face_grade(side, s, w=0.5):
    P, _, _ = frame(side)
    x, y, _ = P(s, w, 0)
    return grade(*G(x, y))


def fin_positions(side):
    if side in "SN":
        return [MU + k * PITCH for k in range(-20, 21)]
    return [MV + k * PITCH for k in range(-10, 11)]       # k = +-11 sit inside the corner posts (review: dropped)


# ------------------------------------------------------------------ collections
def child(name):
    parent = bpy.data.collections[COLL]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        parent.children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


SIDES = {"S": "SOUTH", "N": "NORTH", "W": "WEST", "E": "EAST"}
CF = {k: child(f"{COLL}_FACADE_{v}") for k, v in SIDES.items()}
CROOF = child(f"{COLL}_ROOFS")
CGLZ = child(f"{COLL}_GLAZING_DETAIL")
CRD = child(f"{COLL}_ROOF_DETAIL")


# ------------------------------------------------------------------ massing edits (once per massing build)
def mobj(name):
    return bpy.data.objects.get(name)


def inset_box(name, u0, u1, v0, v1, d):
    """push the walls of an axis-aligned massing box (in G) inward by d."""
    o = mobj(name)
    if o is None or o.get("fac_inset"):
        return
    for vx in o.data.vertices:
        u, v = G(vx.co.x, vx.co.y)
        if abs(u - u0) < 0.05:
            u += d
        elif abs(u - u1) < 0.05:
            u -= d
        if abs(v - v0) < 0.05:
            v += d
        elif abs(v - v1) < 0.05:
            v -= d
        vx.co.x, vx.co.y = W(u, v)
    o.data.update()
    o["fac_inset"] = 1


def massing_box(name, u0, u1, v0, v1, z0, z1, wall, top):
    """closed massing box in G (replaces an object of the same name)."""
    o = mobj(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    mb = MB()
    pts = [(*W(u, v), z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]
    mb.convex(pts, BOX_FACES, wall, mat_fn=lambda n: top if n[2] > 0.5 else wall)
    ob = mb.emit(name, bpy.data.collections[MCOLL])
    ob["fac_massing"] = 1
    return ob


def massing_edits():
    # 1. core and penthouse walls sit behind the new glass skin
    inset_box("M_Core", GU0, GU1, GV0, GV1, INSET)
    inset_box("M_Penthouse", HU0, HU1, HV0, HV1, INSET)
    # 2. cornice ring -> a 0.5 m cap over the fins (outer edge .. parapet inner edge) carried by the fins, and a low
    #    deck curb (glass line .. inner edge, 37.8 -> Z_CURB) behind them, so the crown between the fin tops is open
    #    to the sky under the cap (review defect 1). Plan and top (40.0) are unchanged, so the lidar fit is too.
    #    Idempotent: massing_box replaces objects of the same name; the old closed parapet walls are removed.
    for n in ("M_ParapetS", "M_ParapetN", "M_ParapetW", "M_ParapetE"):
        o = mobj(n)
        if o is not None:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0:
                bpy.data.meshes.remove(me)
    A, R, M = "MAT_AluminiumPanel", "MAT_AluminiumPanel", "MAT_RoofMembrane"
    massing_box("M_CorniceS", OU0, OU1, OV0, PV0, Z_CAPB, Z_TOP, A, R)
    massing_box("M_CorniceN", OU0, OU1, PV1, OV1, Z_CAPB, Z_TOP, A, R)
    massing_box("M_CorniceW", OU0, PU0, PV0, PV1, Z_CAPB, Z_TOP, A, R)
    massing_box("M_CorniceE", PU1, OU1, PV0, PV1, Z_CAPB, Z_TOP, A, R)
    zc = Z_DECK - 0.1                    # above the top spandrel (..37.85) so the curb face never sits over it
    massing_box("M_DeckCurbS", GU0, GU1, GV0, PV0, zc, Z_CURB, A, M)
    massing_box("M_DeckCurbN", GU0, GU1, PV1, GV1, zc, Z_CURB, A, M)
    massing_box("M_DeckCurbW", GU0, PU0, PV0, PV1, zc, Z_CURB, A, M)
    massing_box("M_DeckCurbE", PU1, GU1, PV0, PV1, zc, Z_CURB, A, M)
    # 3. canopy: flat-topped blade with a thin silver edge and an inverted-hip soffit (Street View 2017)
    o = mobj("M_Canopy")
    if o is not None and not o.get("fac_shape"):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
        u0, u1, v0, v1 = CANOPY
        uc, hw = (u0 + u1) / 2, (u1 - u0) / 2
        pts = [(*W(u, v), Z_CAN_TOP) for u in (u0, u1) for v in (v0, v1)]
        pts += [(*W(u, v), Z_CAN_EDGE) for u in (u0, u1) for v in (v0, v1)]
        pts += [(*W(uc, v0), Z_CAN_LOW), (*W(uc, v1 - hw), Z_CAN_LOW)]
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        for g in res.get("geom_interior", []):
            if isinstance(g, bmesh.types.BMVert):
                bm.verts.remove(g)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mats = ["MAT_AluminiumPanel", "MAT_RoofMembrane", "MAT_MetalPanelDark"]
        for f in bm.faces:
            f.material_index = 1 if f.normal.z > 0.5 else 2 if f.normal.z < -0.05 else 0
        me = bpy.data.meshes.new("M_Canopy")
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(bpy.data.materials[m])
        box_uv(me)
        ob = bpy.data.objects.new("M_Canopy", me)
        bpy.data.collections[MCOLL].objects.link(ob)
        ob["fac_shape"] = 1
        ob["ground"] = 22.45


massing_edits()

COUNT = {}

# ================================================================== the four curtain walls
for side, cname in SIDES.items():
    P, (sa, sb), _ = frame(side)
    out = out_vec(side)
    depth = FIN_FACE[side]
    zlow = min(face_grade(side, s) for s in (sa, (sa + sb) / 2, sb)) - 0.4
    skin, spand, bars, fins = MB(), MB(), MB(), MB()

    # door bays on this face: (s0, s1) between fin backs
    doors = []
    if side == "N":
        doors = [(MU + k * PITCH + FIN_BACK / 2, MU + (k + 1) * PITCH - FIN_BACK / 2) for k in ENTRY_BAYS_N]
    if side == "S":
        doors = [(MU + k * PITCH + FIN_BACK / 2, MU + (k + 1) * PITCH - FIN_BACK / 2) for k in SOUTH_DOOR_KS]

    def runs(z0, z1, skip_doors):
        """face spans between door bays (or the whole face)"""
        cuts = sorted(doors) if skip_doors else []
        a = sa
        for d0, d1 in cuts:
            if d0 > a:
                yield a, d0
            a = d1
        if a < sb:
            yield a, sb

    # glass: per-floor strips only where the glass shows (vision + clerestory, F+0.08 .. F+T2; ground floor above the
    #    base light, door bays above the door head), so no glass sits behind the opaque lights (review defect 3)
    DOOR_H = 2.45
    F0 = FLOORS[0]
    for i, F in enumerate(FLOORS):
        if i == 0:
            spans = [(a, b, F0 + BASE_TEAL) for a, b in runs(0, 0, True)] + [(d0, d1, F0 + DOOR_H) for d0, d1 in doors]
        else:
            spans = [(sa, sb, F + 0.08)]
        for a, b, z0 in spans:
            skin.poly([P(a, GLASS_W, z0), P(b, GLASS_W, z0), P(b, GLASS_W, F + T2), P(a, GLASS_W, F + T2)],
                      "MAT_GlassTeal", out)

    # concrete plinth below floor 1 (where the grade falls away; full width, so the door bays sit on it) and the
    # opaque teal lights
    for a, b in runs(zlow, F0, False):
        spand.poly([P(a, SPAND_W, zlow), P(b, SPAND_W, zlow), P(b, SPAND_W, F0), P(a, SPAND_W, F0)], "MAT_Concrete", out)
    for a, b in runs(F0, F0 + BASE_TEAL, True):
        spand.poly([P(a, SPAND_W, F0), P(b, SPAND_W, F0), P(b, SPAND_W, F0 + BASE_TEAL), P(a, SPAND_W, F0 + BASE_TEAL)],
                   "MAT_SpandrelGlass", out)
    for i, F in enumerate(FLOORS):
        z0, z1 = F + T2, min(F + 3.875, Z_DECK - 0.15)
        spand.poly([P(sa, SPAND_W, z0), P(sb, SPAND_W, z0), P(sb, SPAND_W, z1), P(sa, SPAND_W, z1)], "MAT_SpandrelGlass", out)

    # glazing bars (aluminium): floor bars, transoms, base-light head; they pass behind the fins
    bw0, bw1 = GLASS_W - 0.02, 0.05
    for i, F in enumerate(FLOORS):
        if i > 0:
            bars.box(P, sa, sb, bw0, bw1 + 0.03, F - 0.08, F + 0.08, "MAT_AluminiumPanel")
        for t in (T1, T2):
            bars.box(P, sa, sb, bw0, bw1, F + t - 0.035, F + t + 0.035, "MAT_AluminiumPanel")
    for a, b in runs(F0, F0 + BASE_TEAL, True):
        bars.box(P, a, b, bw0, bw1, F0 + BASE_TEAL - 0.03, F0 + BASE_TEAL + 0.03, "MAT_AluminiumPanel")
        bars.box(P, a, b, bw0, bw1 + 0.04, F0 - 0.06, F0 + 0.04, "MAT_AluminiumPanel")
    bars.box(P, sa, sb, bw0, bw1, Z_DECK - 0.22, Z_HEAD, "MAT_AluminiumPanel")    # head bar in front of the deck curb

    # fins (trapezoid section, ground to the cap)
    fp = fin_positions(side)
    for s in fp:
        g = min(face_grade(side, s, 0.2), face_grade(side, s, depth)) - 0.3
        ring = [(s - FIN_BACK / 2, 0.0), (s + FIN_BACK / 2, 0.0), (s + FIN_FRONT / 2, depth), (s - FIN_FRONT / 2, depth)]
        fins.prism(P, ring, g, Z_CAPB + 0.02, "MAT_AluminiumPanel")
    COUNT[side] = {"fins": len(fp)}

    # corner posts: the solid corner where two fin rows meet (each face builds the post at its high-s end, so
    # S builds SE, E builds NE, N builds NW... the frames run S:+u, E:+v, N:+u, W:+v -> pick explicitly)
    def corner_post(cu, cv):
        u0, u1 = sorted((cu[0], cu[1]))
        v0, v1 = sorted((cv[0], cv[1]))
        g = min(grade(u, v) for u in (u0, u1) for v in (v0, v1)) - 0.3
        pts = [(*W(u, v), z) for u in (u0, u1) for v in (v0, v1) for z in (g, Z_CAPB + 0.02)]
        fins.convex(pts, BOX_FACES, "MAT_AluminiumPanel")

    if side == "S":
        corner_post((GU0 - FIN_FACE["W"], GU0 + 0.25), (GV0 - FIN_FACE["S"], GV0 + 0.25))     # SW
        corner_post((GU1 + FIN_FACE["E"], GU1 - 0.25), (GV0 - FIN_FACE["S"], GV0 + 0.25))     # SE
    if side == "N":
        corner_post((GU0 - FIN_FACE["W"], GU0 + 0.25), (GV1 + FIN_FACE["N"], GV1 - 0.25))     # NW
        corner_post((GU1 + FIN_FACE["E"], GU1 - 0.25), (GV1 + FIN_FACE["N"], GV1 - 0.25))     # NE

    # doors: aluminium frame, mid rail and transom in each door bay; door glass in front of the wall glass
    dmb = MB()
    for d0, d1 in doors:
        F = FLOORS[0]
        dh = DOOR_H
        dw = -0.02
        dmb.poly([P(d0, dw, F), P(d1, dw, F), P(d1, dw, F + dh), P(d0, dw, F + dh)], "MAT_GlassTeal", out)
        for a, b in ((d0, d0 + 0.09), (d1 - 0.09, d1), ((d0 + d1) / 2 - 0.03, (d0 + d1) / 2 + 0.03)):
            dmb.box(P, a, b, dw - 0.03, dw + 0.07, F, F + dh, "MAT_AluminiumPanel")
        for z0, z1 in ((F + dh - 0.04, F + dh + 0.08), (F + 0.95, F + 1.03), (F, F + 0.12)):
            dmb.box(P, d0, d1, dw - 0.03, dw + 0.07, z0, z1, "MAT_AluminiumPanel")
    if doors:
        dmb.emit(f"FAC_{cname}_Doors", CGLZ, nocollide=True)
        COUNT[side]["doors"] = len(doors)

    skin.emit(f"FAC_{cname}_Glass", CF[side])
    spand.emit(f"FAC_{cname}_Spandrel", CF[side])
    fins.emit(f"FAC_{cname}_Fins", CF[side])
    bars.emit(f"FAC_{cname}_Bars", CGLZ, nocollide=True)

# ---------------- north entrance: the canopy pier (rust-red, tapered: 1.15 m square at the foot, 1.45 m under the soffit)
mb = MB()
uc = (CANOPY[0] + CANOPY[1]) / 2
g = grade(uc, PIER_V) - 0.3
pts = [(*W(uc + a * 0.575, PIER_V + b * 0.575), g) for a in (-1, 1) for b in (-1, 1)]
pts += [(*W(uc + a * 0.725, PIER_V + b * 0.725), Z_CAN_LOW + 0.2) for a in (-1, 1) for b in (-1, 1)]
mb.convex([pts[0], pts[1], pts[3], pts[2], pts[4], pts[5], pts[7], pts[6]],
          [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "MAT_CortenSteel")
mb.emit("FAC_NORTH_CanopyPier", CF["N"])

# ---------------- north door threshold: concrete slab in front of the door bays, flush with floor 1 (review: the sills
#                  stood 0.15-0.25 m above the plaza with nothing under them)
P, _, _ = frame("N")
d0 = MU + ENTRY_BAYS_N[0] * PITCH
d1 = MU + (ENTRY_BAYS_N[-1] + 1) * PITCH
g = min(face_grade("N", s_, w_) for s_ in (d0, d1) for w_ in (0.2, 1.5)) - 0.3
mb = MB()
mb.box(P, d0, d1, -0.01, 1.5, g, FLOORS[0], "MAT_Concrete")
mb.emit("FAC_NORTH_Threshold", CF["N"])

# ---------------- south door: steps from the Frew St sidewalk up to floor 1 across three bays (k=-13..-11, Street View
#                  Nov 2024), landing between the fins, two cheek planters. The rise is set by the DEM (sidewalk ~21.96).
P, _, _ = frame("S")
sk0, sk1 = MU + SOUTH_STAIR_K[0] * PITCH, MU + SOUTH_STAIR_K[1] * PITCH
dc, hw = (sk0 + sk1) / 2, (sk1 - sk0) / 2
mb = MB()
F = FLOORS[0]
gs = face_grade("S", dc, FIN_FACE["S"] + 1.0)
nr = max(2, round((F - gs) / 0.15))
rise = (F - gs) / nr
tread = 0.33
w0 = FIN_FACE["S"] - 0.03                                  # landing front just behind the fin faces
mb.box(P, sk0 + FIN_BACK / 2, sk1 - FIN_BACK / 2, -0.01, w0, gs - 0.3, F, "MAT_Concrete")   # landing
for i in range(nr - 1):                                    # step i: top at F - (i+1) rise, out to w0 + (i+1) tread
    mb.box(P, dc - hw + 0.25, dc + hw - 0.25, w0, w0 + (i + 1) * tread, gs - 0.3, F - (i + 1) * rise, "MAT_Concrete")
for side_s in (-1, 1):                                     # cheek planters (concrete blocks, ~0.9 m above the walk)
    a = dc + side_s * (hw - 0.25)
    b = dc + side_s * (hw + 1.0)
    mb.box(P, min(a, b), max(a, b), w0 - 0.2, w0 + nr * tread + 0.1, gs - 0.3, gs + 0.9, "MAT_Concrete")
mb.emit("FAC_SOUTH_DoorSteps", CF["S"])
COUNT["S"]["steps"] = nr - 1

# ================================================================== penthouse (Hunt Institute) walls
PH = {"S": ((HU0, HU1), lambda s, w, z: (*W(s, HV0 - w), z), (0, -1)),
      "N": ((HU0, HU1), lambda s, w, z: (*W(s, HV1 + w), z), (0, 1)),
      "W": ((HV0, HV1), lambda s, w, z: (*W(HU0 - w, s), z), (-1, 0)),
      "E": ((HV0, HV1), lambda s, w, z: (*W(HU1 + w, s), z), (1, 0))}
Z_PSILL, Z_PHEAD = 38.75, 41.80                            # window band (Google 3D obliques; under the sunshade)
pskin, pmull, ptrim = MB(), MB(), MB()
nm = 0
for side, ((sa, sb), P, _) in PH.items():
    out = out_vec(side)
    pskin.poly([P(sa, 0.0, Z_DECK - 0.2), P(sb, 0.0, Z_DECK - 0.2), P(sb, 0.0, Z_PSILL), P(sa, 0.0, Z_PSILL)],
               "MAT_AluminiumPanel", out)
    pskin.poly([P(sa, -0.08, Z_PSILL), P(sb, -0.08, Z_PSILL), P(sb, -0.08, Z_PHEAD), P(sa, -0.08, Z_PHEAD)],
               "MAT_GlassTeal", out)
    # head panel stops under the roof slab edge (42.15-42.45 at the wall line), so the two never overlap
    pskin.poly([P(sa, 0.03, Z_PHEAD), P(sb, 0.03, Z_PHEAD), P(sb, 0.03, Z_EAVE - 0.3), P(sa, 0.03, Z_EAVE - 0.3)],
               "MAT_AluminiumPanel", out)
    # sill and head bars
    pmull.box(P, sa, sb, -0.1, 0.06, Z_PSILL - 0.04, Z_PSILL + 0.04, "MAT_AluminiumPanel")
    pmull.box(P, sa, sb, -0.1, 0.06, Z_PHEAD - 0.04, Z_PHEAD + 0.04, "MAT_AluminiumPanel")
    # close-set mullion fins on the half module of the main grid (0.7125 m)
    c0 = MU if side in "SN" else MV
    half = PITCH / 2
    kk = math.ceil((sa + 0.3 - c0) / half)
    while c0 + kk * half < sb - 0.3:
        s = c0 + kk * half
        pmull.box(P, s - 0.04, s + 0.04, -0.1, 0.22, Z_PSILL, Z_PHEAD, "MAT_AluminiumPanel")
        nm += 1
        kk += 1
    # eave: a thin fascia / gutter projecting 0.25 m
    ptrim.box(P, sa - 0.25, sb + 0.25, 0.0, 0.25, Z_EAVE - 0.22, Z_EAVE + 0.06, "MAT_AluminiumPanel")
# penthouse corner posts
for u in (HU0, HU1):
    for v in (HV0, HV1):
        su, sv = (1 if u == HU1 else -1), (1 if v == HV1 else -1)
        pts = [(*W(u + su * a, v + sv * b), z) for a in (-0.15, 0.06) for b in (-0.15, 0.06) for z in (Z_DECK - 0.2, Z_EAVE)]
        pskin.convex(pts, BOX_FACES, "MAT_AluminiumPanel")
# sunshade ring (review defect 2): a flat aluminium lattice at Z_SHADE0..Z_SHADE1 from the penthouse walls out to the
# old outline: 0.25 m outer fascia, an inner beam on the wall, slats 0.08 m wide at 0.3 m pitch parallel to the wall,
# cross ribs on the 1.425 m module. S/N rings run the full outer length (they own the corners), W/E fit between them.
SH = {"S": (HV0 - SV0, (SU0, SU1), (HU0, HU1)), "N": (SV1 - HV1, (SU0, SU1), (HU0, HU1)),
      "W": (HU0 - SU0, (SV0, SV1), (HV0, HV1)), "E": (SU1 - HU1, (SV0, SV1), (HV0, HV1))}
shade = MB()
nsl = nrib = 0
for side, (D, (oa, ob), (ia, ib)) in SH.items():
    _, P, _ = PH[side]
    ends = (oa, ob) if side in "SN" else (oa + 0.06, ob - 0.06)          # outer run (S/N own the corners)
    slat_ends = (oa + 0.05, ob - 0.05) if side in "SN" else (ia, ib)
    shade.box(P, ends[0], ends[1], D - 0.06, D, Z_SHADE1 - 0.25, Z_SHADE1, "MAT_AluminiumPanel")      # fascia
    beam = (oa + 0.05, ob - 0.05) if side in "SN" else (ia, ib)
    shade.box(P, beam[0], beam[1], 0.05, 0.2, Z_SHADE0, Z_SHADE1, "MAT_AluminiumPanel")              # inner beam
    w = 0.35
    while w + 0.04 < D - 0.1:
        shade.box(P, slat_ends[0], slat_ends[1], w - 0.04, w + 0.04, Z_SHADE1 - 0.12, Z_SHADE1, "MAT_AluminiumPanel")
        nsl += 1
        w += 0.3
    c0 = MU if side in "SN" else MV
    kk = math.ceil((slat_ends[0] + 0.1 - c0) / PITCH)
    while c0 + kk * PITCH < slat_ends[1] - 0.1:
        sc = c0 + kk * PITCH
        shade.box(P, sc - 0.04, sc + 0.04, 0.2, D - 0.06, Z_SHADE0, Z_SHADE1 - 0.04, "MAT_AluminiumPanel")
        nrib += 1
        kk += 1
shade.emit("ROOF_Penthouse_Sunshade", CRD, nocollide=True)
COUNT["sunshade"] = {"slats": nsl, "ribs": nrib}
pskin.emit("ROOF_Penthouse_Walls", CROOF)
pmull.emit("ROOF_Penthouse_Mullions", CRD, nocollide=True)
ptrim.emit("ROOF_Penthouse_Eave", CRD, nocollide=True)
COUNT["penthouse_mullions"] = nm

# ================================================================== roofs
# standing seams on the bronze hip roof, 0.6 m apart, running down the slopes
SL = (Z_RIDGE - Z_EAVE) / ((HV1 - HV0) / 2)
SEAM_P, SEAM_W, SEAM_H = 0.60, 0.035, 0.045


def roof_z(u, v):
    return Z_EAVE + SL * min(v - HV0, HV1 - v, u - HU0, HU1 - u)


seams = MB()
ns = 0


def seam(p0, p1, up):
    """a small triangular rib from p0 to p1 (G u, v), sitting on the hip-roof plane"""
    global ns
    (u0, v0), (u1, v1) = p0, p1
    du, dv = u1 - u0, v1 - v0
    L = math.hypot(du, dv)
    nu, nv = -dv / L * SEAM_W, du / L * SEAM_W
    a0, a1 = (u0 + nu, v0 + nv), (u0 - nu, v0 - nv)
    b0, b1 = (u1 + nu, v1 + nv), (u1 - nu, v1 - nv)
    z0, z1 = roof_z(u0, v0) + 0.005, roof_z(u1, v1) + 0.005
    t0, t1 = (*W(u0, v0), z0 + SEAM_H), (*W(u1, v1), z1 + SEAM_H)
    seams.poly([(*W(*a0), z0), (*W(*b0), z1), t1, t0], "MAT_RoofMetal", (0, 0, 1))
    seams.poly([(*W(*a1), z0), t0, t1, (*W(*b1), z1)], "MAT_RoofMetal", (0, 0, 1))
    ns += 1


half_d = (HV1 - HV0) / 2
u = HU0 + SEAM_P / 2
while u < HU1:
    reach = min(u - HU0, HU1 - u, half_d) - 0.05
    if reach > 0.3:
        seam((u, HV0 + 0.02), (u, HV0 + reach), 1)        # south slope
        seam((u, HV1 - 0.02), (u, HV1 - reach), 1)        # north slope
    u += SEAM_P
v = HV0 + SEAM_P / 2
while v < HV1:
    reach = min(v - HV0, HV1 - v) - 0.05
    if reach > 0.3:
        seam((HU0 + 0.02, v), (HU0 + reach, v), 1)        # west hip end
        seam((HU1 - 0.02, v), (HU1 - reach, v), 1)        # east hip end
    v += SEAM_P
# ridge and hip cappings
cap = MB()
ur0, ur1 = HU0 + half_d, HU1 - half_d
for (pa, pb) in (((ur0, V_RIDGE), (ur1, V_RIDGE)), ((HU0, HV0), (ur0, V_RIDGE)), ((HU0, HV1), (ur0, V_RIDGE)),
                 ((HU1, HV0), (ur1, V_RIDGE)), ((HU1, HV1), (ur1, V_RIDGE))):
    (u0, v0), (u1, v1) = pa, pb
    za, zb = (Z_EAVE if (u0, v0) != (ur0, V_RIDGE) and (u0, v0) != (ur1, V_RIDGE) else Z_RIDGE), Z_RIDGE
    L = math.hypot(u1 - u0, v1 - v0)
    nu, nv = -(v1 - v0) / L * 0.12, (u1 - u0) / L * 0.12
    pts = [(*W(u0 + s * nu, v0 + s * nv), za + h) for s in (-1, 1) for h in (-0.02, 0.07)]
    pts += [(*W(u1 + s * nu, v1 + s * nv), zb + h) for s in (-1, 1) for h in (-0.02, 0.07)]
    cap.convex(pts, BOX_FACES, "MAT_RoofMetal")
seams.emit("ROOF_StandingSeams", CRD, nocollide=True)
cap.emit("ROOF_RidgeHipCaps", CRD, nocollide=True)
COUNT["seams"] = ns

# roof deck: membrane walkway pads are not visible in lidar; the small vent at the NW corner is (39.0-39.2)
mb = MB()
P = lambda s, w, z: (*W(s, w), z)  # noqa: E731  (s = u, w = v)
mb.box(P, 232.55, 233.55, -363.4, -362.4, Z_DECK - 0.05, 39.1, "MAT_AluminiumPanel")
mb.box(P, 232.45, 233.65, -363.5, -362.3, 39.1, 39.2, "MAT_AluminiumPanel")
mb.emit("ROOF_DeckVent_NW", CROOF)

# ------------------------------------------------------------------ report + save
tot = 0
per = {}
model = bpy.data.collections[COLL]
for c in [model] + list(model.children):
    n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in c.objects if o.type == "MESH")
    per[c.name] = (len(c.objects), n)
    tot += n
used = sorted({s.material.name for c in model.children for o in c.objects if o.type == "MESH"
               for s in o.material_slots if s.material})
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("COUNT", json.dumps(COUNT))
print("MATERIALS", len(used), used)
bpy.ops.wm.save_mainfile()
