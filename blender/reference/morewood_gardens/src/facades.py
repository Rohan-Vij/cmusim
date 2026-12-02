"""Morewood Gardens PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/morewood_gardens.blend \
        --python blender/reference/morewood_gardens/src/facades.py

Rebuilds MOREWOOD_GARDENS > MOREWOOD_GARDENS_FACADE_{S,N,W,E}, _ROOFS and _WINDOW_DETAIL and saves the .blend. It never
edits MOREWOOD_GARDENS_MASSING: the plan rings and levels are read from massing.py's constant block (exec'd below),
so a massing fix carries over on a re-run.

How the walls are found: every edge of every massing ring is sampled every 0.5 m, 0.3 m outside the wall. Where that
point falls inside another volume, the wall is covered up to that volume's top; consecutive samples with the same
cover form one exposed run. Each run gets a brick/stone skin 0.18 m proud of the massing with real recessed openings
(glass 0.14 m back), limestone sills, water table and cornice, so walls hidden by a neighbour are never detailed.

Street-level evidence (Google Street View, viewed only, never saved; NOTES.md "Facades"):
  - Morewood Ave pano at the SE wing's east end (Apr 2023) and the courtyard pano (Oct 2024): Tudor-Gothic.
    Grey squared-rubble STONE ground storey under a limestone water table, red-brown brick above, white sash windows
    (singles and pairs) with limestone sills; on each wing's Morewood Ave end a steep brick front gable (limestone
    coping, limestone diamond) over a stack of limestone-framed paired windows, and a half-timbered top storey
    (dark timbers on cream infill) on the rest of the end.
  - Ground storey + 5 brick storeys to the 32.3 eave on the wings (floor 13.3 at the courtyard grade, 3.15 m storeys);
    the main slab has 7 storeys to its 35.85 roof plus a lower-ground storey where grade drops to 10.6 (W/S/N).
  - Wing roofs: steep slate with small gabled dormers at the eave (SE oblique, Apr 2023).
  - Main slab, parking-lot pano: brick to the top, paired + single windows, crenellated parapet, the tall west stack.
    The box truck at its base (massing NOTES uncertainty 1) is a parked vehicle: not modelled.
  - Front door: a low glazed vestibule with a white fascia west of the link (massing M_EntrancePavilion).
Resumed pass (2026-12-01, after a reboot), re-surveyed: Google 3D obliques (headings 45 / 270) and Street View
  Morewood Ave Apr 2023, parking lot Nov 2017 + Sep 2023 (entrance, service yard), north drive Sep 2023:
  - Main slab west (parking-lot) faces are brick down to grade (no rubble base) with limestone courses at 16.1, at the
    5th floor line and over the top storey; the north faces of the slab and N wing do have a 2-storey rubble base.
  - The west-facade lidar object is a rust-red roll-off trash compactor in the service yard by the west stack, with
    dumpsters, a steel door and a double service door (seen 2017, 2023 and in the 2026 3D imagery): a prop, not hero.
  - The glazed pavilion is a lounge (cream frames, 2 tiers, louvred sunshade), no door. The entrance (Cyert Center
    plaque) is the double door in the brick porch south of it, under a white steel canopy (lidar 13.5-14.1 at u 136).
  - The NW podium block (16.4) is a cream vertical-louvre mechanical enclosure.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/morewood_gardens"
PARENT = "MOREWOOD_GARDENS"

# ------------------------------------------------------------------ massing numbers (single source: massing.py)
_src = (HERE / "src/massing.py").read_text()
NS = {"math": math}
exec(_src[_src.index("\nTH = -24.3\n"):_src.index("\nMATS = {")], NS)
W, rectG = NS["W"], NS["rectG"]
C_, S_ = NS["C_"], NS["S_"]


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_dem = json.load(open(HERE / "ref.json"))["dem"]


def gz(x, y):
    i = min(max(int(round((x - _dem["x0"]) / _dem["cell"])), 0), _dem["nx"] - 1)
    j = min(max(int(round((y - _dem["y0"]) / _dem["cell"])), 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ levels
F = [13.30 + 3.15 * k for k in range(7)]      # floors: ground 13.30 (courtyard grade) ... 32.20
LG = 10.15                                     # lower-ground floor where grade drops to ~10.6 (W, S, N of the slab)
SILL, HEAD = 0.85, 2.45                        # window sill / head above floor
Z_WT_HI, Z_WT_LO = 16.10, 13.00                # limestone water table over the stone base (high / low-grade faces)
Z_EAVE = NS["Z_EAVE"]
Z_PARA = NS["Z_MAIN_PARAPET"]                  # crenel level of the main parapet
Z_MERLON = NS["Z_MERLON"]
PARA_T = NS["PARAPET_T"]
SK = 0.18                                      # skin depth proud of the massing
WG = 0.04                                      # glass plane (0.14 m reveal)
PITCH = 2.7                                    # pair / single window rhythm
BAND_IN = 0.015                                # bands stop 1.5 cm short of the skin corners (no coplanar slivers)
LOUVRE = ("M_Podium_NW", "M_Podium_RoofUnit")  # cream vertical-louvre mechanical enclosures

# ------------------------------------------------------------------ materials (shared hero vocabulary)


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


BRICK, LIME, SLATE, MEMB, METAL = "MAT_Brick", "MAT_Limestone", "MAT_Slate", "MAT_RoofMembrane", "MAT_MetalPanel"
STONE = "MAT_RubbleStone"       # grey squared-rubble ground storey
GLASS = "MAT_Glass"
WHITE = "MAT_WhiteSteel"        # white sash frames, storefront mullions, fascia
TIMBER = "MAT_DarkBronze"       # half-timbering, doors
for _n in (BRICK, LIME, SLATE, MEMB, METAL):
    assert bpy.data.materials.get(_n), f"massing material {_n} missing: run massing.py first"
mat(STONE, (0.40, 0.38, 0.35), 0.95)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)
mat(TIMBER, (0.11, 0.095, 0.08), 0.5, 0.3)


# ------------------------------------------------------------------ mesh builder (as morewood_etower/src/facades.py)
def V(u, w, z):
    return Vector((u, -w, z))


def VG(u, v, z):
    x, y = W(u, v)
    return Vector((x, y, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def rect_u(s, u, w0, w1, z0, z1, sign, m):
        if abs(w1 - w0) > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_u(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_u(u1, w0, w1, z0, z1, 1, m)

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
        box_uv(me)
        me.update()
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (local frame)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


# ------------------------------------------------------------------ collections
KEYS = {k: f"{PARENT}_{k}" for k in ("FACADE_S", "FACADE_N", "FACADE_W", "FACADE_E", "ROOFS", "WINDOW_DETAIL")}


def coll(key):
    name = KEYS[key]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[PARENT].children.link(c)
    return c


def clear_colls():
    for name in KEYS.values():
        c = bpy.data.collections.get(name)
        if c is not None:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ volumes (G rings, cover top)
def ccw(r):
    a = 0.5 * sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))
    return list(r) if a > 0 else list(r)[::-1]


PAV = NS["PAVILION"]
VOLS = {
    # name: (ring, cover top, facade kind, wall top)
    "MAIN": (NS["MAIN"], Z_MERLON, "main", Z_PARA),
    "SE": (NS["SE_WING"], NS["Z_RIDGE"], "wing", Z_EAVE),
    "N": (NS["N_WING"], NS["Z_RIDGE"], "wing", Z_EAVE),
    "CHW": (rectG(*NS["CHIMNEY_W"][1]), NS["CHIMNEY_W"][2], None, None),
    "PAV": (rectG(PAV[1], PAV[2], PAV[4], PAV[5]), PAV[6], None, None),
}
for nm, ring, top, par in NS["PODIUM"]:
    VOLS[nm] = (ring, par[0] if par else top, "podium", par[0] if par else top)
VOLS = {k: (ccw(r), t, kind, zt) for k, (r, t, kind, zt) in VOLS.items()}


def pip(u, v, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > v) != (y2 > v) and u < (x2 - x1) * (v - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def cover_at(u, v, me):
    best = None
    for k, (ring, top, _, _) in VOLS.items():
        if k != me and pip(u, v, ring):
            best = top if best is None else max(best, top)
    return best


# ------------------------------------------------------------------ wall frame
class Wall:
    """Edge p0 -> p1 of a CCW ring in G (outside on the right). Local u along, w outward, z up."""

    def __init__(s, name, side, p0, p1):
        s.name, s.side, s.p0, s.p1 = name, side, p0, p1
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.fac, s.det = MB(), MB()

    def g_at(s, u, out=1.2):
        p = s.M @ V(u, out, 0)
        return gz(p.x, p.y)

    def G_at(s, u, w=0.0):
        p = s.M @ V(u, w, 0)
        return G(p.x, p.y)

    def key(s):
        return f"FACADE_{s.side}"


def side_of(p0, p1):
    du, dv = p1[0] - p0[0], p1[1] - p0[1]
    # outward = right of the direction: (dv, -du)
    nu, nv = dv, -du
    if abs(nu) > abs(nv):
        return "E" if nu > 0 else "W"
    return "N" if nv > 0 else "S"


# ------------------------------------------------------------------ openings + skin
def lights(c, kind):
    """kind 'pair' -> two 0.70 m lights with a 0.20 m brick pier; 'single' 0.80; 'small' 0.60."""
    if kind == "pair":
        return [(c - 0.80, c - 0.10), (c + 0.10, c + 0.80)]
    if kind == "small":
        return [(c - 0.30, c + 0.30)]
    return [(c - 0.40, c + 0.40)]


def columns(ua, ub, start=0):
    L = ub - ua
    if L < 1.7:
        return []
    n = int((L - 0.9) / PITCH) + 1
    if n == 1:
        return [((ua + ub) / 2, "single" if L < 2.6 else "pair")]
    off = ua + (L - (n - 1) * PITCH) / 2
    return [(off + k * PITCH, "pair" if (k + start) % 2 == 0 else "single") for k in range(n)]


def rows_for(kind, grade, zlo, ztop):
    rs = []
    if kind == "podium":
        h = ztop - grade
        if h > 3.2:
            rs.append((grade + 0.95, min(grade + 2.75, ztop - 0.55)))
        if h > 6.3:
            rs.append((grade + 4.20, min(grade + 5.80, ztop - 0.55)))
    else:
        if grade < 12.0:
            rs.append((max(LG + SILL, grade + 0.45), LG + HEAD))
        top_floor = 6 if kind == "main" else 5
        for f in F[:top_floor + 1]:
            rs.append((f + SILL, f + HEAD))
    return [(a, b) for a, b in rs if a >= zlo + 0.35 and b <= ztop - 0.30 and b - a > 0.9]


def skin(w, ua, ub, ext0, ext1, zlo, ztop, zwt, ops, zones=(), stone=True):
    """Brick/stone skin from ua-ext0 .. ub+ext1, zlo..ztop, 0 <= w <= SK, with recessed openings
    ops = [(u0, u1, za, zb, kind)] (kind 'win' or 'door'). zones = [(u0, u1, z0, z1, mat)] override the material.
    stone=False keeps brick below the water table (the main slab's west / parking-lot faces, Street View Sep 2023)."""
    fac, det = w.fac, w.det
    u0s, u1s = ua - ext0, ub + ext1

    def mat_at(u, z):
        for a, b, za, zb, m in zones:
            if a <= u <= b and za <= z <= zb:
                return m
        return STONE if (stone and zwt is not None and z < zwt) else BRICK

    zs = {zlo, ztop}
    if zwt is not None and zlo < zwt < ztop:
        zs.add(zwt)
    for a, b, za, zb, _ in ops:
        zs |= {za, zb}
    for a, b, za, zb, _ in zones:
        zs |= {max(zlo, min(ztop, za)), max(zlo, min(ztop, zb))}
    zs = sorted(zs)
    for za, zb in zip(zs, zs[1:]):
        if zb - za < 1e-4:
            continue
        zm = (za + zb) / 2
        cuts = sorted((o[0], o[1]) for o in ops if o[2] <= zm <= o[3])
        breaks = sorted({u0s, u1s} | {z_[0] for z_ in zones if u0s < z_[0] < u1s} | {z_[1] for z_ in zones if u0s < z_[1] < u1s})
        u = u0s
        for a, b in cuts + [(u1s, u1s)]:
            if a - u > 1e-4:
                pts = [p for p in breaks if u < p < a]
                seg = [u] + pts + [a]
                for s0, s1 in zip(seg, seg[1:]):
                    fac.rect_w(s0, s1, za, zb, SK, 1, mat_at((s0 + s1) / 2, zm))
            u = max(u, b)
        fac.rect_u(u0s, 0, SK, za, zb, -1, mat_at(u0s + 0.01, zm))
        fac.rect_u(u1s, 0, SK, za, zb, 1, mat_at(u1s - 0.01, zm))
    fac.rect_z(u0s, u1s, 0, SK, ztop, 1, mat_at(ua, ztop - 0.01))
    for a, b, za, zb, kind in ops:
        m = mat_at((a + b) / 2, (za + zb) / 2)
        fac.rect_u(a, WG, SK, za, zb, 1, m)
        fac.rect_u(b, WG, SK, za, zb, -1, m)
        fac.rect_z(a, b, WG, SK, zb, -1, m)
        fac.rect_z(a, b, WG, SK, za, 1, LIME if kind == "win" else m)
        if kind == "win":
            det.rect_w(a, b, za, zb, WG, 1, WHITE)                                      # sash frame
            det.rect_w(a + 0.06, b - 0.06, za + 0.06, zb - 0.06, WG + 0.008, 1, GLASS)
            zr = za + (zb - za) * 0.52
            det.rect_w(a + 0.06, b - 0.06, zr - 0.03, zr + 0.03, WG + 0.016, 1, WHITE)  # meeting rail
        elif kind == "sdoor":
            det.rect_w(a, b, za, zb, WG, 1, TIMBER)                                     # painted steel service door
        else:
            det.rect_w(a, b, za, zb, WG, 1, TIMBER)                                     # door frame
            zt = za + 2.25
            for x0, x1 in ((a + 0.10, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.10)):
                det.rect_w(x0, x1, za + 0.15, zt - 0.10, WG + 0.008, 1, GLASS)          # glazed leaves
            if zb - zt > 0.3:
                det.rect_w(a + 0.10, b - 0.10, zt, zb - 0.10, WG + 0.008, 1, GLASS)       # transom


def sills(w, groups):
    """Limestone sill under each window group: (u0, u1, z)."""
    for a, b, z in groups:
        w.det.box(a - 0.06, b + 0.06, SK - 0.02, SK + 0.07, z - 0.10, z, LIME, "FTDLR")


def surround(w, a, b, za, zb, t=0.16):
    """Limestone frame around an opening group (wing-end gable bays)."""
    d = w.det
    d.box(a - t, b + t, SK, SK + 0.06, zb, zb + t, LIME, "FTDLR")
    d.box(a - t, a, SK, SK + 0.06, za, zb, LIME, "FLR")
    d.box(b, b + t, SK, SK + 0.06, za, zb, LIME, "FLR")


# ------------------------------------------------------------------ build the walls
clear_colls()
walls = []
stats = {"runs": 0, "openings": 0}
DOORS = []     # filled by the overrides below


def corner_convex(ring, i):
    """Vertex i of CCW ring: True when the turn there is to the left (convex)."""
    a, b, c = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0


def end_spec(vol, ring, i):
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    if vol in ("SE", "N") and abs(p0[0] - p1[0]) < 1e-6 and p0[0] > 185.0:
        return True
    return False


for vol, (ring, top, kind, ztop) in VOLS.items():
    if kind is None:
        continue
    n = len(ring)
    for i in range(n):
        p0, p1 = ring[i], ring[(i + 1) % n]
        # podium faces on v 89.2 stand 0.5 m off Morewood E-Tower: no facade there
        if kind == "podium" and abs(p0[1] - p1[1]) < 1e-6 and abs(p0[1] - 89.2) < 0.05:
            continue
        w = Wall(f"{vol}_{i:02d}", side_of(p0, p1), p0, p1)
        L = w.L
        # sample the cover along the edge
        samples = []
        s = 0.25
        while s < L:
            u, v = w.G_at(s, 0.3)
            samples.append((s, cover_at(u, v, vol)))
            s += 0.5
        runs = []
        for s, c in samples:
            ck = None if c is None else round(c, 2)
            if runs and runs[-1][2] == ck:
                runs[-1][1] = s
            else:
                runs.append([s, s, ck])
        is_end = end_spec(vol, ring, i)
        for r0, r1, c in runs:
            ua = 0.0 if r0 <= 0.25 + 1e-6 else r0 - 0.25
            ub = L if r1 >= L - 0.5 else r1 + 0.25
            if ub - ua < 0.3:
                continue
            if c is not None and c >= ztop - 0.15:
                continue                                   # fully covered
            grade = min(w.g_at(x) for x in [ua + 0.3 + k * 0.5 for k in range(max(1, int((ub - ua - 0.6) / 0.5) + 1))])
            zlo = (c - 0.05) if c is not None else grade - 0.30
            # convex corners: extend by SK so neighbouring skins meet; reflex: pull back by SK
            ext0 = (SK if corner_convex(ring, i) else -SK) if ua == 0.0 else 0.0
            ext1 = (SK if corner_convex(ring, (i + 1) % n) else -SK) if ub == L else 0.0
            stone = True
            if kind == "main":
                zwt = Z_WT_HI if grade > 12.0 else Z_WT_LO
                if w.side == "W":
                    zwt, stone = Z_WT_HI, False     # parking-lot faces: brick to grade, limestone band at 16.1 (SV 2023)
            elif kind == "wing":
                zwt = Z_WT_HI
            else:
                zwt = None
            rows = rows_for(kind, grade, zlo, ztop)
            ops, sill_groups, zones = [], [], []
            if is_end:
                # Morewood Ave end: front-gable bay at local 0.7..6.7 (limestone-framed pairs), the rest half-timbered
                # at the top storey; columns per the Apr 2023 pano (SE end; the N end is mostly blurred/hidden).
                cols = [(3.7, "pair"), (7.0, "small"), (9.9, "pair")] + [(c_, k_) for c_, k_ in columns(11.6, ub, 1)]
                zones.append((6.7, ub + SK, F[5] - 0.05, ztop, LIME))
            else:
                cols = columns(ua + 0.5, ub - 0.5)
            for ci, (cu, ck) in enumerate(cols):
                for ri, (za, zb) in enumerate(rows):
                    lt = lights(cu, ck)
                    for a, b in lt:
                        ops.append((a, b, za, zb, "win"))
                    sill_groups.append((lt[0][0], lt[-1][1], za))
                    if is_end and cu < 6.7:
                        surround(w, lt[0][0], lt[-1][1], za, zb)
            # central courtyard door of the main slab (the recessed middle of its east face; unverified)
            if vol == "MAIN" and w.side == "E" and abs(p0[0] - 157.6) < 0.05 and c is None:
                mid = (ua + ub) / 2
                ops = [o for o in ops if not (o[2] < F[0] + HEAD + 0.1 and abs((o[0] + o[1]) / 2 - mid) < 2.0)]
                sill_groups = [g for g in sill_groups if not (g[2] < F[0] + HEAD + 0.1 and abs((g[0] + g[1]) / 2 - mid) < 2.0)]
                dz = max(grade, F[0] - 0.15)
                ops.append((mid - 1.0, mid + 1.0, dz, F[0] + HEAD + 0.2, "door"))
                w.det.box(mid - 1.5, mid + 1.5, SK, SK + 1.4, F[0] + HEAD + 0.3, F[0] + HEAD + 0.5, LIME, "FTDLR")
                DOORS.append(("courtyard", w.name, round(mid, 2)))
            # main slab west face, service yard by the west stack (SV Sep 2023): steel door + double service door at
            # the lower-ground level, beside the rust-red trash compactor (the lidar's west-facade object, a prop)
            if vol == "MAIN" and w.side == "W" and abs(p0[0] - 143.2) < 0.05 and abs(p0[1] - 169.3) < 0.05 and c is None:
                for cen, wd, nm_ in ((169.3 - 148.0, 1.0, "service door"), (169.3 - 145.5, 1.8, "service double door")):
                    if not (ua + 0.6 < cen < ub - 0.6):
                        continue
                    ops = [o for o in ops if not (o[2] < grade + 2.6 and o[1] > cen - wd / 2 - 0.25 and o[0] < cen + wd / 2 + 0.25)]
                    sill_groups = [g for g in sill_groups
                                   if not (g[2] < grade + 2.6 and g[1] > cen - wd / 2 - 0.25 and g[0] < cen + wd / 2 + 0.25)]
                    gd = round(w.g_at(cen, 0.6), 2)                 # review fix: sill at the local DEM, not the run min
                    ops.append((cen - wd / 2, cen + wd / 2, gd, gd + 2.25, "sdoor"))
                    DOORS.append((nm_, w.name, round(cen, 2)))
            # entrance porch, west face (SV Sep 2023): glazed double door + window under a white steel canopy, bronze
            # plaque left of the door. This is the Cyert Center / residence entrance (the glazed pavilion has no door).
            if vol == "M_Porch" and w.side == "W":
                ops = [(1.0, 3.0, grade, grade + 2.45, "door"), (3.6, 5.2, grade + 0.65, grade + 2.45, "win")]
                sill_groups = []
                w.porch = grade
                DOORS.append(("main entrance (porch W)", w.name, 2.0))
            # NW podium block: cream vertical-louvre mechanical enclosure, no windows (SV Sep 2023)
            if vol in LOUVRE:
                ops, sill_groups = [], []
                zones = [(ua - 1.0, ub + 1.0, zlo - 1.0, ztop + 1.0, WHITE)]
                x = ua + 0.2
                while x < ub - 0.1:
                    w.det.box(x - 0.025, x + 0.025, SK, SK + 0.09, zlo + 0.15, ztop - 0.15, WHITE, "FLR")
                    x += 0.30
            # rubble-stone storeys (north drive SV Sep 2023): limestone surrounds round the windows and, where the
            # base is two storeys (low grade), a limestone course at the upper stone storey's sill
            if stone and zwt is not None and kind in ("main", "wing"):
                row_top = {round(a_, 3): b_ for a_, b_ in rows}
                for a_, b_, za_ in sill_groups:
                    zb_ = row_top.get(round(za_, 3))
                    if zb_ is not None and zb_ <= zwt + 0.01 and not (is_end and a_ < 6.7):
                        surround(w, a_, b_, za_, zb_, t=0.12)
                if grade < F[0] - 0.4 and zlo < F[0] + SILL - 0.15 < zwt:
                    w.fac.box(ua - max(ext0, 0) + BAND_IN, ub + max(ext1, 0) - BAND_IN, SK, SK + 0.06, F[0] + SILL - 0.15, F[0] + SILL - 0.02,
                              LIME, "FTDLR")
            skin(w, ua, ub, ext0, ext1, zlo, ztop, zwt, ops, zones, stone=stone)
            sills(w, [g for g in sill_groups if g[2] > zlo + 0.4])
            stats["runs"] += 1
            stats["openings"] += len(ops)
            # water table + cornice / coping bands
            if zwt is not None and zlo < zwt < ztop - 0.3:
                w.fac.box(ua - max(ext0, 0) + BAND_IN, ub + max(ext1, 0) - BAND_IN, SK, SK + 0.08, zwt - 0.05, zwt + 0.25, LIME, "FTDLR")
            if kind == "wing":
                w.fac.box(ua - max(ext0, 0), ub + max(ext1, 0), 0.0, SK + 0.14, ztop - 0.35, ztop + 0.02, LIME, "FTDLR")
            elif kind == "podium":
                w.fac.box(ua - max(ext0, 0), ub + max(ext1, 0), -0.30, SK + 0.05, ztop - 0.10, ztop + 0.03,
                          WHITE if vol in LOUVRE else LIME, "FTDLR")
            elif kind == "main":
                w.fac.box(ua - max(ext0, 0) + BAND_IN, ub + max(ext1, 0) - BAND_IN, SK, SK + 0.08, F[6] + HEAD + 0.25, F[6] + HEAD + 0.45,
                          LIME, "FTDLR")                                                       # top string course
                if zlo < F[4] - 0.35:                                                          # mid string course
                    w.fac.box(ua - max(ext0, 0) + BAND_IN, ub + max(ext1, 0) - BAND_IN, SK, SK + 0.08, F[4] - 0.35, F[4] - 0.15,
                              LIME, "FTDLR")
            # half-timbering on the end's top storey: dark verticals between the windows + two rails
            if is_end:
                z0, z1 = F[5] - 0.05, ztop - 0.35
                top_ops = [(o[0], o[1]) for o in ops if o[2] > F[5]]
                x = 6.9
                while x < ub - 0.1:
                    if not any(a - 0.1 < x < b + 0.1 for a, b in top_ops):
                        w.det.box(x - 0.08, x + 0.08, SK, SK + 0.03, z0, z1, TIMBER, "FLR")
                    x += 0.75
                for zz in (z0, F[5] + SILL - 0.12, z1 - 0.16):
                    w.det.box(6.75, ub, SK, SK + 0.03, zz, zz + 0.16, TIMBER, "FTD")
                # front gable over the gable bay: brick triangle to the ridge, limestone rake coping, diamond
                g0, g1, gc, zr = 0.7, 6.7, 3.7, NS["Z_RIDGE"] + 0.30
                fb = w.fac
                for wf, sign in ((SK, 1), (-1.6, -1)):
                    fb.face([(g0, wf, ztop), (g1, wf, ztop), (gc, wf, zr)], (0, sign, 0), BRICK)
                for (xa, za_), (xb, zb_) in (((g0, ztop), (gc, zr)), ((gc, zr), (g1, ztop))):
                    nx = -(zb_ - za_)
                    nz = xb - xa
                    fb.face([(xa, -1.6, za_), (xb, -1.6, zb_), (xb, SK + 0.06, zb_), (xa, SK + 0.06, za_)],
                            (nx, 0, nz), LIME)
                fb.face([(g0, SK, ztop), (gc, SK, zr), (gc, SK + 0.06, zr), (g0, SK + 0.06, ztop)], (0, 1, 0), LIME)
                fb.face([(gc, SK, zr), (g1, SK, ztop), (g1, SK + 0.06, ztop), (gc, SK + 0.06, zr)], (0, 1, 0), LIME)
                dzc = ztop + 1.5
                w.det.face([(gc, SK + 0.03, dzc - 0.35), (gc + 0.35, SK + 0.03, dzc), (gc, SK + 0.03, dzc + 0.35),
                            (gc - 0.35, SK + 0.03, dzc)], (0, 1, 0), LIME)
            # dormers on the wings' long faces (small slate gables at the eave, every second column)
            if kind == "wing" and not is_end and c is None and w.side in ("N", "S"):
                for ci, (cu, ck) in enumerate(cols):
                    if ck != "pair" or cu < 3.0 or cu > L - 3.0:
                        continue
                    d = w.fac
                    a, b = cu - 0.85, cu + 0.85
                    zd0, zd1, zp, wb = ztop + 0.02, ztop + 1.35, ztop + 1.95, -2.0
                    d.rect_w(a, b, zd0, zd1, 0.0, 1, BRICK)
                    d.face([(a, 0.0, zd1), (b, 0.0, zd1), (cu, 0.0, zp)], (0, 1, 0), BRICK)
                    d.rect_u(a, wb, 0.0, zd0, zd1, -1, BRICK)
                    d.rect_u(b, wb, 0.0, zd0, zd1, 1, BRICK)
                    d.face([(a - 0.12, 0.15, zd1 - 0.06), (cu, 0.15, zp + 0.04), (cu, wb, zp + 0.04),
                            (a - 0.12, wb, zd1 - 0.06)], (-1, 0, 1), SLATE)
                    d.face([(cu, 0.15, zp + 0.04), (b + 0.12, 0.15, zd1 - 0.06), (b + 0.12, wb, zd1 - 0.06),
                            (cu, wb, zp + 0.04)], (1, 0, 1), SLATE)
                    w.det.rect_w(cu - 0.45, cu + 0.45, zd0 + 0.20, zd1 - 0.10, 0.01, 1, WHITE)
                    w.det.rect_w(cu - 0.39, cu + 0.39, zd0 + 0.26, zd1 - 0.16, 0.018, 1, GLASS)
        walls.append(w)

# ------------------------------------------------------------------ front door pavilion (glazed vestibule)
_, pu0, pu1, _, pv0, pv1, pew, pee, pzr = PAV
pring = ccw(rectG(pu0, pu1, pv0, pv1))
for i in range(4):
    p0, p1 = pring[i], pring[(i + 1) % 4]
    sd = side_of(p0, p1)
    if sd == "E":
        continue                                              # against the link / slab
    w = Wall(f"PAV_{sd}", sd, p0, p1)
    g = min(w.g_at(x, 0.8) for x in (0.5, w.L / 2, w.L - 0.5))
    # glazed lounge (SV Sep 2023): cream-framed lower lights (4 x 2 grid per bay) on a cream base panel, a louvred
    # sunshade on raking brackets, a clerestory band, cream fascia. No door: the entrance is on the porch to the south.
    zf = pew
    a, b = 0.30, w.L - 0.30
    z_b, z_l1, z_c0, z_c1 = g + 0.45, g + 2.20, g + 2.40, zf - 0.40
    w.fac.box(0.0, w.L, 0.0, 0.10, g - 0.3, z_b, WHITE, "FTLR")                     # base panel
    w.det.rect_w(a, b, z_b, z_l1, 0.04, 1, GLASS)
    w.det.rect_w(a, b, z_c0, z_c1, 0.04, 1, GLASS)
    w.fac.box(0.0, w.L, 0.0, 0.12, z_l1, z_c0, WHITE, "FTDLR")                      # transom rail between the tiers
    n_m = max(2, round((b - a) / 1.45))
    for k in range(n_m + 1):
        x = a + (b - a) * k / n_m
        w.det.box(x - 0.06, x + 0.06, 0.04, 0.12, z_b, z_c1, WHITE, "FLR")          # bay mullions
        if k < n_m:
            xm = x + (b - a) / n_m / 2
            w.det.box(xm - 0.025, xm + 0.025, 0.04, 0.08, z_b, z_l1, WHITE, "FLR")  # mid mullion
    for zz in (z_b + (z_l1 - z_b) * f for f in (0.25, 0.5, 0.75)):
        w.det.box(a, b, 0.04, 0.08, zz - 0.02, zz + 0.02, WHITE, "FTD")             # glazing bars
    w.fac.box(0.0, w.L, 0.0, 0.12, zf - 0.40, zf, WHITE, "FTDLR")                   # cream fascia
    if sd == "W":
        # louvred sunshade at the transom, 0.7 m deep, on raking brackets (cm_collide 0 via the detail mesh)
        w.det.box(a, b, 0.12, 0.80, z_l1 + 0.05, z_l1 + 0.12, METAL, "FBTDLR")
        n_b = max(2, round((b - a) / 2.9))
        for k in range(n_b + 1):
            x = a + (b - a) * k / n_b
            w.det.face([(x, 0.12, z_l1 - 0.55), (x, 0.12, z_l1 - 0.45), (x, 0.78, z_l1 + 0.05), (x, 0.72, z_l1 + 0.05)],
                       (1, 0, 0), WHITE)
    # upper (clerestory) tier on the side faces, under the raised roof (review fix: lidar eave 15.9 at u 135.3)
    if sd in ("S", "N"):
        xs = [(gu - pu0) if sd == "S" else (pu1 - gu) for gu in (NS["PAV_STEP_U"] + 0.15, pu1 - 0.30)]
        xa, xb = min(xs), max(xs)
        zu0, zu1 = zf + 0.05, NS["PAV_STEP_Z"] - 0.40
        w.det.rect_w(xa, xb, zu0, zu1, 0.04, 1, GLASS)
        w.fac.box(xa - 0.06, xb + 0.06, 0.0, 0.12, zu1, zu1 + 0.12, WHITE, "FTDLR")   # head rail
        n_u = max(2, round((xb - xa) / 1.45))
        for k in range(n_u + 1):
            x = xa + (xb - xa) * k / n_u
            w.det.box(x - 0.06, x + 0.06, 0.04, 0.12, zu0, zu1, WHITE, "FLR")
    walls.append(w)

# upper west wall of the lounge at u PAV_STEP_U (14.0 -> 15.9): clerestory glazing over the low tier's flat roof
w = Wall("PAV_W2", "W", (NS["PAV_STEP_U"], pv1), (NS["PAV_STEP_U"], pv0))
zu0, zu1 = pew + 0.10, NS["PAV_STEP_Z"] - 0.40
a, b = 0.30, w.L - 0.30
w.det.rect_w(a, b, zu0, zu1, 0.04, 1, GLASS)
w.fac.box(0.0, w.L, 0.0, 0.12, pew - 0.05, zu0, WHITE, "FTDLR")                     # sill rail on the low roof
w.fac.box(0.0, w.L, 0.0, 0.12, zu1, NS["PAV_STEP_Z"], WHITE, "FTDLR")               # cream fascia
n_m = max(2, round((b - a) / 1.45))
for k in range(n_m + 1):
    x = a + (b - a) * k / n_m
    w.det.box(x - 0.06, x + 0.06, 0.04, 0.12, zu0, zu1, WHITE, "FLR")
walls.append(w)

# ------------------------------------------------------------------ entrance porch: canopy + plaque (SIGN_1)
SIGNS = []
for w in walls:
    if not hasattr(w, "porch"):
        continue
    g = w.porch
    can = MB()
    z_in, z_out, dep = g + 3.05, g + 2.80, 2.05                       # lidar: 13.5-14.1 over u 136-137 (1 m out)
    can.face([(0.55, SK, z_in), (5.65, SK, z_in), (5.65, dep, z_out), (0.55, dep, z_out)], (0, 0.2, 1), METAL)
    can.face([(0.55, SK, z_in - 0.03), (5.65, SK, z_in - 0.03), (5.65, dep, z_out - 0.03), (0.55, dep, z_out - 0.03)],
             (0, 0, -1), WHITE)
    can.box(0.55, 5.65, dep - 0.12, dep, z_out - 0.30, z_out, WHITE, "FBTDLR")       # front beam
    for x in (1.6, 4.9):                                                              # raking struts to the wall
        can.box(x - 0.06, x + 0.06, SK, dep - 0.12, z_out - 0.30, z_out - 0.18, WHITE, "TDLR")
    for x in (1.9, 5.45):                                                             # round-ish steel posts
        can.box(x - 0.08, x + 0.08, dep - 0.20, dep - 0.04, g - 0.1, z_out - 0.30, WHITE, "FBLR")
    emit("FAC_Porch_Canopy", can, w.M, "WINDOW_DETAIL")
    # bronze plaque left of the door (wording read from SV; the middle name on the plaque is illegible)
    sp = MB()
    sp.box(0.25, 0.85, SK, SK + 0.03, g + 1.15, g + 1.95, TIMBER, "FTDLR")
    sob = emit("SIGN_1", sp, w.M, "FACADE_W")
    # review fix: only the lines read with confidence + CMU's published name (one word on the plaque is illegible and
    # the "Program for Collaborative Learning" line is unconfirmed)
    sob["text"] = "Carnegie Mellon\n^^Cyert Center\n^^for Early Education"
    SIGNS.append((sob.name, sob["text"]))

for w in walls:
    emit(f"FAC_{w.name}", w.fac, w.M, w.key(), collide=True)
    emit(f"FAC_{w.name}_detail", w.det, w.M, "WINDOW_DETAIL")


# ------------------------------------------------------------------ roofs: merlons, copings, penthouse + chimney caps
roof = MB(VG)
MAIN_RING = VOLS["MAIN"][0]
nm_ = len(MAIN_RING)
MERLON_W, MERLON_P = 0.90, 1.70
for i in range(nm_):
    w = Wall(f"MER_{i}", "S", MAIN_RING[i], MAIN_RING[(i + 1) % nm_])
    mb = MB()
    ext0 = SK if corner_convex(MAIN_RING, i) else -PARA_T
    ext1 = SK if corner_convex(MAIN_RING, (i + 1) % nm_) else -PARA_T
    u0, u1 = -ext0, w.L + ext1
    # coping at the crenel level (over parapet + skin)
    mb.box(u0, u1, -PARA_T - 0.03, SK + 0.05, Z_PARA - 0.02, Z_PARA + 0.06, LIME, "FBTDLR")
    L = u1 - u0
    n = max(1, int((L + MERLON_P - MERLON_W) / MERLON_P))
    off = u0 + (L - (n * MERLON_P - (MERLON_P - MERLON_W))) / 2
    for k in range(n):
        a = off + k * MERLON_P
        mb.box(a, a + MERLON_W, -PARA_T, SK, Z_PARA + 0.06, Z_MERLON - 0.08, BRICK, "FBLR")
        mb.box(a - 0.03, a + MERLON_W + 0.03, -PARA_T - 0.03, SK + 0.05, Z_MERLON - 0.08, Z_MERLON, LIME, "FBTDLR")
    emit(f"ROOF_Merlons_{i:02d}", mb, w.M, "ROOFS", collide=True)

for nm, r, top in NS["MAIN_ITEMS"] + [NS["CHIMNEY_W"]]:
    u0, u1, v0, v1 = r
    roof.box(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, top - 0.12, top + 0.02, LIME, "FBTDLR")
for nm, r, z0, top in NS["WING_ITEMS"]:
    u0, u1, v0, v1 = r
    roof.box(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, top - 0.12, top + 0.02, LIME, "FBTDLR")
emit("ROOF_Caps", roof, Matrix.Identity(4), "ROOFS")

# ------------------------------------------------------------------ report + save
objs = [o for k in KEYS.values() for o in bpy.data.collections[k].objects]
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in objs:
    me = o.evaluated_get(deps).to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    o.evaluated_get(deps).to_mesh_clear()
print("FACADES built", len(objs), "objects,", tris, "tris (facade+roof+detail)", stats)
print("  doors", DOORS)
print("  signs", SIGNS)
bpy.ops.wm.save_mainfile()
