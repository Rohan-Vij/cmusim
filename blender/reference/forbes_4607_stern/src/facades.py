# Joseph Stern Building (Hillel Jewish University Center), 4607 Forbes Avenue (OSM way/172661098, NOT CMU):
# facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4607_stern.blend \
#       --python blender/reference/forbes_4607_stern/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_4607_STERN_MASSING, no verify / save), then reshapes the Forbes side of the
#    massing so that the facade can be recessed where the real one is (all numbers from the lidar, _pts.npy):
#    - M_Front is split at the band soffit (Z 10.88): M_Front (above) has its west front pulled back from v 0.02 to
#      v 0.35 (brick skin goes on at v 0.02, the measured upper wall; windows recessed to v 0.30), and the east bay
#      front from v 0.60 to 1.00 (glass at v 0.92, fin tubes in front); M_Front_Low (below the soffit) follows the
#      curved glass wall: v = 0.60 + 0.045 (u + 21.45)^2 from the west pier (u -21.45) to the entrance (u -15.15),
#      then the entrance plane v 2.45 to the pylon (u -13.00);
#    - M_Pylon leans: its face runs from v +0.22 at the base to v -0.75 at the top (wall returns: Z 7-9 at v -0.05,
#      Z 10-12 at -0.3, Z 15-19 at -0.64..-0.75; the west pier, measured the same way, is plumb);
#    - M_Parapet_S's front moves back to v 0.36 (behind the louvre band); M_Fins_1 / _2 become the white wedge-shaped
#      fin tops (flat top 19.10 over v 0.6..2.0, as the lidar shows) on the two big tube fins.
# 2. rebuilds every other child collection of FORBES_4607_STERN (FACADE_S, ROOFS, TRIM_DETAIL, ROOF_DETAIL,
#    SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Nov 2024, pano QOiImORoF0or...
# on the south side of Forbes: heading 0 fov 90 pitch 12 (whole front), heading 0 fov 60 pitch 35 (upper storey,
# band, curved glass, fins), heading 5 fov 30 pitch 2 (entrance close-up). Positions come from the lidar (column,
# pier, glass and plate returns, see NOTES); the photo gives counts, materials and heights (+-0.15 m).
# Frames: G = building grid (massing.py): u east (toward Pepper Space), v north (away from Forbes), TH 2.5 deg;
# Z = world. Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_4607_stern", "FORBES_4607_STERN"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py", encoding="utf-8").read(), MS)          # fresh massing (no verify / save)
G, rect, dem_at, prism = MS["G"], MS["rect"], MS["dem_at"], MS["prism"]
WEST_F, EAST, STEP, COURT_N = MS["WEST_F"], MS["EAST"], MS["STEP"], MS["COURT_N"]
roof_f, roof_r = MS["roof_f"], MS["roof_r"]
Z_BASE = MS["Z_BASE"]
_c, _s = MS["_c"], MS["_s"]

BRICK, ROOFM, METAL, STUCCO = "MAT_BuffBrick", "MAT_RoofMembraneDark", "MAT_MetalGrey", "MAT_StuccoGrey"
STONE, WHITE, GLASS, SILVER = "MAT_CastStone", "MAT_WhitePanel", "MAT_GlassDark", "MAT_MullionSilver"

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]


# ------------------------------------------------------------------ materials (shared names / colours)
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


mat(STONE, (0.80, 0.77, 0.69), 0.85)                     # the carved band, pedestal caps, door plate, copings, paving
mat(WHITE, (0.86, 0.86, 0.84), 0.5, 0.1)                 # white round columns, stubs, tube fins, east-bay panels
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark blue-grey reflective glazing (shared)
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)               # clear-anodised mullions, door frames, louvres, rail, lantern
for n in (BRICK, ROOFM, METAL, STUCCO):
    assert n in bpy.data.materials, n                    # from massing.py

# ------------------------------------------------------------------ lines (grid G), measured
U_PIER_W = -21.45          # inner (east) edge of the wide west pier: glass returns start at u -21.8..-21.3, v 0.55
U_ENT0 = -15.15            # entrance: from the right pedestal's east side ...
U_PYL = -13.00             # ... to the pylon's west face
Z_SOFF = 10.88             # band soffit (band 10.88..11.65; NOTES: carved band Z ~10.9-11.65)
Z_BAND = 11.65
Z_SOFV = Z_SOFF - 0.015    # visible soffit face, 15 mm under M_Front's underside (review: z-fight at Z_SOFF)
V_UP = 0.35                # massing face of the upper west front after the pull-back
OFF = 0.33                 # brick skin at w OFF = v 0.02 (upper-wall returns at v 0.01-0.07)
GW = 0.05                  # glass plane, w out of a massing face
V_EB = 1.00                # massing face of the east bay after the pull-back; glass at v 0.92 (returns 0.72-1.0)


def cv(u):
    """curved ground / second-storey glass wall, v of the glass (returns: u -21.3 v 0.6, -20.0 0.7, -18.1 1.1,
    -17.2 1.4, -15.7 1.9)"""
    d = max(0.0, u - U_PIER_W)
    return 0.60 + 0.045 * d * d


V_ENT = 2.40               # entrance glass / doors (door-head plate returns at v 2.2-2.8, Z 5.9-6.1)
Z_PED = 5.70               # pedestal top = curtain-wall transom = east-bay panel top (photo, plate bottom)
Z_BASEW = 4.75             # brick base wall under the curved glass (review: photo ends it at ~Z 4.8)
COLS = [(-18.97, 0.35), (-15.65, 0.35)]   # round columns: return clusters u -19.35..-18.60 and -15.64..-15.38, front v 0.0
R_COL = 0.35
PEDS = [(-19.50, -18.45), (-16.25, U_ENT0)]  # brick pedestals (right one: returns at u -16.24, door frame at -15.08)
STUBS = [-20.40, -17.30]   # short white tubes hung from the soffit, at the bay centres (photo)
LANTERN = (-14.20, 0.75, 0.38, 7.45, 9.80)   # stainless cylinder over the door: returns u -14.4..-14.0, v 0.34-0.41
# upper storey: piers over the columns (dense returns at v 0.0-0.1 at u -19.5..-18.5 and -15.75..-15.25)
BAYS = [(-21.45, -19.45), (-18.45, -16.00), (-15.00, U_PYL)]
Z_WIN0, Z_WIN1, Z_LOUV1, Z_PIER = 11.75, 16.25, 17.50, 17.70
# east bay (pylon east face u -12.30 .. east pier u -8.80)
EB0, EB1 = -12.30, -8.80
TUBES = [-11.25, -9.95]    # big tube fins (photo 1/3 and 2/3; fin-top lidar clusters at -11.4 and -10.05)
THIN = [-11.96, -10.59, -9.27]  # slim white mullion tubes between the six glazing strips
Z_EBG1 = 16.90             # east-bay glazing head, white cap above
Z_FIN = 19.10              # fin tops (lidar p90 19.10-19.13, flat over v 0.6..2.0)


def pylon_v(z):
    return 0.10 - 0.0567 * (z - 4.8)


# ------------------------------------------------------------------ 1. reshape the massing
def _wv(x, y):
    dx, dy = x - MS["OX"], y - MS["OY"]
    return -dx * _s + dy * _c


_ns = Vector((-_s, _c, 0.0))           # +v in world xy


def drop(name):
    o = bpy.data.objects.get(name)
    if o:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)


# M_Front -> upper block (soffit .. roof) + lower block with the curved glass recess
drop("M_Front")
TAIL = [(EB0, V_EB), (EB1, V_EB), (EB1, 0.60), (EAST, 0.60), (EAST, 1.0), (-9.10, 7.0), (-9.10, COURT_N),
        (EAST, COURT_N), (EAST, STEP), (WEST_F, STEP)]
WR = [BRICK, ROOFM]
prism("M_Front", [(WEST_F, V_UP), (EB0, V_UP)] + TAIL, Z_SOFF, roof_f, WR, top_mat=1)
CURVE_U = [U_PIER_W + (U_ENT0 - U_PIER_W) * k / 16 for k in range(17)]
LOW = ([(WEST_F, V_UP), (U_PIER_W, V_UP)] + [(u, cv(u) + GW) for u in CURVE_U] +
       [(U_PYL, V_ENT + GW), (U_PYL, 1.59), (EB0, 1.59)] + TAIL)
prism("M_Front_Low", LOW, Z_BASE, Z_SOFF, WR, top_mat=1)

# the pylon leans forward
_moved = 0
for vx in bpy.data.objects["M_Pylon"].data.vertices:
    if abs(_wv(vx.co.x, vx.co.y) - (-0.75)) < 0.02:
        vx.co += _ns * (pylon_v(vx.co.z) - (-0.75))
        _moved += 1
bpy.data.objects["M_Pylon"].data.update()
# front parapet behind the louvre band
for vx in bpy.data.objects["M_Parapet_S"].data.vertices:
    if abs(_wv(vx.co.x, vx.co.y) - 0.03) < 0.02:
        vx.co += _ns * (V_UP + 0.01 - 0.03)
        _moved += 1
bpy.data.objects["M_Parapet_S"].data.update()
print("MASSING verts moved", _moved)

# slot filler at the Starbucks junction (review): the front metre is buff brick up to the pier-cap line (17.70), so
# the west pier runs straight into the Starbucks east return as in Street View; the rest stays grey stucco at 16.0
drop("M_Fill_W")
_nbw = MS["nb_w"]
V_FF = 1.00
_fx0 = _nbw(MS["FRONT_W"]) - 0.02
_fx1 = _fx0 + (_nbw(17.71) - _nbw(MS["FRONT_W"])) * (V_FF - MS["FRONT_W"]) / (17.71 - MS["FRONT_W"])
prism("M_Fill_W_Front", [(_fx0, MS["FRONT_W"]), (WEST_F + 0.01, MS["FRONT_W"]), (WEST_F + 0.01, V_FF), (_fx1, V_FF)],
      Z_BASE, 17.70, [BRICK])
prism("M_Fill_W", [(_fx1, V_FF), (WEST_F + 0.01, V_FF), (WEST_F + 0.01, STEP), (MS["WEST_R"] + 0.01, STEP),
                   (MS["WEST_R"] + 0.01, 18.80), (-23.24, 18.80), (-23.20, 17.73), (_nbw(17.71) - 0.02, 17.71)],
      Z_BASE, MS["FILL_TOP"], [STUCCO])

# fin tops: white wedges on the two big tubes (narrow at the tube, wider at the back), flat top
_pb = lambda u, v: roof_f(u, v) - 0.10
drop("M_Fins_1")
drop("M_Fins_2")
for i, tu in enumerate(TUBES):
    prism(f"M_Fins_{i + 1}", [(tu - 0.18, 0.60), (tu + 0.18, 0.60), (tu + 0.33, 2.00), (tu - 0.33, 2.00)],
          _pb, Z_FIN, [WHITE])

# ------------------------------------------------------------------ 2. clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


def ter(u, v):
    return ter_xy(*G(u, v))


def W3(u, v, z):
    return Vector((*G(u, v), z))


def gvec(du, dv):
    """grid direction -> world xy vector"""
    return Vector((du * _c - dv * _s, du * _s + dv * _c, 0.0))


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
        s.m.append(s._mi(m))

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)

    def vtube(s, mb, sc, wc, r, z0, z1, m, n=10, top=True, bottom=False):
        """vertical cylinder at local (sc, wc)"""
        c = s.P(sc, wc, 0.0)
        ring = [Vector((math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0)) for k in range(n)]
        lo = [c + d * r + Vector((0, 0, z0)) for d in ring]
        hi = [c + d * r + Vector((0, 0, z1)) for d in ring]
        for k in range(n):
            j = (k + 1) % n
            mb.face([lo[k], lo[j], hi[j], hi[k]], ring[k] + ring[j], m)
        if top:
            mb.face(hi, (0, 0, 1), m)
        if bottom:
            mb.face(lo[::-1], (0, 0, -1), m)


def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1, z0..z1, cut by W.holes (a, b, za, zt, nobot, rev); reveals (material rev) run
    back to the massing face (w 0)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4], h[5] or m))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot, rev in H:
        if zt < z1 - 1e-4:
            W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, rev)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, rev)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, rev)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, rev)


def frame(W, a, b, za, zt, m=SILVER, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=(), mb=None):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    mb = W.db if mb is None else mb
    W.box(mb, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(mb, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(mb, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(mb, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(mb, a + fw, b - fw, w, w + d * 0.8, z - 0.035, z + 0.035, m, "FTD")
    for x in bars_s:
        W.box(mb, x - 0.035, x + 0.035, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def gprism(mb, poly, z0, z1, m, sides=True, bottom=True):
    """closed prism over a CCW (u, v) polygon; z0 / z1 world Z numbers or f(u, v)"""
    zf = lambda z, u, v: z(u, v) if callable(z) else z
    b = [W3(u, v, zf(z0, u, v)) for u, v in poly]
    t = [W3(u, v, zf(z1, u, v)) for u, v in poly]
    mb.face(t, (0, 0, 1), m)
    if bottom:
        mb.face(b[::-1], (0, 0, -1), m)
    if sides:
        cx = sum(p.x for p in b) / len(b)
        cy = sum(p.y for p in b) / len(b)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            mid = (b[i] + b[j]) / 2
            mb.face([b[i], b[j], t[j], t[i]], (mid.x - cx, mid.y - cy, 0), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    gprism(mb, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, m)


def vcyl(mb, u, v, r, z0, z1, m, n=8, top=True, bottom=False, r1=None):
    """vertical cylinder (or frustum, top radius r1) at grid point (u, v), world Z z0..z1"""
    r1 = r if r1 is None else r1
    c = W3(u, v, 0.0)
    ring = [Vector((math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0)) for k in range(n)]
    lo = [c + d * r + Vector((0, 0, z0)) for d in ring]
    hi = [c + d * r1 + Vector((0, 0, z1)) for d in ring]
    for k in range(n):
        j = (k + 1) % n
        mb.face([lo[k], lo[j], hi[j], hi[k]], ring[k] + ring[j], m)
    if top and r1 > 1e-4:
        mb.face(hi, (0, 0, 1), m)
    if bottom:
        mb.face(lo[::-1], (0, 0, -1), m)


def sign(name, text, quad_pts, nrm, m):
    mb = MB()
    mb.face(quad_pts, nrm, m)
    ob = emit(mb, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


OUT = gvec(0, -1)          # outward (south) in world xy

# ================================================================== SOUTH: upper west front (band .. pier tops)
S = Wall("S", (WEST_F, V_UP), (U_PYL, V_UP), "S")        # s = u - WEST_F, outward = south
su = lambda u: u - WEST_F
SPIER = su(U_PIER_W)                                     # 1.19: west pier's inner edge
for a, b in BAYS:
    S.holes.append((su(a), su(b), Z_BAND, Z_PIER, True, BRICK))
skin(S, Z_BASE, Z_PIER, BRICK, 0.0, SPIER)               # wide west pier, full height
skin(S, Z_BAND, Z_PIER, BRICK, SPIER, S.L)               # upper storey: piers between the three bays
S.rect_s(S.mb, SPIER, 0.0, OFF, Z_BASE, Z_SOFF, 1, BRICK)  # pier return into the glass recess
# pier tops (brick, with a thin stone cap)
for a, b in [(0.0, su(BAYS[0][0])), (su(BAYS[0][1]), su(BAYS[1][0])), (su(BAYS[1][1]), su(BAYS[2][0]))]:
    S.box(S.mb, a, b, 0.0, OFF + 0.02, Z_PIER, Z_PIER + 0.06, STONE, "FTLR")
# bays: glass, frames, the central white tube, louvre band
for a, b in BAYS:
    sa, sb = su(a), su(b)
    S.rect_w(S.mb, sa, sb, Z_BAND, Z_WIN1, GW, GLASS)
    sc = (sa + sb) / 2
    S.vtube(S.db, sc, GW + 0.16, 0.15, Z_BAND, Z_WIN1, WHITE, n=12, top=False)
    hz = Z_WIN1 - Z_WIN0
    bz = (Z_WIN0 + hz / 3, Z_WIN0 + 2 * hz / 3)
    for wa, wb in ((sa + 0.04, sc - 0.15), (sc + 0.15, sb - 0.04)):
        frame(S, wa, wb, Z_BAND, Z_WIN1, bars_z=bz, bars_s=((wa + wb) / 2,))
    # louvre band: pale metal box in front of the parapet, 3 panels, grooves, coping
    S.box(S.mb, sa, sb, 0.0, 0.23, Z_WIN1, Z_LOUV1, SILVER, "FTD")
    for z in (Z_WIN1 + 0.40, Z_WIN1 + 0.80):
        S.box(S.db, sa, sb, 0.23, 0.245, z - 0.02, z + 0.02, METAL, "FTD")
# stone band with the carved name, and its soffit back to the curved glass
S.box(S.mb, SPIER, S.L, 0.0, OFF + 0.12, Z_SOFV, Z_BAND, STONE, "FTL")   # underside = F_S_soffit
sign("SIGN_1", "JEWISH UNIVERSITY CENTER",
     [S.P(SPIER + 0.10, OFF + 0.125, Z_SOFF + 0.05), S.P(S.L - 0.10, OFF + 0.125, Z_SOFF + 0.05),
      S.P(S.L - 0.10, OFF + 0.125, Z_BAND - 0.05), S.P(SPIER + 0.10, OFF + 0.125, Z_BAND - 0.05)], S.N(0, 1, 0), STONE)
SO = MB()
for u0, u1 in zip(CURVE_U, CURVE_U[1:]):
    SO.face([W3(u0, -0.10, Z_SOFV), W3(u1, -0.10, Z_SOFV), W3(u1, cv(u1) + GW, Z_SOFV), W3(u0, cv(u0) + GW, Z_SOFV)],
            (0, 0, -1), STONE)
SO.face([W3(U_ENT0, -0.10, Z_SOFV), W3(U_PYL, -0.10, Z_SOFV), W3(U_PYL, V_ENT + GW, Z_SOFV),
         W3(U_ENT0, V_ENT + GW, Z_SOFV)], (0, 0, -1), STONE)
emit(SO, "F_S_soffit", "FACADE_S")
# railing along the top of the front (posts at the piers and every ~1.2 m, two rails)
RL = MB()
V_RAIL = 0.20
xs = [WEST_F + 0.10]
while xs[-1] < U_PYL - 1.3:
    xs.append(xs[-1] + 1.19)
xs.append(U_PYL - 0.08)
for x in xs:
    gbox(RL, x - 0.025, x + 0.025, V_RAIL - 0.025, V_RAIL + 0.025, Z_LOUV1, 17.98, SILVER)
for z in (17.70, 17.95):
    gbox(RL, WEST_F + 0.08, U_PYL - 0.05, V_RAIL - 0.02, V_RAIL + 0.02, z - 0.02, z + 0.02, SILVER)
emit(RL, "F_S_railing", DETAIL, collide=False)
emit(S.mb, "F_S_skin", "FACADE_S")
emit(S.db, "F_S_detail", DETAIL, collide=False)

# ================================================================== SOUTH: ground + second storey (curved glass)
CW, CD = MB(), MB()        # facade (collides), detail


def seg_frame(u0, u1):
    p0, p1 = Vector((u0, cv(u0))), Vector((u1, cv(u1)))
    t = (p1 - p0).normalized()
    n = gvec(t.y, -t.x)    # outward: right of the +u direction = south-ish
    return n


def wpt(u, v, w, z, n):
    return W3(u, v, z) + n * w


Z_TR = [Z_PED, 6.74, 7.78, 8.81, 9.85]   # review: 4 transoms over the pedestal line -> 5 rows of ~1.04 m
for u0, u1 in zip(CURVE_U, CURVE_U[1:]):
    v0, v1 = cv(u0), cv(u1)
    n = seg_frame(u0, u1)
    CW.face([W3(u0, v0, Z_BASEW), W3(u1, v1, Z_BASEW), W3(u1, v1, Z_SOFF), W3(u0, v0, Z_SOFF)], n, GLASS)
    CW.face([W3(u0, v0, Z_BASE), W3(u1, v1, Z_BASE), W3(u1, v1, Z_BASEW), W3(u0, v0, Z_BASEW)], n, BRICK)
    # sill (stone) and transoms (silver) following the curve
    for z, h, d, m in [(Z_BASEW, 0.06, 0.07, STONE)] + [(z, 0.07, 0.06, SILVER) for z in Z_TR] + \
                      [(Z_SOFF - 0.035, 0.07, 0.06, SILVER)]:
        za, zb = z - h / 2, z + h / 2
        CD.face([wpt(u0, v0, d, za, n), wpt(u1, v1, d, za, n), wpt(u1, v1, d, zb, n), wpt(u0, v0, d, zb, n)], n, m)
        CD.face([wpt(u0, v0, 0, zb, n), wpt(u1, v1, 0, zb, n), wpt(u1, v1, d, zb, n), wpt(u0, v0, d, zb, n)],
                (0, 0, 1), m)
        CD.face([wpt(u0, v0, 0, za, n), wpt(u1, v1, 0, za, n), wpt(u1, v1, d, za, n), wpt(u0, v0, d, za, n)],
                (0, 0, -1), m)
# vertical mullions: 8 lights from the west pier to the entrance (photo: 3 lights per bay between the columns)
for k in range(1, 8):
    u = U_PIER_W + (U_ENT0 - U_PIER_W) * k / 8
    t = Vector((1.0, 0.09 * (u - U_PIER_W))).normalized()
    tw, n = gvec(t.x, t.y), gvec(t.y, -t.x)
    c = W3(u, cv(u), 0.0)
    for (a, b) in ((-0.035, 0.035),):
        p = [c + tw * a, c + tw * b, c + tw * b + n * 0.07, c + tw * a + n * 0.07]
        CD.face([p[1] + Vector((0, 0, Z_BASEW)), p[2] + Vector((0, 0, Z_BASEW)), p[2] + Vector((0, 0, Z_SOFF)),
                 p[1] + Vector((0, 0, Z_SOFF))], tw, SILVER)
        CD.face([p[2] + Vector((0, 0, Z_BASEW)), p[3] + Vector((0, 0, Z_BASEW)), p[3] + Vector((0, 0, Z_SOFF)),
                 p[2] + Vector((0, 0, Z_SOFF))], n, SILVER)
        CD.face([p[3] + Vector((0, 0, Z_BASEW)), p[0] + Vector((0, 0, Z_BASEW)), p[0] + Vector((0, 0, Z_SOFF)),
                 p[3] + Vector((0, 0, Z_SOFF))], -tw, SILVER)
emit(CW, "F_S_curtainwall", "FACADE_S")
emit(CD, "F_S_curtainwall_detail", DETAIL, collide=False)

# pedestals (brick, stone cap carrying the 4607 on the right one), columns, stubs
PD = MB()
CO = MB()
for (a, b) in PEDS:
    vb = min(cv(b) + 0.15, V_ENT + GW)
    gbox(PD, a, b, 0.0, vb, Z_BASE, Z_PED - 0.30, BRICK)
    gbox(PD, a - 0.02, b + 0.02, -0.02, vb, Z_PED - 0.30, Z_PED, STONE)
for (cu, cvv) in COLS:
    vcyl(CO, cu, cvv, R_COL, Z_PED, Z_SOFF, WHITE, n=16, top=False)
    vcyl(CO, cu, cvv, R_COL + 0.04, Z_PED, Z_PED + 0.08, WHITE, n=16, top=True)   # base ring
emit(PD, "F_S_pedestals", "FACADE_S")
emit(CO, "F_S_columns", "FACADE_S")
ST = MB()
for u in STUBS:
    vcyl(ST, u, 0.35, 0.22, 9.95, Z_SOFF, WHITE, n=12, top=False, bottom=False)
    vcyl(ST, u, 0.35, 0.17, 9.97, 9.98, METAL, n=12, top=False, bottom=True)        # dark open end
emit(ST, "F_S_stubs", DETAIL, collide=False)
# hanging stainless lantern over the entrance, on two rods, lamp under it
LN = MB()
lu, lv, lr, lz0, lz1 = LANTERN
vcyl(LN, lu, lv, lr, lz0, lz1, SILVER, n=16, top=True, bottom=True)
for du in (-0.20, 0.20):
    gbox(LN, lu + du - 0.015, lu + du + 0.015, lv - 0.015, lv + 0.015, lz1, Z_SOFF, SILVER)
vcyl(LN, lu, lv, 0.06, lz0 - 0.22, lz0, WHITE, n=8, top=False, bottom=True)
emit(LN, "F_S_lantern", DETAIL, collide=False)

# --- the entrance: double glass door with a sidelight, stone plate with the building name, dark glass to the soffit
E = Wall("EN", (U_ENT0, V_ENT + GW), (U_PYL, V_ENT + GW), "S")
eu = lambda u: u - U_ENT0
DA, DB = eu(-15.08), eu(-13.27)                      # door pair with its frame (photo, 127 px/m at the door plane)
Z_SILL = round(max(ter(u, V_ENT - 0.4) for u in (-15.0, -14.2, -13.4)) + 0.02, 3)
Z_DH = 5.57                                          # door head (plate 5.62..6.05 under the pedestal-top line)
print("ENTRANCE SILL", Z_SILL, "sidewalk", round(ter(-14.2, -1.0), 3))
E.rect_w(E.mb, 0.0, E.L, Z_SILL - 0.02, Z_SOFF, GW, GLASS)
E.box(E.mb, 0.0, E.L, GW, GW + 0.08, Z_DH + 0.05, Z_DH + 0.48, STONE, "FTDLR")      # name plate
frame(E, DA, DB, Z_SILL - 0.02, Z_DH, fw=0.07, d=0.06)
frame(E, DB, E.L, Z_SILL - 0.02, Z_DH, fw=0.05, d=0.06)                            # sidelight
DM = (DA + DB) / 2
for la, lb in ((DA + 0.07, DM), (DM, DB - 0.07)):                                  # leaves: stiles, rails, pulls
    E.box(E.db, la, la + 0.08, GW, GW + 0.05, Z_SILL, Z_DH - 0.07, SILVER, "FLR")
    E.box(E.db, lb - 0.08, lb, GW, GW + 0.05, Z_SILL, Z_DH - 0.07, SILVER, "FLR")
    E.box(E.db, la + 0.08, lb - 0.08, GW, GW + 0.05, Z_SILL, Z_SILL + 0.18, SILVER, "FTD")
    E.box(E.db, la + 0.08, lb - 0.08, GW, GW + 0.05, Z_DH - 0.15, Z_DH - 0.07, SILVER, "FTD")
for x in (DM - 0.10, DM + 0.07):
    E.box(E.db, x, x + 0.03, GW + 0.05, GW + 0.11, Z_SILL + 0.85, Z_SILL + 1.30, SILVER, "FTDLR")
for z in (7.00, 8.30, 9.60):                                                       # transoms in the glass above
    E.box(E.db, 0.0, E.L, GW, GW + 0.05, z - 0.035, z + 0.035, SILVER, "FTD")
E.box(E.db, 0.0, E.L, GW, GW + 0.05, Z_SOFF - 0.07, Z_SOFF, SILVER, "FD")
E.box(E.db, eu(-14.05) - 0.035, eu(-14.05) + 0.035, GW, GW + 0.05, Z_DH + 0.48, Z_SOFF, SILVER, "FLR")
emit(E.mb, "F_EN_entrance", "FACADE_S")
emit(E.db, "F_EN_detail", DETAIL, collide=False)
sign("SIGN_2", "MILDRED AND JOSEPH STERN BUILDING",
     [E.P(0.06, GW + 0.085, Z_DH + 0.09), E.P(E.L - 0.06, GW + 0.085, Z_DH + 0.09),
      E.P(E.L - 0.06, GW + 0.085, Z_DH + 0.44), E.P(0.06, GW + 0.085, Z_DH + 0.44)], E.N(0, 1, 0), STONE)
# 4607 on the right pedestal's stone cap, the A placard below it
pa, pb = PEDS[1]
pm = (pa + pb) / 2
sign("SIGN_3", "4607", [W3(pm - 0.25, -0.025, Z_PED - 0.25), W3(pm + 0.25, -0.025, Z_PED - 0.25),
                        W3(pm + 0.25, -0.025, Z_PED - 0.05), W3(pm - 0.25, -0.025, Z_PED - 0.05)], OUT, STONE)
_zA = round(ter(pm, -0.5), 2) + 1.20
sign("SIGN_4", "A", [W3(pm - 0.14, -0.006, _zA), W3(pm + 0.14, -0.006, _zA), W3(pm + 0.14, -0.006, _zA + 0.36),
                     W3(pm - 0.14, -0.006, _zA + 0.36)], OUT, WHITE)

# --- paving in the recess under the band (on REF_terrain, so no step and no poke-through), and in front of the east bay
PV = MB()
zt = lambda u, v: ter(u, v) + 0.02     # follows REF_terrain (rises ~7 % into the recess), never under it
pts = [(u, cv(u) + 0.01) for u in CURVE_U] + [(U_PYL, V_ENT + 0.01)]
for (u0, b0), (u1, b1) in zip(pts, pts[1:]):
    if u1 - u0 > 1.0:     # entrance stretch: split so the slab follows the walk's fall
        mids = [u0 + (u1 - u0) * k / 3 for k in range(4)]
        for a, b in zip(mids, mids[1:]):
            gprism(PV, [(a, -0.10), (b, -0.10), (b, b1), (a, b1)], Z_BASE, zt, STONE)
    else:
        gprism(PV, [(u0, -0.10), (u1, -0.10), (u1, b1), (u0, b0)], Z_BASE, zt, STONE)
gprism(PV, [(EB0, 0.30), (EB1, 0.30), (EB1, V_EB - 0.07), (EB0, V_EB - 0.07)], Z_BASE, zt, STONE)
emit(PV, "F_S_paving", "FACADE_S")

# ================================================================== SOUTH: east bay (white tube fins, glazing strips)
EBW = Wall("EB", (EB0, V_EB), (EB1, V_EB), "S")
ebu = lambda u: u - EB0
_zg = lambda u: ter(u, 0.5)
Z_EBL = round(min(_zg(u) for u in (EB0 + 0.2, (EB0 + EB1) / 2, EB1 - 0.2)), 3)
EBW.rect_w(EBW.mb, 0.0, EBW.L, Z_BASE, Z_PED, 0.08, WHITE)                          # white metal panels
EBW.rect_w(EBW.mb, 0.0, EBW.L, Z_PED, Z_EBG1, 0.08, GLASS)                          # six glazing strips
EBW.box(EBW.mb, 0.0, EBW.L, 0.0, 0.40, Z_EBG1, roof_f(-10.5, 0.6) + 0.12, WHITE, "FTD")   # white head cap
EBW.box(EBW.db, 0.0, EBW.L, 0.08, 0.12, Z_PED - 0.05, Z_PED + 0.05, WHITE, "FTD")  # panel / glass line
for z in (7.65, 11.75):                                                            # floor-line transoms
    EBW.box(EBW.db, 0.0, EBW.L, 0.08, 0.12, z - 0.03, z + 0.03, WHITE, "FTD")
for u in THIN:
    EBW.vtube(EBW.db, ebu(u), 0.14, 0.05, Z_PED, Z_EBG1, WHITE, n=8, top=False)
for u in TUBES:
    EBW.vtube(EBW.mb, ebu(u), 0.25, 0.175, Z_BASE, Z_FIN - 0.005, WHITE, n=12, top=True)   # cap under the wedge top
    EBW.box(EBW.db, ebu(u) - 0.012, ebu(u) + 0.012, 0.08, 0.10, Z_EBL, Z_PED, METAL, "F")   # panel joint
# service door in the east panel (NO ACCESS plaque), the B on the west panel
SDA, SDB = ebu(-9.72), ebu(-8.92)
frame(EBW, SDA, SDB, Z_EBL, Z_EBL + 2.20, m=METAL, fw=0.03, d=0.01, w=0.08)
EBW.box(EBW.db, SDB - 0.14, SDB - 0.11, 0.09, 0.14, Z_EBL + 0.95, Z_EBL + 1.10, SILVER, "FTDLR")
emit(EBW.mb, "F_EB_skin", "FACADE_S")
emit(EBW.db, "F_EB_detail", DETAIL, collide=False)
_q = lambda a, b, z0, z1: [EBW.P(a, 0.085, z0), EBW.P(b, 0.085, z0), EBW.P(b, 0.085, z1), EBW.P(a, 0.085, z1)]
sign("SIGN_5", "B", _q(ebu(-12.05), ebu(-11.75), Z_EBL + 1.20, Z_EBL + 1.55), EBW.N(0, 1, 0), WHITE)
sign("SIGN_6", "NO ACCESS", _q(ebu(-9.45), ebu(-9.15), Z_EBL + 1.30, Z_EBL + 1.52), EBW.N(0, 1, 0), WHITE)
# small lamp and red fire-alarm bell on the pylon's west face by the door (photo)
PY = MB()
gbox(PY, U_PYL - 0.12, U_PYL, 1.20, 1.40, Z_DH + 0.30, Z_DH + 0.55, METAL)
gbox(PY, U_PYL - 0.25, U_PYL - 0.12, 1.25, 1.35, Z_DH + 0.42, Z_DH + 0.50, METAL)
emit(PY, "F_S_pylon_lamp", DETAIL, collide=False)

# ================================================================== ROOFS: copings, flashing
RM = MB()
CP = 0.03
_rb = lambda u, v: roof_r(u, v) - 0.10
gbox(RM, -22.64 - 0.0, EAST - 0.01, 26.50 - CP, 26.89 + 0.005, 16.30, 16.36, METAL)          # rear parapet
gbox(RM, -8.45 - CP, EAST - 0.01, STEP + 0.01, 26.50, 16.35, 16.41, METAL)                 # rear block east
gbox(RM, -8.60 - CP, EAST - 0.01, 12.54, STEP - 0.01, 17.60, 17.66, METAL)                 # front block east
gbox(RM, -9.60 - CP, EAST - 0.01, COURT_N + 0.01 - CP, 12.55 + CP, 18.00, 18.06, METAL)    # court north
gbox(RM, WEST_F + 0.01, -13.01, V_UP + 0.01, 0.60 + CP, 17.55, 17.60, METAL)              # front parapet cap
# base flashing at the foot of the 1 m step (front block's north wall on the rear roof)
gprism(RM, rect(WEST_F + 0.2, EAST - 0.45, STEP, STEP + 0.05), lambda u, v: roof_r(u, v) - 0.02,
       lambda u, v: roof_r(u, v) + 0.25, METAL, bottom=False)
emit(RM, "F_Roofs", "ROOFS")

# roof detail: louvres and fan grilles on the units, duct seams
RD = MB()
UNITS = {n: (u0, u1, v0, v1, zt) for n, u0, u1, v0, v1, zt in MS["RTUS"]}
for n in ("M_RTU_F1", "M_RTU_F2", "M_RTU_F3", "M_RTU_R1", "M_RTU_R2", "M_RTU_R3", "M_RTU_R4"):
    u0, u1, v0, v1, ztp = UNITS[n]
    rf = roof_f if v1 <= STEP + 0.01 else roof_r
    zb = rf((u0 + u1) / 2, (v0 + v1) / 2)
    if ztp - zb > 0.55:            # louvre panel on the west side
        RD.face([W3(u0 - 0.012, v0 + 0.12, zb + 0.12), W3(u0 - 0.012, v1 - 0.12, zb + 0.12),
                 W3(u0 - 0.012, v1 - 0.12, ztp - 0.12), W3(u0 - 0.012, v0 + 0.12, ztp - 0.12)], gvec(-1, 0), METAL)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.28
    vcyl(RD, fu, fv, rr, ztp, ztp + 0.05, ROOFM, n=10)                              # fan grille
du0, du1, dv0, dv1, dzt = UNITS["M_Duct_R"]
k = 1
while du0 + 1.2 * k < du1 - 0.2:
    x = du0 + 1.2 * k
    gbox(RD, x - 0.03, x + 0.03, dv0 - 0.02, dv1 + 0.02, roof_r(x, dv0) - 0.05, dzt + 0.02, METAL)
    k += 1
emit(RD, "F_Roof_detail", "ROOF_DETAIL", collide=False)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(top):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3m = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
worst = r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
print("WORST", json.dumps(worst[:8] if worst else None))
bpy.ops.wm.save_mainfile()
