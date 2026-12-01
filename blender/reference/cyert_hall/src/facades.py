"""Cyert Hall facades + roofs (PASS 2). Re-runnable; background Blender:

    blender -b blender/cyert_hall.blend --python blender/reference/cyert_hall/src/facades.py

1. Re-runs src/massing.py (without its save) so every run starts from the pristine lidar massing.
2. Rounds the exposed convex vertical corners of the glass volumes (R 0.8 m, grey metal corner columns, as in
   Street View) by rebuilding those massing meshes in place (same names, same base/top, same `ground`).
3. Builds the curtain wall over the lidar-true wall planes: grey mullion grid (1.5 m bays x 1.025 m rows, 4 rows
   per 4.1 m floor), spandrel-glass rows at the floor slabs, the opaque top band under the eave, and a brown
   brick base / plinth at grade (12.3 on the west wing, which carries the service level).
4. The bullnose eave: a quarter-round grey metal roll over every exposed roof edge (low ring R 0.85 -> 21.63,
   lidar rim 21.0-21.7; main core R 0.6 -> 25.1 = lidar parapet; east strip R 0.55 -> 21.0).
5. NE entrance (storefront under the canopy, CYERT HALL lettering on the canopy fascia = SIGN_1), west
   service doors (roll-up door + man door), SW louvred enclosure slats, rooftop glazing / fan rings / louvres.

Pass 4 (fixes after review, see REVIEW.md): the entry landing under the canopy is at ENTRY_Z 13.0 and the
1 m DEM's smear of the east walk into the recess is overridden by the terrain patch ENTRY_PATCH (the integrate
step writes it to data/terrain_patches.json; grade() already uses it), the one-cell terrain step to the east
walk is hidden in a solid retaining wall, eaves are one span per straight edge, HVAC curb/pads on the main roof.

Frame and plan numbers as massing.py: G frame, u along TH = -15.06 deg, v toward Forbes; z = NAVD88 - 272.
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/cyert_hall/src"

# ------------------------------------------------------------------ 1. pristine massing
_ms = (SRC / "massing.py").read_text().replace("bpy.ops.wm.save_mainfile()", "")
NS = {"__name__": "__cy_massing__"}
exec(compile(_ms, str(SRC / "massing.py"), "exec"), NS)
W, pip, TH = NS["W"], NS["pip"], NS["TH"]
DZ, NX, NY, X0, Y0, CELL = NS["DZ"], NS["NX"], NS["NY"], NS["X0"], NS["Y0"], NS["CELL"]
TOP = "CYERT_HALL"
MASS = bpy.data.collections["CYERT_HALL_MASSING"]


def dem(x, y):
    """Bilinear DEM (bare earth) at world x, y."""
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i, j = max(0, min(NX - 2, int(math.floor(fx)))), max(0, min(NY - 2, int(math.floor(fy))))
    a, b = fx - i, fy - j
    z = lambda ii, jj: DZ[jj * NX + ii]
    return (z(i, j) * (1 - a) * (1 - b) + z(i + 1, j) * a * (1 - b) + z(i, j + 1) * (1 - a) * b
            + z(i + 1, j + 1) * a * b)


def demG(u, v):
    return dem(*W(u, v))


# NE entry landing (Street View 4921 Forbes, Nov 2024: ~6 steps + a ramp up ~1 m from the sidewalk to a landing
# under the canopy). The 1 m DEM smears the 16.4 east walk into the recess, so the sim terrain needs a 'set'
# patch here (G rects below; the part under the east strip / bay 5 keeps the grid nodes next to the storefront
# and bay 5 at the landing). The one-cell step up to the east walk is hidden in the retaining wall RW_*.
ENTRY_Z = 13.0
ENTRY_PATCH_G = [(167.8, -26.0), (173.9, -26.0), (173.9, -24.8), (175.2, -24.8), (175.2, -19.8), (167.8, -19.8)]
RW_U0, RW_U1, RW_V0, RW_V1, RW_Z0, RW_TOP = 174.0, 176.6, -25.8, -18.8, 12.5, 16.5


def grade(u, v):
    """Design grade: the DEM, except on the entry landing (the patched terrain)."""
    return ENTRY_Z if pip(u, v, ENTRY_PATCH_G) else demG(u, v)


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    return m


mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.6)          # dark grey reflective vision glass
mat("MAT_SpandrelGlass", (0.15, 0.16, 0.17), 0.25, 0.4)      # opaque glass at the floor slabs (faint bands)
mat("MAT_MetalPanelDark", (0.30, 0.31, 0.32), 0.45, 0.5)     # grey aluminium: corner columns, eave roll, top band
mat("MAT_MullionGrey", (0.40, 0.41, 0.42), 0.4, 0.6)         # grey anodised mullions / transoms
mat("MAT_BrickBrown", (0.30, 0.245, 0.215), 0.9)             # brown brick base (west wing, plinths)
mat("MAT_Concrete", (0.60, 0.58, 0.55), 0.85)
mat("MAT_RollDoor", (0.70, 0.71, 0.70), 0.5, 0.3)            # white-grey roll-up service door
mat("MAT_DoorMetal", (0.30, 0.29, 0.30), 0.5, 0.3)
mat("MAT_GlassEntry", (0.06, 0.07, 0.08), 0.05, 0.3)         # storefront glass in the shaded entry recess
mat("MAT_SignDark", (0.07, 0.07, 0.08), 0.5, 0.2)            # dark fascia carrying the CYERT HALL letters
mat("MAT_SkylightGlass", (0.78, 0.82, 0.85), 0.08, 0.0)      # light skylight glazing (reads near-white from above)
for n in ("MAT_RoofMembrane", "MAT_MetalPanel", "MAT_MetalLouvre"):
    assert n in bpy.data.materials, n
MATS = bpy.data.materials


# ------------------------------------------------------------------ collections
def sub(name, detail=False):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[TOP].children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if detail:
        c["cm_collide"] = 0
    return c


C = {s: sub(f"{TOP}_FACADE_{s}") for s in ("NORTH", "EAST", "SOUTH", "WEST")}
C_ROOF = sub(f"{TOP}_ROOFS")
C_DET = sub(f"{TOP}_MULLION_DETAIL", detail=True)
for me in list(bpy.data.meshes):
    if me.name.startswith("CY_") and me.users == 0:
        bpy.data.meshes.remove(me)


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (local coordinates)."""
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


class MB:
    """Tiny mesh builder in world coordinates, per-face materials."""

    def __init__(s):
        s.v, s.f, s.mi, s.mats = [], [], [], []

    def face(s, pts, m):
        if m not in s.mats:
            s.mats.append(m)
        b = len(s.v)
        s.v += [tuple(p) for p in pts]
        s.f.append(list(range(b, b + len(pts))))
        s.mi.append(s.mats.index(m))

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for m in s.mats:
            me.materials.append(MATS[m])
        for p, i in zip(me.polygons, s.mi):
            p.material_index = i
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bm.to_mesh(me)
        bm.free()
        box_uv(me)
        return me


def emit(name, mb, coll, **props):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh("CY_" + name))
    coll.objects.link(ob)
    for k, v in props.items():
        ob[k] = v
    return ob


def unit_box(name, x0, x1, y0, y1, z0, z1, m, open_bottom=True):
    me = bpy.data.meshes.get(name)
    if me is not None:
        return me
    mb = MB()
    P = lambda x, y, z: (x, y, z)
    mb.face([P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], m)
    mb.face([P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)], m)
    mb.face([P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)], m)
    mb.face([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], m)
    mb.face([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], m)
    if not open_bottom:
        mb.face([P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0)], m)
    return mb.mesh(name)


def place(name, me, coll, origin_uv, z, ang_world, scale=(1, 1, 1), array=None):
    """Object with shared mesh `me`; local x along the wall (world angle ang_world), local -y = outward."""
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    x, y = W(*origin_uv)
    ob.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang_world, 4, "Z") @ Matrix.Diagonal((*scale, 1))
    if array:
        count, off = array
        if count > 1:
            a = ob.modifiers.new("Array", "ARRAY")
            a.count = count
            a.use_relative_offset = False
            a.use_constant_offset = True
            a.constant_offset_displace = off
    return ob


# ------------------------------------------------------------------ volumes (G frame) + exposure
def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


VOL = {"M_Main": (list(NS["MAIN"]), NS["Z_MAIN"])}
for n, r, top in NS["LOW"]:
    VOL[n] = (rect(*r), top)
VOL[NS["ENCL"][0]] = (rect(*NS["ENCL"][1]), NS["ENCL"][2])
GLASS = ["M_Main"] + [n for n, _, _ in NS["LOW"]]

# eave: (wall top z_s where the roll starts, radius)
EAVE = {"M_Main": (24.50, 0.60), "M_EastStrip": (20.45, 0.55), "M_WestWing": (20.85, 0.85)}
for n, _, top in NS["LOW"]:
    EAVE.setdefault(n, (top, 0.85))
RC = 0.8                                     # vertical corner radius (grey metal corner columns)
CAN_U0, CAN_U1, CAN_V0, CAN_V1, CAN_Z0, CAN_Z1 = 169.3, 174.3, -24.8, -19.8, 15.85, 16.35   # NE canopy slab
ROW0, ROW = 8.2, 0.82                        # curtain-wall row lines: 8.2 + k * 0.82 (5 rows per 4.1 m floor; Street View
                                             # counts 10 rows on the NE Forbes bay, 4 under the band on the east strip)
FLOORS = (12.3, 16.4, 20.5)                  # slab lines (spandrel row = the row just below each)
BAY = 1.5                                    # mullion spacing target
EAST_KICK = 16.85                            # east strip: top of the low dark kick strip on the east walk side


def cover_at(u, v, me):
    """Top of the highest other volume containing (u, v), or -inf."""
    best = -1e9
    for n, (ring, top) in VOL.items():
        if n != me and pip(u, v, ring):
            best = max(best, top)
    return best


def ccw(ring):
    a = 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def unit(a):
    l = math.hypot(*a)
    return (a[0] / l, a[1] / l)


def rounded(name):
    """Rounded ring of a glass volume: list of (u, v) and per-edge kind ('flat' / 'arc')."""
    ring, top = VOL[name]
    ring = ccw(ring)
    n = len(ring)
    pts, kinds = [], []
    for i in range(n):
        a, p, b = ring[i - 1], ring[i], ring[(i + 1) % n]
        d1, d2 = unit((p[0] - a[0], p[1] - a[1])), unit((b[0] - p[0], b[1] - p[1]))
        cross = d1[0] * d2[1] - d1[1] * d2[0]
        convex = cross > 1e-6
        if convex:
            o = (p[0] + 0.2 * (d1[0] - d2[0]) + 0, p[1] + 0.2 * (d1[1] - d2[1]))   # diagonal outside point
            exposed = cover_at(o[0], o[1], name) < top - 0.05
        if not (convex and exposed):
            pts.append(p)
            kinds.append("flat")
            continue
        L1 = math.hypot(p[0] - a[0], p[1] - a[1])
        L2 = math.hypot(b[0] - p[0], b[1] - p[1])
        r = min(RC, 0.45 * L1, 0.45 * L2)
        t1 = (p[0] - d1[0] * r, p[1] - d1[1] * r)
        c = (t1[0] - d1[1] * r, t1[1] + d1[0] * r)                  # centre: left of d1 (interior, CCW ring)
        a0 = math.atan2(t1[1] - c[1], t1[0] - c[0])
        seg = 6
        for k in range(seg + 1):
            ang = a0 + (math.pi / 2) * k / seg
            pts.append((c[0] + r * math.cos(ang), c[1] + r * math.sin(ang)))
            kinds.append("arc" if k < seg else "flat")
    return pts, kinds


ROUND = {n: rounded(n) for n in GLASS}


# ------------------------------------------------------------------ 2. rebuild glass massing with rounded corners
Z0 = {}


def rebuild(name):
    ob = bpy.data.objects[name]
    old = ob.data
    z0 = min(v.co.z for v in old.vertices)
    Z0[name] = z0
    top = VOL[name][1]
    pts, kinds = ROUND[name]
    wp = [W(*p) for p in pts]
    mb = MB()
    n = len(wp)
    for i in range(n):
        a, b = wp[i], wp[(i + 1) % n]
        if kinds[i] == "arc":                 # corner column: brick base wraps round it, grey metal above
            pa, pb = pts[i], pts[(i + 1) % n]
            dd = unit((pb[0] - pa[0], pb[1] - pa[1]))
            mu, mv = (pa[0] + pb[0]) / 2 + dd[1], (pa[1] + pb[1]) / 2 - dd[0]
            zbase = 12.3 if name == "M_WestWing" else grade(mu, mv) + 0.4
            zbase = min(max(zbase, z0), top)
            mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], zbase), (a[0], a[1], zbase)], "MAT_BrickBrown")
            mb.face([(a[0], a[1], zbase), (b[0], b[1], zbase), (b[0], b[1], top), (a[0], a[1], top)],
                    "MAT_MetalPanelDark")
        else:
            mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], top), (a[0], a[1], top)], "MAT_GlassDark")
    mb.face([(x, y, top) for x, y in wp], "MAT_RoofMembrane")
    mb.face([(x, y, z0) for x, y in wp[::-1]], "MAT_GlassDark")
    me = mb.mesh(name + "_r")
    ob.data = me
    bpy.data.meshes.remove(old)
    me.name = name


for n in GLASS:
    rebuild(n)
for o in MASS.objects:
    if o.data.uv_layers.__len__() == 0:
        box_uv(o.data)


# ------------------------------------------------------------------ 3. curtain wall runs
def side_of(nrm):
    nx, ny = W(*nrm)
    b = math.degrees(math.atan2(nx, ny)) % 360
    return "NORTH" if b < 45 or b >= 315 else "EAST" if b < 135 else "SOUTH" if b < 225 else "WEST"


def wall_runs(name):
    pts, kinds = ROUND[name]
    top = VOL[name][1]
    n = len(pts)
    runs = []
    for i in range(n):
        if kinds[i] != "flat":
            continue
        P, Q = pts[i], pts[(i + 1) % n]
        L = math.hypot(Q[0] - P[0], Q[1] - P[1])
        if L < 0.3:
            continue
        d = ((Q[0] - P[0]) / L, (Q[1] - P[1]) / L)
        nrm = (d[1], -d[0])                                       # outward (right of a CCW ring)
        m = max(1, int(math.ceil(L / 0.25)))
        cur = None
        for k in range(m):
            t = (k + 0.5) * L / m
            s = (P[0] + d[0] * t, P[1] + d[1] * t)
            cv = round(cover_at(s[0] + nrm[0] * 0.15, s[1] + nrm[1] * 0.15, name), 2)
            g = grade(s[0] + nrm[0] * 1.0, s[1] + nrm[1] * 1.0)
            if cur and cur["cover"] == cv:
                cur["t1"] = (k + 1) * L / m
                cur["g"].append(g)
            else:
                cur = dict(vol=name, P=P, d=d, n=nrm, t0=k * L / m, t1=(k + 1) * L / m, cover=cv, g=[g], edge=i)
                runs.append(cur)
    return [r for r in runs if r["cover"] < top - 0.1 and r["t1"] - r["t0"] > 0.2]


MV = unit_box("CY_MulV", -0.035, 0.035, -0.10, 0.0, 0.0, 1.0, "MAT_MullionGrey")    # local -y = outward
MH = unit_box("CY_MulH", 0.0, 1.0, -0.08, 0.0, -0.03, 0.03, "MAT_MullionGrey")
LOG = {}


def rowlines(z0, z1):
    k0 = math.ceil((z0 - ROW0) / ROW - 1e-6)
    out = []
    z = ROW0 + k0 * ROW
    while z <= z1 + 1e-6:
        out.append(round(z, 3))
        z += ROW
    return out


def snap_up(z):
    return ROW0 + math.ceil((z - ROW0) / ROW - 1e-6) * ROW


def build_run(r, idx):
    name, top = r["vol"], VOL[r["vol"]][1]
    zs, R = EAVE[name]
    P, d, nrm = r["P"], r["d"], r["n"]
    t0, t1 = r["t0"], r["t1"]
    L = t1 - t0
    side = side_of(nrm)
    coll = C[side]
    gmin, gmax = min(r["g"]), max(r["g"])
    cover = r["cover"]
    # base / plinth: brown brick to max grade + 0.4 (the west wing carries the 4 m service base to 12.3)
    base_top = gmax + 0.4
    base_mat = "MAT_BrickBrown"
    if name == "M_WestWing":
        base_top = max(base_top, 12.3)
    if name == "M_EastStrip" and side != "NORTH":          # east walk: glass down to a low dark kick strip (2017 pano)
        base_top, base_mat = EAST_KICK, "MAT_MetalPanelDark"
    zb = max(cover, base_top)
    band_bot = max(z for z in rowlines(ROW0, zs - 0.7))
    U = lambda t, w: (P[0] + d[0] * t + nrm[0] * w, P[1] + d[1] * t + nrm[1] * w)
    X = lambda t, w, z: (*W(*U(t, w)), z)
    tag = f"{name[2:]}_{idx}"
    # base
    if name == "M_EastStrip" and side == "NORTH":          # NE entry under the canopy: storefront, no base
        cover = max(cover, CAN_Z1)
        zb = cover
    if base_top > cover + 0.05:
        zbot = max(cover, Z0.get(name, gmin - 0.6))          # down to the volume bottom: no glass sliver under the base
        mb = MB()
        w = 0.06
        mb.face([X(t0, w, zbot), X(t1, w, zbot), X(t1, w, base_top), X(t0, w, base_top)], base_mat)
        mb.face([X(t0, 0, base_top), X(t0, w, base_top), X(t1, w, base_top), X(t1, 0, base_top)], base_mat)
        mb.face([X(t0, 0, zbot), X(t0, w, zbot), X(t0, w, base_top), X(t0, 0, base_top)], base_mat)
        mb.face([X(t1, w, zbot), X(t1, 0, zbot), X(t1, 0, base_top), X(t1, w, base_top)], base_mat)
        emit(f"F_Base_{tag}", mb, coll)
    if zb >= zs - 0.3:
        return
    # bands: spandrel rows at the slabs + the opaque top band under the eave
    north = side == "NORTH"
    mb = MB()
    w = 0.012
    bb = max(band_bot, zb)
    mb.face([X(t0, w, bb), X(t1, w, bb), X(t1, w, zs), X(t0, w, zs)],
            "MAT_SpandrelGlass" if north else "MAT_MetalPanelDark")
    for F in FLOORS:
        a, b = F - ROW, F
        if a >= zb - 1e-3 and b <= band_bot + 1e-3:
            mb.face([X(t0, w, a), X(t1, w, a), X(t1, w, b), X(t0, w, b)], "MAT_SpandrelGlass")
    emit(f"F_Bands_{tag}", mb, coll)
    # mullions (shared meshes + arrays), in the detail collection (no collision)
    ang = math.atan2(W(*d)[1], W(*d)[0])                            # world angle of the wall direction (local -y = outward)
    nseg = max(1, round(L / BAY))
    zt_v = zs if north else band_bot
    if zt_v - zb > 0.2:
        place(f"F_MulV_{tag}", MV, C_DET, U(t0, 0), zb, ang, (1, 1, zt_v - zb), (nseg + 1, (L / nseg, 0, 0)))
    rows = rowlines(zb + 0.3, band_bot)
    if name == "M_EastStrip" and side != "NORTH":          # 4 equal rows between the kick strip and the band (2017 pano)
        rows = [round(zb + (band_bot - zb) * k / 4, 3) for k in range(1, 5)]
    if rows:
        place(f"F_MulH_{tag}", MH, C_DET, U(t0, 0), rows[0], ang, (L, 1, 1), (len(rows), (0, 0, ROW)))
    if base_top > cover + 0.05:                                     # sill transom on the base
        place(f"F_MulS_{tag}", MH, C_DET, U(t0, 0), zb + 0.03, ang, (L, 1, 1))
    LOG.setdefault(side, []).append((name, round(L, 1), round(zb, 2), nseg, len(rows)))


for n in GLASS:
    for i, r in enumerate(wall_runs(n)):
        build_run(r, i)


# ------------------------------------------------------------------ 4. bullnose eaves
def eave(name):
    pts, kinds = ROUND[name]
    top = VOL[name][1]
    zs, R = EAVE[name]
    e = 0.03
    n = len(pts)
    # subdivide flat edges so partial exposure is resolved to 0.25 m
    sp, corner = [], []
    for i in range(n):
        P, Q = pts[i], pts[(i + 1) % n]
        L = math.hypot(Q[0] - P[0], Q[1] - P[1])
        m = max(1, int(math.ceil(L / 0.25))) if kinds[i] == "flat" else 1
        for k in range(m):
            sp.append((P[0] + (Q[0] - P[0]) * k / m, P[1] + (Q[1] - P[1]) * k / m))
            corner.append(k == 0)                          # a ring vertex (kept); the rest only resolve exposure
    N = len(sp)
    seg_exp = []
    for i in range(N):
        P, Q = sp[i], sp[(i + 1) % N]
        dd = unit((Q[0] - P[0], Q[1] - P[1]))
        mid = ((P[0] + Q[0]) / 2 + dd[1] * 0.15, (P[1] + Q[1]) / 2 - dd[0] * 0.15)
        seg_exp.append(cover_at(*mid, name) < top - 0.05)
    if not any(seg_exp):
        return
    # runs of exposed segments
    if all(seg_exp):
        runs = [(list(range(N)) + [0], True)]
    else:
        start = next(i for i in range(N) if not seg_exp[i - 1] and seg_exp[i])
        runs, cur = [], None
        for k in range(N):
            i = (start + k) % N
            if seg_exp[i]:
                if cur is None:
                    cur = [i]
                cur.append((i + 1) % N)
            elif cur is not None:
                runs.append((cur, False))
                cur = None
        if cur is not None:
            runs.append((cur, False))
    K = 6
    prof = [(e - R * (1 - math.cos(math.pi / 2 * k / K)), zs + R * math.sin(math.pi / 2 * k / K)) for k in range(K + 1)]
    zin = max(top, zs) - 0.05
    prof.append((e - R, zin))
    mb = MB()
    for idxs, closed in runs:
        # merge collinear 0.25 m pieces: keep ring vertices and the run ends (where the exposure changes)
        idxs = [i for j, i in enumerate(idxs) if j == 0 or j == len(idxs) - 1 or corner[i]]
        P = [sp[i] for i in idxs]
        m = len(P)
        nr = []
        for j in range(m):
            if closed and j == m - 1:
                nr.append(nr[0])
                continue
            ns = []
            if j > 0 or closed:
                a = P[j - 1] if j > 0 else P[m - 2]
                dd = unit((P[j][0] - a[0], P[j][1] - a[1]))
                ns.append((dd[1], -dd[0]))
            if j < m - 1:
                dd = unit((P[j + 1][0] - P[j][0], P[j + 1][1] - P[j][1]))
                ns.append((dd[1], -dd[0]))
            nn = unit((sum(x[0] for x in ns), sum(x[1] for x in ns)))
            c = max(0.5, nn[0] * ns[0][0] + nn[1] * ns[0][1])
            nr.append((nn[0] / c, nn[1] / c))
        rows = [[(*W(P[j][0] + nr[j][0] * o, P[j][1] + nr[j][1] * o), z) for (o, z) in prof] for j in range(m)]
        for j in range(m - 1):
            for k in range(len(prof) - 1):
                mb.face([rows[j][k], rows[j + 1][k], rows[j + 1][k + 1], rows[j][k + 1]], "MAT_MetalPanelDark")
        if not closed:
            outer_foot = (prof[0][0], zin)
            for j, flip in ((0, True), (m - 1, False)):
                ring = rows[j] + [(*W(P[j][0] + nr[j][0] * outer_foot[0], P[j][1] + nr[j][1] * outer_foot[0]), zin)]
                mb.face(ring[::-1] if flip else ring, "MAT_MetalPanelDark")
    emit(f"R_Eave_{name[2:]}", mb, C_ROOF)


for n in GLASS:
    eave(n)


# ------------------------------------------------------------------ 5a. NE entrance (east strip north face, under the canopy)
def boxG(mb, u0, u1, v0, v1, z0, z1, m, sides="NSEWT"):
    c = lambda u, v, z: (*W(u, v), z)
    if "S" in sides:
        mb.face([c(u0, v0, z0), c(u1, v0, z0), c(u1, v0, z1), c(u0, v0, z1)], m)
    if "N" in sides:
        mb.face([c(u1, v1, z0), c(u0, v1, z0), c(u0, v1, z1), c(u1, v1, z1)], m)
    if "W" in sides:
        mb.face([c(u0, v1, z0), c(u0, v0, z0), c(u0, v0, z1), c(u0, v1, z1)], m)
    if "E" in sides:
        mb.face([c(u1, v0, z0), c(u1, v1, z0), c(u1, v1, z1), c(u1, v0, z1)], m)
    if "T" in sides:
        mb.face([c(u0, v0, z1), c(u1, v0, z1), c(u1, v1, z1), c(u0, v1, z1)], m)
    if "B" in sides:
        mb.face([c(u0, v1, z0), c(u1, v1, z0), c(u1, v0, z0), c(u0, v0, z0)], m)


mb = MB()                                                # storefront from the landing (ENTRY_Z, patched terrain) to the soffit
VE = CAN_V0 + 0.03                                       # storefront plane just proud of the east strip face
c = lambda u, v, z: (*W(u, v), z)
mb.face([c(172.8, VE, ENTRY_Z), c(169.9, VE, ENTRY_Z), c(169.9, VE, CAN_Z0), c(172.8, VE, CAN_Z0)], "MAT_GlassEntry")
emit("F_EntryGlass", mb, C["NORTH"])
mb = MB()
for u in (169.9, 170.87, 171.83, 172.8):           # storefront mullions + door transom
    boxG(mb, u - 0.04, u + 0.04, VE, VE + 0.08, ENTRY_Z, CAN_Z0, "MAT_MullionGrey", "NEW")
boxG(mb, 169.9, 172.8, VE, VE + 0.08, ENTRY_Z + 2.4, ENTRY_Z + 2.48, "MAT_MullionGrey", "NTB")
emit("F_EntryFrame", mb, C_DET)
mb = MB()                                                # canopy: dark fascia band (north + under-edge)
boxG(mb, CAN_U0, RW_U0, CAN_V0, CAN_V1 + 0.02, CAN_Z0 - 0.05, CAN_Z1 + 0.05, "MAT_SignDark", "NB")
emit("F_EntryCanopy", mb, C["NORTH"])
# Warner-side retaining wall (Street View: full-height board-formed concrete wall beside the landing). Solid and
# 2.6 m thick so the one-cell terrain step from the 13.0 landing to the 16.4 east walk stays inside it; its top is
# a coping 0.1 m over the walk, and it runs 1 m past the canopy toward Forbes.
mb = MB()
boxG(mb, RW_U0, RW_U1, RW_V0, RW_V1, RW_Z0, RW_TOP, "MAT_Concrete", "NSEWT")
emit("F_EntryRetainingWall", mb, C["EAST"])
mb = MB()
mb.face([c(173.3, CAN_V1 + 0.04, 15.92), c(170.3, CAN_V1 + 0.04, 15.92), c(170.3, CAN_V1 + 0.04, 16.33),
         c(173.3, CAN_V1 + 0.04, 16.33)], "MAT_MetalPanel")
sign = emit("SIGN_1", mb, C["NORTH"], text="CYERT HALL", cm_collide=0)

# ------------------------------------------------------------------ 5b. west service doors (west wing west face, u 113.3)
UW = 113.3 - 0.08
g_door = round(demG(112.5, -39.0), 2)
mb = MB()
cw = lambda v, z: (*W(UW, v), z)
mb.face([cw(-36.95, g_door), cw(-41.25, g_door), cw(-41.25, g_door + 3.7), cw(-36.95, g_door + 3.7)], "MAT_RollDoor")
mb.face([cw(-35.55, g_door), cw(-36.55, g_door), cw(-36.55, g_door + 2.2), cw(-35.55, g_door + 2.2)], "MAT_DoorMetal")
emit("F_ServiceDoors", mb, C["WEST"])

# ------------------------------------------------------------------ 5c. SW louvred enclosure slats
enc = NS["ENCL"][1]
eo = bpy.data.objects["M_SWEnclosure"]
ez0 = round(demG(116.0, -55.0), 2)
SL = unit_box("CY_Slat", 0.0, 1.0, -0.06, 0.0, 0.0, 0.05, "MAT_MetalLouvre")
nsl = int((13.15 - (ez0 + 0.15)) / 0.15)
angW = math.radians(TH)
for nm, origin, ang, L in (("S", (enc[0], enc[2]), angW, enc[1] - enc[0]),
                           ("W", (enc[0], enc[3]), angW - math.pi / 2, enc[3] - enc[2])):
    place(f"F_EnclSlats_{nm}", SL, C_DET, origin, ez0 + 0.15, ang, (L, 1, 1), (nsl, (0, 0, 0.15)))

# ------------------------------------------------------------------ 5d. rooftop
ZM = NS["Z_MAIN"]
mb = MB()                                                # skylight monitors: glazed sides + top (light glass)
for nm, (u0, u1, v0, v1), zb, zt, _ in NS["ROOFTOP"]:
    if "Skylight" not in nm:
        continue
    e = 0.04                                             # glazing 4 cm proud of the monitor, ribs 12 cm (no coplanar pairs)
    boxG(mb, u0 - e, u1 + e, v0 - e, v1 + e, ZM + 0.35, zt - 0.12, "MAT_SkylightGlass", "NSEW")
    boxG(mb, u0 + 0.1, u1 - 0.1, v0 + 0.1, v1 - 0.1, zt, zt + 0.02, "MAT_SkylightGlass", "T")
emit("R_SkylightGlazing", mb, C_ROOF)
mb = MB()                                                # monitor ribs (every 1.2 m on the long sides)
for nm, (u0, u1, v0, v1), zb, zt, _ in NS["ROOFTOP"]:
    if "Skylight" not in nm:
        continue
    k = round((v1 - v0) / 1.2)
    for j in range(k + 1):
        v = v0 + (v1 - v0) * j / k
        boxG(mb, u0 - 0.12, u0, v - 0.03, v + 0.03, ZM + 0.35, zt, "MAT_MullionGrey", "WNST")
        boxG(mb, u1, u1 + 0.12, v - 0.03, v + 0.03, ZM + 0.35, zt, "MAT_MullionGrey", "ENST")
emit("R_SkylightRibs", mb, C_DET)
mb = MB()                                                # louvres on the roof boxes / east monitor, doors on the boxes
for nm, (u0, u1, v0, v1), zb, zt, _ in NS["ROOFTOP"]:
    if nm.startswith("M_RoofBox"):
        boxG(mb, u0 + 0.6, u1 - 0.6, v0 - 0.03, v0, zt - 1.4, zt - 0.4, "MAT_MetalLouvre", "S")
        boxG(mb, u0 + 1.6, u0 + 2.5, v1, v1 + 0.03, ZM + 0.05, ZM + 2.15, "MAT_DoorMetal", "N")
    if nm == "M_EastMonitor":
        boxG(mb, u0 - 0.03, u0, v0 + 0.5, v1 - 0.5, zb + 0.6, zt - 0.3, "MAT_MetalLouvre", "W")
        boxG(mb, u1, u1 + 0.03, v0 + 0.5, v1 - 0.5, zb + 0.6, zt - 0.3, "MAT_MetalLouvre", "E")
emit("R_RoofLouvres", mb, C_ROOF)
for _m in [m for m in bpy.data.meshes if m.name.startswith("CY_Fan")]:
    bpy.data.meshes.remove(_m)
FAN = None
if FAN is None:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.5, radius2=0.5, depth=0.08)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.04))
    FAN = bpy.data.meshes.new("CY_Fan")
    bm.to_mesh(FAN)
    bm.free()
    FAN.materials.append(MATS["MAT_MetalPanel"])
    box_uv(FAN)
for j, u in enumerate((155.0, 156.25, 157.5, 158.7)):  # 4 exhaust fan rings on the HVAC unit (top-down imagery; lidar max 28.0)
    place(f"R_Fan_{j}", FAN, C_ROOF, (u, -54.8), 27.95, 0.0)

# ------------------------------------------------------------------ stats + save
deps = bpy.context.evaluated_depsgraph_get()
tot = 0
for o in bpy.data.collections[TOP].all_objects:
    if o.type == "MESH" and not o.hide_render:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        tot += len(me.loop_triangles)
        ev.to_mesh_clear()
# ------------------------------------------------------------------ 5e. HVAC curb / pads (lidar 25.1-25.7 round M_HVAC)
mb = MB()
boxG(mb, 157.8, 162.5, -57.2, -55.8, ZM - 0.05, 25.60, "MAT_MetalPanel", "NSEWT")       # duct curb / box south-east of the unit (DSM 25.55-25.67)
boxG(mb, 159.3, 161.5, -55.8, -52.4, ZM - 0.05, 25.35, "MAT_Concrete", "NSEWT")         # equipment pad east of the unit (DSM 25.27-25.39)
boxG(mb, 153.0, 154.3, -56.5, -53.3, ZM - 0.05, 25.20, "MAT_Concrete", "NSEWT")         # pad west of the unit (DSM 25.1-25.23)
emit("R_HVACCurbPads", mb, C_ROOF)

# ------------------------------------------------------------------ UVs on every mesh (box projection, 1 unit = 1 m)
for o in bpy.data.collections[TOP].all_objects:
    if o.type == "MESH" and not o.data.uv_layers:
        box_uv(o.data)
print("ENTRY_PATCH world polygon", [[round(c, 2) for c in W(u, v)] for u, v in ENTRY_PATCH_G])
print("FACADES entry_z", ENTRY_Z, "door_z", g_door, "encl_z", ez0)
for s, L in LOG.items():
    print("FACADES", s, len(L), L)
print("FACADES total tris", tot, "objects", len(bpy.data.collections[TOP].all_objects))
bpy.ops.wm.save_mainfile()
