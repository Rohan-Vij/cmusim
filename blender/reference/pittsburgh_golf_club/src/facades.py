"""Pittsburgh Golf Club (5280 Northumberland St; not CMU), PASS 2: facades, roofs, entrances.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pittsburgh_golf_club.blend \
        --python blender/reference/pittsburgh_golf_club/src/facades.py

1. re-execs massing.py in-process (it rebuilds _MASSING and saves), then edits the massing:
   - M_CH_Portico -> M_CH_PorticoRoof (the pediment + entablature block, now carried on four columns from 58.5 up)
     and M_CH_PorticoPorch (the glazed porch front behind the columns, roof 56.58 like the porches either side);
   - M_WingNotch removed: it is the red fabric awning over the corner entrance, rebuilt open underneath;
   - M_Bridge added: the green-sided enclosed bridge from the wing's SE corner to the clubhouse north block over the
     service drive (Street View Jul 2017; lidar 2024 strip at 49.0-49.4, one of the "site" cells of the massing pass);
2. every exposed massing wall gets a SKIN slab T = 0.18 m proud of the massing face, tiled around the openings and
   around whatever other volume covers it (found by ray casts), so each window and door has a real 0.18 m reveal;
   skins follow the roof line (gables, sloped porch roofs), carry the clubhouse colour bands (green siding, white
   top storey / fascias / entablature) and close their convex corners;
3. windows (white 6-over-6 double-hung sashes, porch glazing with transoms, multi-pane dining-room bays), French doors,
   panel doors, the three garage doors in the wing's east gable, the north block's screened sleeping porch;
4. eaves, rakes and parapet copings generated along every exposed roof edge; balustrades on the porch roofs and the
   north block roof; ridge caps, chimney caps, skylights and rooftop units; the portico's four columns, its
   entablature, raking cornices and the fanlight in the green tympanum;
5. entrances with their landings / steps (sills from REF DEM), box UVs, report, save.

Frames (massing.py): west building TH_W = -13.3 deg, clubhouse TH_E = -14.9 deg; u ~ east, v ~ north.
Face-local frame per wall: s along the wall (t), w outward (n, w 0 = massing face), z up.
Imagery (Google Street View Jul 2017 from the drive court and the service drive; Google Maps 3D 2026) is reference only.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "pittsburgh_golf_club", "PITTSBURGH_GOLF_CLUB"
SRC = ROOT / f"blender/reference/{SLUG}/src"

# ------------------------------------------------------------------------------------------------ materials
MATS = {
    "MAT_TrimWhite": ((0.86, 0.86, 0.83), 0.7, 0.0),       # white trim, sashes, columns, balustrades, garage doors
    "MAT_Glass": ((0.10, 0.14, 0.18), 0.08, 0.25),        # dark window glass
    "MAT_Concrete": ((0.62, 0.61, 0.58), 0.85, 0.0),      # sills, copings, steps, landings, chimney caps
    "MAT_MetalPanel": ((0.70, 0.71, 0.72), 0.4, 0.6),     # rooftop units
    "MAT_AwningRed": ((0.50, 0.09, 0.09), 0.8, 0.0),      # red fabric awning at the hall / wing corner entrance
    "MAT_SkylightGlassTeal": ((0.20, 0.50, 0.50), 0.2, 0.1),  # teal skylight boxes on the north block A roof
}
for n, (rgb, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = True
BRICK, METALROOF, SHINGLE, MEMB, GREEN = "MAT_Brick", "MAT_RoofMetal", "MAT_RoofShingleGrey", "MAT_RoofMembraneDark", "MAT_SidingGreen"
WHITE, GLASS, CONC, UNIT, RED, SKY = "MAT_TrimWhite", "MAT_Glass", "MAT_Concrete", "MAT_MetalPanel", "MAT_AwningRed", "MAT_SkylightGlassTeal"

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections.get(TOP)
if top is not None:
    for c in list(top.children):
        if c.name != TOP + "_MASSING":
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
    for o in list(top.objects):
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ------------------------------------------------------------------------------------------------ massing (re-exec)
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(compile((SRC / "massing.py").read_text(encoding="utf-8"), str(SRC / "massing.py"), "exec"), NS)
prism, P, rect, flat, to_xy = NS["prism"], NS["P"], NS["rect"], NS["flat"], NS["to_xy"]
TW, TE = NS["TH_W"], NS["TH_E"]
PLAN = NS["PLAN"]
NX, NY, X0, Y0, CELL, DZ = NS["NX"], NS["NY"], NS["X0"], NS["Y0"], NS["CELL"], NS["DZ"]
top = bpy.data.collections[TOP]
MASS = bpy.data.collections[TOP + "_MASSING"]


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    PLAN.pop(name, None)


def dem_xy(x, y):
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    z = lambda a, b: float(DZ[min(max(b, 0), NY - 1), min(max(a, 0), NX - 1)])
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


def dem_f(th, u, v):
    return dem_xy(*to_xy(th, u, v))


# portico: pediment/entablature block on the columns + the glazed porch front behind them
Z_ENT = 58.50                  # underside of the entablature (column tops), EST from Street View proportions
Z_TYMP = 59.40                 # horizontal cornice top = foot of the green tympanum (lidar eaves 59.43 / 59.80)
CHP = NS["CH_PORTICO"]
remove_obj("M_CH_Portico")
prism("M_CH_PorticoRoof", TE, CHP["ring"], CHP["planes"], WHITE, SHINGLE, bottom=Z_ENT)
prism("M_CH_PorticoPorch", TE, rect(689.4, 700.6, -411.6, -407.2), flat(56.58), GREEN, MEMB)
# the notch was the red awning (rebuilt below as an open canopy)
remove_obj("M_WingNotch")
# enclosed bridge over the service drive: wing SE corner (W frame u 668.6) -> clubhouse north wall (W frame v ~-405.1);
# lidar strip 49.0-49.4 from (668.5, -398) to (673.5, -404.5); underside EST from Street View (drive 43.8 below)
BRIDGE = [(668.3, -398.4), (674.9, -405.6), (671.5, -405.6), (668.3, -401.9)]
Z_BRIDGE, Z_BRIDGE_BOT = 49.20, 46.60
prism("M_Bridge", TW, BRIDGE, flat(Z_BRIDGE), GREEN, MEMB, bottom=Z_BRIDGE_BOT)
# REVIEW FIX 3: the west sun porch front is level (Street View: fascia + balustrade continuous with the portico porch).
# The lidar roof is 55.9 west of u ~683.3 and 56.6 east of it, so the porch is split there: the west part has a flat
# 55.90 roof behind a level parapet to 56.58 (see PARAPET below), the east part a flat 56.58 roof like PorticoPorch.
Z_PORCH_TOP = 56.58
PORCH_W_SPLIT = 683.3
remove_obj("M_CH_PorchW")
prism("M_CH_PorchW", TE, rect(677.8, PORCH_W_SPLIT, -411.5, -406.2), flat(55.90), GREEN, MEMB)
prism("M_CH_PorchW2", TE, rect(PORCH_W_SPLIT, 689.5, -411.5, -406.2), flat(Z_PORCH_TOP), GREEN, MEMB)
PARAPET = {"M_CH_PorchW": Z_PORCH_TOP}          # object -> level parapet top over its S and W faces
# REVIEW FIX 8: the east stack mass reaches u 708.6 (lidar 61.7 over E u 709-712, v -398..-400)
remove_obj("M_CH_EastStack")
prism("M_CH_EastStack", TE, rect(708.6, 711.8, -400.4, -396.6), flat(61.9), "MAT_Brick", "MAT_Brick")

# ------------------------------------------------------------------------------------------------ collections, builders
COLLS = {}


def coll(key):
    name = f"{TOP}_{key}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


class MB:
    """World-space face soup; points come through a map function mapf(a, b, c) -> Vector."""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, mapf, pts, nrm, m):
        Pw = [mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(Pw) - 1):
            cr += (Pw[i] - Pw[0]).cross(Pw[i + 1] - Pw[0])
        if cr.length < 1e-9:
            return
        if cr.dot(N) < 0:
            Pw = Pw[::-1]
        i = len(s.v)
        s.v += Pw
        s.f.append(tuple(range(i, i + len(Pw))))
        s.m.append(s._mi(m))

    def box(s, mapf, a0, a1, b0, b1, z0, z1, m, sides="FBTDLR", m_top=None):
        """F = +b, B = -b, T = top, D = bottom, L = -a, R = +a."""
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face(mapf, [(a0, b1, z0), (a1, b1, z0), (a1, b1, z1), (a0, b1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face(mapf, [(a0, b0, z0), (a1, b0, z0), (a1, b0, z1), (a0, b0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face(mapf, [(a0, b0, z1), (a1, b0, z1), (a1, b1, z1), (a0, b1, z1)], (0, 0, 1), m_top or m)
        if "D" in sides: s.face(mapf, [(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face(mapf, [(a0, b0, z0), (a0, b1, z0), (a0, b1, z1), (a0, b0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face(mapf, [(a1, b0, z0), (a1, b1, z0), (a1, b1, z1), (a1, b0, z1)], (1, 0, 0), m)

    def hexa(s, mapf, bot, tp, m, sides="TDS"):
        cen = [sum(p[k] for p in bot + tp) / 8 for k in range(3)]

        def out(pts):
            fc = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            return tuple(fc[k] - cen[k] for k in range(3))
        if "T" in sides: s.face(mapf, list(tp), out(tp), m)
        if "D" in sides: s.face(mapf, list(bot), out(bot), m)
        if "S" in sides:
            for i in range(4):
                j = (i + 1) % 4
                q = [bot[i], bot[j], tp[j], tp[i]]
                s.face(mapf, q, out(q), m)

    def cyl(s, mapf, a, b, z0, z1, r0, r1, m, n=12, caps=""):
        for k in range(n):
            t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            p = [(a + r0 * math.cos(t), b + r0 * math.sin(t)) for t in (t0, t1)]
            q = [(a + r1 * math.cos(t), b + r1 * math.sin(t)) for t in (t0, t1)]
            s.face(mapf, [(*p[0], z0), (*p[1], z0), (*q[1], z1), (*q[0], z1)],
                   (math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2), 0), m)
        if "D" in caps:
            s.face(mapf, [(a + r0 * math.cos(2 * math.pi * k / n), b + r0 * math.sin(2 * math.pi * k / n), z0)
                          for k in range(n)], (0, 0, -1), m)
        if "T" in caps:
            s.face(mapf, [(a + r1 * math.cos(2 * math.pi * k / n), b + r1 * math.sin(2 * math.pi * k / n), z1)
                          for k in range(n)], (0, 0, 1), m)


BUILDERS = {}


def B(name, key, collide=True):
    k = (name, key)
    if k not in BUILDERS:
        BUILDERS[k] = (MB(), collide)
    return BUILDERS[k][0]


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True, props=None):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mb.v], [], mb.f)
    for mt in mb.mats:
        me.materials.append(bpy.data.materials[mt])
    for p, mi in zip(me.polygons, mb.m):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    me.update()
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def fmap(th):
    def f(u, v, z):
        return Vector((*to_xy(th, u, v), z))
    return f


MW, ME = fmap(TW), fmap(TE)

# ------------------------------------------------------------------------------------------------ coverage (ray casts)
SOLIDS = {}
for o in MASS.objects:
    me = o.data
    vs = [o.matrix_world @ v.co for v in me.vertices]
    SOLIDS[o.name] = (BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons]),
                      (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs)))


def column(name, x, y):
    """(bottom, top) of massing object `name` at plan point (x, y), or None."""
    bvh, (x0, x1, y0, y1) = SOLIDS[name]
    if not (x0 - 0.01 <= x <= x1 + 0.01 and y0 - 0.01 <= y <= y1 + 0.01):
        return None
    hd = bvh.ray_cast(Vector((x, y, 300.0)), Vector((0, 0, -1)))
    hu = bvh.ray_cast(Vector((x, y, -100.0)), Vector((0, 0, 1)))
    if hd[0] is None or hu[0] is None:
        return None
    return hu[0].z, hd[0].z


def inside_any(x, y, z, skip=()):
    for nm in SOLIDS:
        if nm in skip:
            continue
        c = column(nm, x, y)
        if c and c[0] - 0.01 <= z <= c[1] + 0.01:
            return True
    return False


# ------------------------------------------------------------------------------------------------ faces
T = 0.18                     # skin thickness = reveal depth
GW = 0.05                    # glass plane (w) inside the reveal
CHIMNEYS = {"M_WingChimney", "M_CH_Chimney1", "M_CH_Chimney2", "M_CH_Chimney3", "M_CH_EastStack"}
CLUB = lambda nm: nm.startswith("M_CH_")


class Face:
    def __init__(s, ob, n, d, verts):
        s.ob, s.name = ob.name, ob.name
        s.n = (n[0], n[1])
        s.t = (-n[1], n[0])
        ss = [v.x * s.t[0] + v.y * s.t[1] for v in verts]
        s.s0 = min(ss)
        s.L = max(ss) - s.s0
        s.p0 = (d * n[0] + s.s0 * s.t[0], d * n[1] + s.s0 * s.t[1])
        s.zb = min(v.z for v in verts)
        prof = {}
        for v, sv in zip(verts, ss):
            if v.z > s.zb + 0.01:
                k = round(sv - s.s0, 4)
                prof[k] = max(prof.get(k, -1e9), v.z)
        s.prof = sorted(prof.items())
        s.th = TE if CLUB(s.name) else TW
        c, sn = math.cos(s.th), math.sin(s.th)
        nu, nv = n[0] * c + n[1] * sn, -n[0] * sn + n[1] * c          # normal in the building frame
        s.side = ("E" if nu > 0 else "W") if abs(nu) > 0.9 else ("N" if nv > 0 else "S") if abs(nv) > 0.9 else \
            ("N" if nv > 0 else "S") + ("E" if nu > 0 else "W")
        s.axis = "u" if s.side in ("N", "S") else "v"
        s.ext0 = s.ext1 = 0.0
        s.holes, s.cover = [], []

    def mapf(s, a, w, z):
        return Vector((s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1], z))

    def xy(s, a, w=0.0):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def top(s, a):
        pr = s.prof
        if a <= pr[0][0]:
            (a0, z0), (a1, z1) = pr[0], pr[1]
        elif a >= pr[-1][0]:
            (a0, z0), (a1, z1) = pr[-2], pr[-1]
        else:
            for k in range(len(pr) - 1):
                if pr[k][0] <= a <= pr[k + 1][0]:
                    (a0, z0), (a1, z1) = pr[k], pr[k + 1]
                    break
        return z0 + (z1 - z0) * (a - a0) / (a1 - a0) if a1 > a0 else max(z0, z1)

    @property
    def zt_min(s):
        return min(z for _, z in s.prof)

    @property
    def zt_max(s):
        return max(z for _, z in s.prof)

    def s_of(s, c):
        """face s of building-frame coordinate c (u for N/S faces, v for E/W faces)"""
        x, y = to_xy(s.th, c, 0.0) if s.axis == "u" else to_xy(s.th, 0.0, c)
        return (x - s.p0[0]) * s.t[0] + (y - s.p0[1]) * s.t[1]

    def grade(s, a, w=1.2):
        return dem_xy(*s.xy(a, w))

    def world(s, a, w=0.0):
        return [round(c, 2) for c in s.xy(a, w)]

    def covered(s, a, z):
        return any(h[0] - 1e-6 <= a <= h[1] + 1e-6 and h[2] - 1e-6 <= z <= h[3] + 1e-6 for h in s.cover)


def faces_of(ob):
    me = ob.data
    groups = {}
    for p in me.polygons:
        nn = p.normal
        if abs(nn.z) > 0.02:
            continue
        L = math.hypot(nn.x, nn.y)
        n = (nn.x / L, nn.y / L)
        vs = [ob.matrix_world @ me.vertices[i].co for i in p.vertices]
        d = n[0] * vs[0].x + n[1] * vs[0].y
        key = (round(math.atan2(n[1], n[0]), 2), round(d, 1))
        g = groups.setdefault(key, [n, d, []])
        g[2] += vs
    return [Face(ob, n, d, vs) for n, d, vs in groups.values()]


FACES = []
for o in sorted(MASS.objects, key=lambda o: o.name):
    if o.name in CHIMNEYS:
        continue
    FACES += faces_of(o)


def line_hits(ring, F, w0):
    """s-interval where the line (s, w0) of face F crosses the convex ring (world xy)."""
    px, py = F.xy(0.0, w0)
    tx, ty = F.t
    ts = []
    n = len(ring)
    for k in range(n):
        ax, ay = ring[k]
        bx, by = ring[(k + 1) % n]
        ex, ey = bx - ax, by - ay
        den = tx * ey - ty * ex
        if abs(den) < 1e-12:
            continue
        a = ((ax - px) * ey - (ay - py) * ex) / den
        b = ((ax - px) * ty - (ay - py) * tx) / den
        if -1e-6 <= b <= 1 + 1e-6:
            ts.append(a)
    return (min(ts), max(ts)) if len(ts) >= 2 else None


W_PROBE = 0.25
for F in FACES:
    for nm in SOLIDS:
        if nm == F.ob:
            continue
        ring = PLAN.get(nm)
        if ring is None:
            continue
        hit = line_hits(ring, F, W_PROBE)
        if hit is None:
            continue
        a0, a1 = max(hit[0], -0.4), min(hit[1], F.L + 0.4)
        if a1 - a0 < 0.05:
            continue
        nseg = max(1, int(math.ceil((a1 - a0) / 0.5)))
        runs = []
        for k in range(nseg):
            sa, sb = a0 + (a1 - a0) * k / nseg, a0 + (a1 - a0) * (k + 1) / nseg
            cs = [column(nm, *F.xy(min(max(x, sa + 0.02), sb - 0.02), W_PROBE)) for x in (sa, (sa + sb) / 2, sb)]
            cs = [c for c in cs if c]
            if not cs:
                continue
            lo = math.ceil(max(c[0] for c in cs) * 20) / 20
            hi = math.floor(min(c[1] for c in cs) * 20) / 20
            if hi - lo < 0.05:
                continue
            if runs and abs(runs[-1][1] - sa) < 1e-6 and runs[-1][2] == lo and runs[-1][3] == hi:
                runs[-1][1] = sb
            else:
                runs.append([sa, sb, lo, hi])
        F.cover += [tuple(r) for r in runs]


def exposed(F):
    for i in range(int(F.L / 0.4) + 1):
        a = min(F.L - 0.05, 0.05 + 0.4 * i)
        tp = F.top(a)
        z = F.zb + 1.0
        while z < tp - 0.05:
            if not F.covered(a, z):
                return True
            z += 0.4
        if not F.covered(a, tp - 0.06):
            return True
    return False


FACES = [F for F in FACES if exposed(F)]
# level parapets (REVIEW FIX 3): the skin, fascia and coping of these faces run level at the parapet top, above the roof
for F in FACES:
    if F.ob in PARAPET and F.side in ("S", "W"):
        F.prof_roof = F.prof
        F.prof = [(0.0, PARAPET[F.ob]), (F.L, PARAPET[F.ob])]
# convex-corner extensions: a face extends its far end by T when the next face of the same object has a skin
for F in FACES:
    end = F.xy(F.L)
    for G in FACES:
        if G is not F and G.ob == F.ob and math.hypot(G.p0[0] - end[0], G.p0[1] - end[1]) < 0.02:
            if F.t[0] * G.t[0] + F.t[1] * G.t[1] < 0.999:
                F.ext1 = T
FACE_BY = {}
for F in FACES:
    FACE_BY.setdefault((F.ob, F.side), F)
SIBS = {}
for F in FACES:
    SIBS.setdefault((F.ob, F.side), []).append(F)


def pick(F, c):
    """the face of F's object and side whose s-range holds building-frame coordinate c"""
    for G in SIBS.get((F.ob, F.side), [F]):
        if 0.0 <= G.s_of(c) <= G.L:
            return G
    return F

# ------------------------------------------------------------------------------------------------ bands
CH_PORCH = {"M_CH_PorchW", "M_CH_PorchW2", "M_CH_PorticoPorch", "M_CH_LowE_S", "M_CH_LowE_N", "M_CH_SouthPorch"}
Z_N_WHITE = 53.30            # north block: white top storey above this (Street View Jul 2017)
Z_VEST_AWN = 55.50           # SE vestibule: white glazed walls below, dark rounded awning above (REVIEW FIX 5)
Z_PORCH_BASE = 52.95         # porch fronts: concrete foundation below the floor line (REVIEW FIX 4: the DEM dips
                             # ~2 m along the south front, where the real beds sit at the drive-court level)


def bands(F):
    nm = F.ob
    if not CLUB(nm) and nm != "M_Bridge":
        return [(-1e9, 1e9, WHITE if nm == "M_LowNE" else BRICK)]
    if nm in CH_PORCH:
        zf = 55.25 if nm in ("M_CH_PorchW", "M_CH_PorchW2") else 55.85
        if nm == "M_CH_SouthPorch":
            return [(-1e9, Z_VEST_AWN, WHITE), (Z_VEST_AWN, 1e9, MEMB)]
        base = [(-1e9, Z_PORCH_BASE, CONC)] if F.side == "S" or (nm == "M_CH_PorchW" and F.side == "W") else []
        return base + [(Z_PORCH_BASE if base else -1e9, zf, GREEN), (zf, 1e9, WHITE)]
    if nm in ("M_CH_Main", "M_CH_MainW", "M_CH_MainE"):
        return [(-1e9, 59.25, GREEN), (59.25, 1e9, WHITE)] if nm != "M_CH_Main" or F.side in ("N", "S") else \
            [(-1e9, 1e9, GREEN)]
    if nm == "M_CH_PorticoRoof":
        return [(-1e9, Z_TYMP, WHITE), (Z_TYMP, 1e9, GREEN)]
    if nm in ("M_CH_NorthA", "M_CH_NorthB", "M_CH_Step"):
        return [(-1e9, Z_N_WHITE, GREEN), (Z_N_WHITE, 1e9, WHITE)]
    if nm in ("M_CH_Pent1", "M_CH_Pent2"):
        return [(-1e9, 1e9, WHITE)]
    zt = F.zt_max
    return [(-1e9, zt - 0.30, GREEN), (zt - 0.30, 1e9, WHITE)]


def mat_at(F, z):
    for z0, z1, m in bands(F):
        if z0 <= z < z1:
            return m
    return bands(F)[-1][2]


# ------------------------------------------------------------------------------------------------ openings
WIN_N = [0]
REJECT = []
ENTR = {}


def frame_sticks(mb, F, a0, a1, z0, z1, w, m=WHITE, fw=0.07, dp=0.06):
    mf = F.mapf
    mb.box(mf, a0, a1, w, w + dp, z0, z0 + fw, m, "FT")
    mb.box(mf, a0, a1, w, w + dp, z1 - fw, z1, m, "FD")
    mb.box(mf, a0, a0 + fw, w, w + dp, z0 + fw, z1 - fw, m, "FR")
    mb.box(mf, a1 - fw, a1, w, w + dp, z0 + fw, z1 - fw, m, "FL")


def muntins(mb, F, a0, a1, z0, z1, w, cols, rows, m=WHITE, bw=0.03):
    mf = F.mapf
    for k in range(1, cols):
        x = a0 + (a1 - a0) * k / cols
        mb.box(mf, x - bw / 2, x + bw / 2, w, w + 0.03, z0, z1, m, "FLR")
    for k in range(1, rows):
        z = z0 + (z1 - z0) * k / rows
        mb.box(mf, a0, a1, w, w + 0.03, z - bw / 2, z + bw / 2, m, "FTD")


def fits(F, a0, a1, z0, z1):
    if a0 < 0.15 or a1 > F.L - 0.15 or z0 < F.zb + 0.1:
        return False
    if z1 > min(F.top(a0), F.top(a1)) - 0.20:
        return False
    for h in F.cover:
        if a0 < h[1] + 0.1 and a1 > h[0] - 0.1 and z0 < h[3] + 0.1 and z1 > h[2] - 0.1:
            return False
    return all(not (a0 < h[1] and a1 > h[0] and z0 < h[3] and z1 > h[2]) for h in F.holes)


def opening(F, c, wd, z0, z1, kind="dh", cols=3, rows=2, sill=True, casing=None, transom=None, leaves=2,
            key=None, frac=False, back=0.0):
    """Recessed opening in face F centred on building-frame coordinate c (or fraction of L when frac)."""
    F = F if frac else pick(F, c)
    sc = c * F.L if frac else F.s_of(c)
    a0, a1 = sc - wd / 2, sc + wd / 2
    if not fits(F, a0, a1, z0, z1):
        REJECT.append((F.ob, F.side, round(c, 2), z0, z1))
        return None
    F.holes.append((a0, a1, z0, z1, back))
    club = CLUB(F.ob) or F.ob == "M_Bridge"
    casing = club if casing is None else casing
    gl = B(f"F_{F.side}_Glass", f"FACADE_{F.side}")
    det = B(f"F_{F.side}_WindowDetail", "WINDOW_DETAIL", collide=False)
    mf = F.mapf
    w = GW + back
    if kind in ("dh", "fixed", "screen", "lunette"):
        WIN_N[0] += 1
        gl.face(mf, [(a0, w, z0), (a1, w, z0), (a1, w, z1), (a0, w, z1)], (0, 1, 0), GLASS)
        frame_sticks(det, F, a0, a1, z0, z1, w)
        if kind == "dh":
            zm = (z0 + z1) / 2
            det.box(mf, a0, a1, w, w + 0.07, zm - 0.03, zm + 0.03, WHITE, "FTD")
            if cols > 1 or rows > 1:
                muntins(det, F, a0, a1, z0, zm, w + 0.01, cols, rows)
                muntins(det, F, a0, a1, zm, z1, w + 0.01, cols, rows)
        elif kind == "fixed":
            if transom:
                det.box(mf, a0, a1, w, w + 0.07, transom - 0.04, transom + 0.04, WHITE, "FTD")
            if cols > 1 or rows > 1:
                muntins(det, F, a0, a1, z0, transom or z1, w + 0.01, cols, rows)
        if sill:
            sm = WHITE if club else CONC
            det.box(mf, a0 - 0.06, a1 + 0.06, T - 0.03, T + 0.05, z0 - 0.07, z0 + 0.012, sm, "FTDLR")
        if casing:
            cw = 0.10
            det.box(mf, a0 - cw, a1 + cw, T, T + 0.03, z1, z1 + cw + 0.04, WHITE, "FTDLR")
            det.box(mf, a0 - cw, a0, T, T + 0.03, z0, z1, WHITE, "FLR")
            det.box(mf, a1, a1 + cw, T, T + 0.03, z0, z1, WHITE, "FLR")
    return sc


def door(F, c, wd, sill, head, kind="french", leaves=2, name=None, frac=False, transom=None, pad=True):
    F = F if frac else pick(F, c)
    sc = c * F.L if frac else F.s_of(c)
    a0, a1 = sc - wd / 2, sc + wd / 2
    if not fits(F, a0, a1, sill + 0.11, head):
        print("DOOR DOES NOT FIT", F.ob, F.side, name, round(sc, 2), sill, head)
        return None
    F.holes.append((a0, a1, sill, head, 0.0))
    dr = B("F_Doors", "ENTRANCES")
    dd = B(f"F_{F.side}_DoorDetail", "DOOR_DETAIL", collide=False)
    gl = B(f"F_{F.side}_Glass", f"FACADE_{F.side}")
    mf = F.mapf
    w = GW
    lh = transom if transom else head
    if kind == "garage":                                          # white sectional panel door, a row of lites
        dr.face(mf, [(a0, w, sill), (a1, w, sill), (a1, w, lh), (a0, w, lh)], (0, 1, 0), WHITE)
        for k in range(1, 4):
            z = sill + (lh - sill) * k / 4
            dd.box(mf, a0, a1, w, w + 0.025, z - 0.015, z + 0.015, WHITE, "FTD")
        zl0 = sill + (lh - sill) * 0.75 + 0.08
        nl = 4
        for k in range(nl):
            x0 = a0 + 0.12 + (a1 - a0 - 0.24) * k / nl + 0.04
            x1 = a0 + 0.12 + (a1 - a0 - 0.24) * (k + 1) / nl - 0.04
            dd.box(mf, x0, x1, w, w + 0.02, zl0, zl0 + 0.32, GLASS, "F")
        frame_sticks(dd, F, a0, a1, sill, head, w, fw=0.09)
    elif kind == "french":                                        # glazed leaves with muntins
        gl.face(mf, [(a0, w, sill), (a1, w, sill), (a1, w, lh), (a0, w, lh)], (0, 1, 0), GLASS)
        for k in range(leaves):
            la0, la1 = a0 + (a1 - a0) * k / leaves, a0 + (a1 - a0) * (k + 1) / leaves
            frame_sticks(dd, F, la0, la1, sill, lh, w, fw=0.09)
            dd.box(mf, la0 + 0.09, la1 - 0.09, w, w + 0.05, sill + 0.09, sill + 0.32, WHITE, "FT")    # kick rail
            muntins(dd, F, la0 + 0.09, la1 - 0.09, sill + 0.32, lh - 0.09, w + 0.01, 2, 5)
        # solid leaf strip for the collider (a door is closed): thin white plane just behind the glass
        dr.face(mf, [(a0, w - 0.02, sill), (a1, w - 0.02, sill), (a1, w - 0.02, lh), (a0, w - 0.02, lh)], (0, 1, 0), WHITE)
    else:                                                         # panel door with a glazed upper half
        dr.face(mf, [(a0, w, sill), (a1, w, sill), (a1, w, lh), (a0, w, lh)], (0, 1, 0), WHITE if kind == "panel" else GREEN)
        for k in range(leaves):
            la0, la1 = a0 + (a1 - a0) * k / leaves, a0 + (a1 - a0) * (k + 1) / leaves
            dd.box(mf, la0 + 0.15, la1 - 0.15, w, w + 0.02, sill + 1.15, lh - 0.2, GLASS, "F")
            frame_sticks(dd, F, la0, la1, sill, lh, w, fw=0.08)
            hx = la1 - 0.12 if k == 0 else la0 + 0.12
            dd.box(mf, hx - 0.02, hx + 0.02, w + 0.04, w + 0.09, sill + 0.95, sill + 1.1, UNIT, "FLRTD")
    if transom:
        gl.face(mf, [(a0, w, lh), (a1, w, lh), (a1, w, head), (a0, w, head)], (0, 1, 0), GLASS)
        dd.box(mf, a0, a1, w, w + 0.07, lh - 0.04, lh + 0.04, WHITE, "FTD")
        frame_sticks(dd, F, a0, a1, lh, head, w)
    if CLUB(F.ob):
        cw = 0.12
        dd.box(mf, a0 - cw, a1 + cw, T, T + 0.04, head, head + cw + 0.06, WHITE, "FTDLR")
        dd.box(mf, a0 - cw, a0, T, T + 0.04, sill, head, WHITE, "FLR")
        dd.box(mf, a1, a1 + cw, T, T + 0.04, sill, head, WHITE, "FLR")
    if pad:                                                       # threshold landing out to grade (collides)
        g = min(F.grade(x, 0.8) for x in (a0, sc, a1))
        ap = B("F_Approach", "APPROACH")
        ap.box(mf, a0 - 0.35, a1 + 0.35, 0.0, T + 1.3, min(g, sill) - 0.4, sill, CONC, "FLRT")
        # steps down where the grade falls away from the landing (risers <= 0.18, the last one <= 0.28)
        z, w0, nst = sill, T + 1.3, 0
        while nst < 8:
            gmin = min(F.grade(x, w0 + 0.3) for x in (a0 - 0.35, sc, a1 + 0.35))
            if z - gmin <= 0.28:
                break
            z -= 0.18
            ap.box(mf, a0 - 0.35, a1 + 0.35, w0, w0 + 0.3, gmin - 0.4, z, CONC, "FLRT")
            w0 += 0.3
            nst += 1
    if name:
        ENTR[name] = {"face": f"{F.ob}/{F.side}", "world": F.world(sc, T), "sill": round(sill, 2),
                      "grade_out": round(F.grade(sc, 2.0), 2), "width": wd, "kind": kind}
    return sc


def sill_in(F, c, wd):
    """sill that clears the DEM in the door reveal and just outside it (REVIEW FIXES 6, 7)"""
    G = pick(F, c)
    sc = G.s_of(c)
    return max(G.grade(a, w) for a in (sc - wd / 2, sc, sc + wd / 2) for w in (0.0, 0.2, 0.4, 0.6)) + 0.03


def louver(F, c, wd, z0, z1, m=WHITE):
    sc = F.s_of(c)
    det = B(f"F_{F.side}_WindowDetail", "WINDOW_DETAIL", collide=False)
    mf = F.mapf
    det.box(mf, sc - wd / 2, sc + wd / 2, T, T + 0.04, z0, z1, m, "FTDLR")
    n = 5
    for k in range(n):
        z = z0 + 0.1 + (z1 - z0 - 0.2) * (k + 0.5) / n
        det.box(mf, sc - wd / 2 + 0.08, sc + wd / 2 - 0.08, T + 0.04, T + 0.09, z - 0.03, z + 0.03, m, "FTD")


def row(F, cs, wd, z0, z1, **kw):
    return [opening(F, c, wd, z0, z1, **kw) for c in cs]


def spaced(c0, c1, n):
    return [c0 + (c1 - c0) * (k + 0.5) / n for k in range(n)]


def face(ob, side):
    return FACE_BY.get((ob, side))


# ================================================================================================ WEST BUILDING
# ---- hall south gable wall (golf-course side): small high windows under the eaves, louvers in the gable peaks
for ob, cs in (("M_HallWest", (596.6, 604.8)), ("M_HallEast", (614.0, 621.6, 627.0))):
    F = face(ob, "S")
    if F:
        row(F, cs, 1.40, 51.00, 51.75, kind="fixed", cols=3, rows=1)
for ob, cr in (("M_HallWest", 601.37), ("M_HallEast", 617.69)):
    for sd in ("S", "N"):
        F = face(ob, sd)
        if F and not F.covered(F.s_of(cr), 56.0):
            louver(F, cr, 1.30, 55.55, 56.55)
# ---- hall west wall: clerestory row over the SW annex / pool deck, a pool-deck door (EST)
F = face("M_HallWest", "W")
if F:
    row(F, (-419.0, -413.0, -401.0, -395.0, -389.0), 1.40, 51.00, 51.75, kind="fixed", cols=3, rows=1)
    g = max(F.grade(F.s_of(v), 1.0) for v in (-400.0, -398.0)) + 0.03
    door(F, -399.0, 1.80, g, g + 2.20, kind="panel", name="hall_W_pool_deck")
# ---- hall north gable: high windows west of block C
F = face("M_HallWest", "N")
if F:
    row(F, (595.0, 599.0), 1.40, 51.00, 51.75, kind="fixed", cols=3, rows=1)
# ---- hall east wall on the drive court: three windows, the corner entrance under the red awning
F = face("M_HallEast", "E")
if F:
    row(F, (-421.0, -416.0, -411.0), 1.10, 49.20, 50.95, kind="dh")
    row(F, (-421.0, -416.0, -411.0, -406.5), 1.40, 51.05, 51.45, kind="fixed", cols=3, rows=1, sill=False)
    # REVIEW FIX 1: sill a little higher than before (47.11 -> 47.20) so the landing under the awning stays near level;
    # the pad is a grade-following apron built with the awning below
    g = max(F.grade(F.s_of(v), 1.0) for v in (-404.0, -402.5)) + 0.12
    door(F, -403.25, 1.70, g, g + 2.15, kind="french", name="west_bldg_main_awning", pad=False)
    HALL_E_DOOR_SILL = g
# ---- SW annex (pool house): glazed doors onto the pool deck, a window on the south
F = face("M_SWAnnex", "W")
if F:
    for k, v in enumerate((-419.6, -415.0, -410.4)):
        g = F.grade(F.s_of(v), 1.0) + 0.03
        door(F, v, 1.80, g, g + 2.20, kind="french", name=f"annex_pool_{k + 1}")
F = face("M_SWAnnex", "S")
if F:
    opening(F, 588.8, 1.10, 47.0, 48.4, kind="dh")
F = face("M_SWAnnex", "N")
if F:
    g = F.grade(F.s_of(588.8), 1.0) + 0.03
    door(F, 588.8, 1.00, g, g + 2.15, kind="panel", leaves=1, name="annex_N")
# ---- north blocks (tennis-court side; grade ~43.6): two-storey brick with stone lintels
F = face("M_NorthBlockA", "N")
if F:
    row(F, (615.6, 619.9, 624.2), 1.10, 45.10, 46.90, kind="dh")
    row(F, (615.6, 619.9, 624.2), 1.10, 48.70, 50.60, kind="dh")
F = face("M_NorthBlockA", "E")
if F:
    row(F, (-383.0, -378.6, -374.2), 1.10, 50.35, 51.95, kind="dh")
F = face("M_NorthBlockC", "N")
if F:
    for z0, z1 in ((45.10, 46.90), (48.70, 50.60), (52.20, 54.00)):
        row(F, (607.2, 611.1), 1.10, z0, z1, kind="dh")
F = face("M_NorthBlockC", "W")
if F:
    for z0, z1 in ((48.70, 50.60), (52.20, 54.00)):
        row(F, (-381.5, -376.2), 1.10, z0, z1, kind="dh")
F = face("M_NorthBlockB", "N")
if F:
    row(F, (628.7, 632.8), 1.10, 45.40, 47.60, kind="dh")
for F in FACES:
    if F.ob == "M_NorthBlockB" and F.side == "NE":
        g = F.grade(F.L / 2, 1.0) + 0.03
        door(F, 0.5, 1.00, g, g + 2.15, kind="panel", leaves=1, frac=True, name="north_block_B_service")
F = face("M_NorthBlockB", "W")
# ---- wing: south front on the drive court (brick, 6/6 windows; basement windows where the drive falls east)
F = face("M_WingPorch", "S")
if F:
    row(F, (637.0, 641.4, 645.8, 650.2, 654.6, 659.0, 663.4), 1.00, 47.45, 48.85, kind="dh")
    row(F, (659.0, 663.4), 1.00, 45.20, 46.30, kind="dh", rows=1)
# ---- wing east gable on the service drive: three garage doors, two windows over them (Street View Jul 2017)
F = face("M_WingEast", "E")
if F:
    for k, v in enumerate((-397.15, -393.85, -390.55)):
        g = min(F.grade(F.s_of(v) + d, 0.8) for d in (-1.2, 0, 1.2)) + 0.02
        door(F, v, 2.70, g, g + 2.30, kind="garage", leaves=1, name=f"garage_{k + 1}", pad=False)
    opening(F, -396.2, 0.95, 47.05, 48.65, kind="dh")
    opening(F, -391.1, 1.10, 46.95, 48.75, kind="dh")
F = face("M_WingEast", "N")
if F:
    row(F, (659.2, 664.2), 1.00, 44.70, 46.10, kind="dh")
    row(F, (659.2, 664.2), 1.00, 47.10, 48.70, kind="dh")
# ---- low NE shed (white-painted, green-trimmed; the lattice stair porch beside the wing gable)
F = face("M_LowNE", "N")
if F:
    row(F, (645.5, 650.0), 1.00, 45.4, 46.9, kind="dh")
# ---- bridge: one window each side
for F in FACES:
    if F.ob == "M_Bridge" and F.L > 4.0:
        opening(F, 0.5, 1.00, 47.35, 48.75, kind="dh", frac=True)

# ================================================================================================ CLUBHOUSE
Z_FLOOR = 53.05              # main floor / porch floor = drive court at the portico (DEM 52.83-52.99)
# ---- second floor south wall (behind the porch-roof balustrade): 6/6 windows, a door onto the portico roof
F = face("M_CH_Main", "S")
if F:
    row(F, (684.6, 687.3, 702.5, 705.6), 0.95, 57.05, 58.85, kind="dh")
    row(F, (691.6, 698.6), 0.95, 56.95, 58.25, kind="dh")              # under the portico ceiling (58.5)
    door(F, 695.0, 1.50, 56.60, 58.25, kind="french", pad=False)
F = face("M_CH_Main", "N")
if F:
    row(F, (684.4, 688.0, 700.6, 704.2), 0.95, 57.20, 58.95, kind="dh")
for sd, cs in (("S", (680.2,)), ("W", (-404.8, -402.2, -398.6))):
    F = face("M_CH_MainW", sd)
    if F:
        row(F, cs, 0.95, 56.95, 58.75, kind="dh")
        row(F, cs, 0.95, 53.80, 55.60, kind="dh")
        row(F, cs, 0.95, 50.30, 51.90, kind="dh")
F = face("M_CH_MainW", "S")
if F:
    for z0, z1 in ((50.30, 51.90), (53.80, 55.60)):
        opening(F, 676.85, 0.80, z0, z1, kind="dh", cols=2)
F = face("M_CH_MainE", "S")
if F:
    opening(F, 710.0, 0.95, 56.95, 58.75, kind="dh")
# ---- portico porch front (behind the columns): French doors (main entrance), tall windows with transoms
F = face("M_CH_PorticoPorch", "S")
if F:
    door(F, 695.0, 1.90, Z_FLOOR + 0.02, 55.70, kind="french", transom=55.10, name="clubhouse_main_portico")
    row(F, (690.9, 692.85, 697.15, 699.1), 1.50, 53.40, 55.70, kind="fixed", cols=1, rows=1, transom=55.10)
# ---- west sun porch: seven tall lights over the green base, the side door to the stair / balustraded ramp
F = face("M_CH_PorchW", "S")
if F:
    row(F, (680.55, 682.15), 1.30, 53.40, 55.10, kind="fixed", cols=1, rows=1, transom=54.75)
    door(F, 678.75, 1.00, Z_FLOOR, 55.05, kind="french", leaves=1, name="clubhouse_west_porch", pad=False)
F = face("M_CH_PorchW2", "S")
if F:
    row(F, spaced(683.35, 689.45, 4), 1.20, 53.40, 55.10, kind="fixed", cols=1, rows=1, transom=54.75)
F = face("M_CH_PorchW", "W")
if F:
    row(F, (-410.0, -407.6), 1.40, 53.40, 54.95, kind="fixed", cols=1, rows=1, transom=54.65)
# ---- east glazed porch / dining wing: tall lights near the portico, multi-pane bays further east
F = face("M_CH_LowE_S", "S")
if F:
    row(F, (701.8, 703.9), 1.50, 53.40, 55.70, kind="fixed", cols=1, rows=1, transom=55.10)
    row(F, (712.6, 714.8, 717.0, 719.2, 721.4, 723.0 - 0.4), 1.80, 53.45, 55.75, kind="fixed", cols=4, rows=3)
for ob in ("M_CH_LowE_S", "M_CH_LowE_N"):
    F = face(ob, "E")
    if F:
        cs = (-410.2, -408.4) if ob == "M_CH_LowE_S" else (-405.6, -403.4, -401.2, -399.0, -396.9)
        row(F, cs, 1.60, 53.45, 55.75, kind="fixed", cols=4, rows=3)
        row(F, cs, 1.00, 50.10, 51.60, kind="dh")
F = face("M_CH_LowE_N", "N")
if F:
    row(F, (714.0, 717.4, 720.8), 1.60, 53.45, 55.75, kind="fixed", cols=4, rows=3)
    row(F, (714.0, 717.4, 720.8), 1.00, 50.10, 51.60, kind="dh")
# ---- south vestibule (glazed, dark rounded awning roof) toward the parking: double door, multi-pane sides
F = face("M_CH_SouthPorch", "S")
if F:
    g = max(F.grade(F.s_of(u), 1.0) for u in (707.2, 708.8))
    # REVIEW FIX 5: white-framed vestibule glazed nearly floor to head over a ~0.5 m white base (pano heading 65)
    door(F, 708.0, 1.70, max(g + 0.03, 52.95), 55.30, kind="french", name="clubhouse_SE_vestibule")
    row(F, (706.17, 709.83), 1.50, 53.45, 55.30, kind="fixed", cols=3, rows=3)
for sd in ("W", "E"):
    F = face("M_CH_SouthPorch", sd)
    if F:
        row(F, spaced(-419.35, -411.7, 4), 1.65, 53.45, 55.30, kind="fixed", cols=4, rows=3)
# ---- north block on Northumberland St: lower level, 6/6 floor, screened sleeping porch, white top storey
F = face("M_CH_NorthB", "N")
FA = face("M_CH_NorthA", "N")
for G in (FA, F):
    if not G:
        continue
    lo, hi = (671.0, 676.0) if G is FA else (676.0, 707.5)
    xs = [x for x in (673.5, 680.4, 686.2, 692.0, 698.0, 704.2) if lo + 0.8 < x < hi - 0.8]
    row(G, xs, 1.20, 45.45, 46.65, kind="dh", rows=1)
    xs = [x for x in (673.5, 677.6, 681.0, 688.0, 691.6, 695.2, 698.8, 702.4, 705.8) if lo + 0.7 < x < hi - 0.7]
    row(G, xs, 1.05, 47.85, 49.75, kind="dh")
    xs = [x for x in spaced(lo, hi, max(1, round((hi - lo) / 1.75))) if lo + 0.6 < x < hi - 0.6]
    row(G, xs, 0.95, 53.85, 55.75, kind="dh", cols=2)
if F:
    sl = sill_in(F, 677.2, 1.00)          # REVIEW FIX 6: was buried 0.35 m (sill 44.71, DEM 45.06 at the wall)
    door(F, 677.2, 1.00, sl, sl + 2.15, kind="panel", leaves=1, name="clubhouse_north_lower_level")
    # screened sleeping porch: bays between posts, dark screens, green rail, green awnings (Street View Jul 2017)
    SP0, SP1 = 50.85, 52.95
    bays = spaced(677.0, 707.0, 8)
    pd = B("F_N_Porch", "PORCH_DETAIL", collide=False)
    for x in bays:
        sc = opening(F, x, 3.40, SP0, SP1, kind="screen", sill=False, casing=False)
        if sc is None:
            continue
        mf = F.mapf
        pd.box(mf, sc - 1.70, sc + 1.70, T - 0.02, T + 0.10, 51.75, 51.85, GREEN, "FTD")          # rail
        pd.box(mf, sc - 1.75, sc + 1.75, T, T + 0.45, 52.50, 52.62, GREEN, "FTDLR")             # awning
        pd.box(mf, sc - 1.75, sc + 1.75, T + 0.40, T + 0.45, 52.15, 52.50, GREEN, "FLR")
for ob, sd, cs in (("M_CH_NorthA", "W", (-398.6, -395.0, -391.4, -387.8)), ("M_CH_NorthB", "E", (-388.6,)),
                   ("M_CH_Step", "N", (709.6, 712.2)), ("M_CH_Step", "E", (-395.2, -392.6))):
    F = face(ob, sd)
    if F:
        for c in cs:            # REVIEW FIX 7: the pane at v -398.6 by the WStep bay sat 0.13 m under the DEM
            opening(F, c, 1.00, 48.70 if (ob, c) == ("M_CH_NorthA", -398.6) else 48.40, 50.20, kind="dh")
        row(F, cs, 1.00, 51.10, 52.85, kind="dh")
        row(F, cs, 0.95, 53.85, 55.75, kind="dh", cols=2)
F = face("M_CH_NorthA", "S")
if F:
    opening(F, 673.5, 0.95, 53.85, 55.75, kind="dh", cols=2)
for ob in ("M_CH_Pent1", "M_CH_Pent2"):
    F = face(ob, "N")
    if F:
        opening(F, 0.5, 1.20, 56.95, 57.95, kind="dh", rows=1, frac=True)
F = face("M_CH_WStep", "W")
if F:
    sc_ = F.L / 2               # REVIEW FIX 7: sill clears the DEM in the reveal (was 48.96 under 49.00-49.15)
    g = max(F.grade(a, w) for a in (sc_ - 0.5, sc_, sc_ + 0.5) for w in (0.0, 0.2, 0.4, 0.6)) + 0.03
    door(F, 0.5, 1.00, g, g + 2.15, kind="panel", leaves=1, frac=True, name="clubhouse_west_service")

# ================================================================================================ skins
STRIP_EPS = 1e-4


def clip_poly(poly, f):
    out = []
    n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]
        fa, fb = f(a), f(b)
        if fa <= 0:
            out.append(a)
        if (fa < 0 < fb) or (fb < 0 < fa):
            t = fa / (fa - fb)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def under_top(F, poly):
    pr = F.prof
    segs = [(pr[k], pr[k + 1]) for k in range(len(pr) - 1)]
    for (a0, z0), (a1, z1) in segs:
        if a1 - a0 < 1e-6:
            continue
        sl = (z1 - z0) / (a1 - a0)
        poly = clip_poly(poly, lambda p, a0=a0, z0=z0, sl=sl: p[1] - (z0 + sl * (p[0] - a0)) - 1e-7)
        if len(poly) < 3:
            return []
    return poly


def skin(F):
    mb = B(f"F_{F.side}_Wall", f"FACADE_{F.side}")
    mf = F.mapf
    holes = [(h[0], h[1], h[2], h[3]) for h in F.holes] + [h[:4] for h in F.cover]
    lo_s, hi_s = -F.ext0, F.L + F.ext1
    zs = {F.zb, F.zt_min, F.zt_max}
    zs |= {z for h in holes for z in (h[2], h[3]) if F.zb < z < F.zt_max}
    zs |= {b for z0, z1, _ in bands(F) for b in (z0, z1) if F.zb < b < F.zt_max}
    zs = sorted(zs)
    for za, zc in zip(zs, zs[1:]):
        if zc - za < 1e-4:
            continue
        cov = sorted((max(h[0], lo_s), min(h[1], hi_s)) for h in holes if h[2] <= za + STRIP_EPS and h[3] >= zc - STRIP_EPS)
        m = mat_at(F, (za + zc) / 2)
        x = lo_s
        for a0, a1 in cov + [(hi_s, hi_s)]:
            if a0 - x > 1e-4:
                poly = under_top(F, [(x, za), (a0, za), (a0, zc), (x, zc)])
                if len(poly) >= 3:
                    mb.face(mf, [(p[0], T, p[1]) for p in poly], (0, 1, 0), m)
            x = max(x, a1)
    for h in F.holes:                                                # reveals back to the massing face
        a0, a1, z0, z1, back = h
        wb = -back if back else 0.0
        m = mat_at(F, (z0 + z1) / 2)
        mb.face(mf, [(a0, wb, z0), (a0, T, z0), (a0, T, z1), (a0, wb, z1)], (1, 0, 0), m)
        mb.face(mf, [(a1, wb, z0), (a1, T, z0), (a1, T, z1), (a1, wb, z1)], (-1, 0, 0), m)
        mb.face(mf, [(a0, wb, z0), (a1, wb, z0), (a1, T, z0), (a0, T, z0)], (0, 0, 1), m)
        mb.face(mf, [(a0, wb, z1), (a1, wb, z1), (a1, T, z1), (a0, T, z1)], (0, 0, -1), m)
    # top cap along the roof line (skipped where another volume covers it) and end caps
    pts = [(lo_s, F.top(lo_s))] + [(a, z) for a, z in F.prof if lo_s < a < hi_s] + [(hi_s, F.top(hi_s))]
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        nseg = max(1, int(math.ceil((a1 - a0) / 1.0)))
        for k in range(nseg):
            sa, sb = a0 + (a1 - a0) * k / nseg, a0 + (a1 - a0) * (k + 1) / nseg
            za_, zb_ = z0 + (z1 - z0) * k / nseg, z0 + (z1 - z0) * (k + 1) / nseg
            if F.covered((sa + sb) / 2, (za_ + zb_) / 2 - 0.03):
                continue
            mb.face(mf, [(sa, 0, za_), (sb, 0, zb_), (sb, T, zb_), (sa, T, za_)], (0, 0, 1), mat_at(F, za_ - 0.01))
    for a, sg in ((lo_s, -1), (hi_s, 1)):
        tp = F.top(a)
        mb.face(mf, [(a, 0, F.zb), (a, T, F.zb), (a, T, tp), (a, 0, tp)], (sg, 0, 0), mat_at(F, tp - 0.01))
    if hasattr(F, "prof_roof"):                                      # inner face of a level parapet, above the roof
        zp = F.prof[0][1]
        bot = [(a, 0.0, z) for a, z in F.prof_roof]
        mb.face(mf, bot + [(F.prof_roof[-1][0], 0.0, zp), (F.prof_roof[0][0], 0.0, zp)], (0, -1, 0), WHITE)


for F in FACES:
    skin(F)

# ================================================================================================ eaves, rakes, copings
EAVE = {}                    # object -> (height, projection beyond the skin, material)
for nm in SOLIDS:
    if nm in CHIMNEYS:
        continue
    if nm.startswith("M_Hall"):
        EAVE[nm] = (0.28, 0.30, METALROOF)
    elif nm == "M_WingPorch":
        EAVE[nm] = (0.22, 0.04, WHITE)          # porch edge sits on the lidar edge: a flush fascia, no overhang
    elif nm.startswith("M_Wing"):
        EAVE[nm] = (0.26, 0.28, WHITE)
    elif nm in ("M_NorthBlockA", "M_NorthBlockB", "M_NorthBlockC", "M_SWAnnex"):
        EAVE[nm] = (0.16, 0.06, CONC)
    elif nm in ("M_CH_Main", "M_CH_MainW", "M_CH_MainE"):
        EAVE[nm] = (0.42, 0.45, WHITE)
    elif nm == "M_CH_PorticoRoof":
        EAVE[nm] = (0.38, 0.28, WHITE)          # raking cornices
    elif nm in ("M_CH_WStep", "M_NorthBlockB"):
        EAVE[nm] = (0.22, 0.04, WHITE if CLUB(nm) else CONC)
    else:
        EAVE[nm] = (0.30, 0.22, WHITE)

cr = B("F_Cornices", "CORNICE_DETAIL", collide=False)
for F in FACES:
    if F.ob == "M_CH_SouthPorch":          # the vestibule gets a rounded awning edge instead (below)
        continue
    h, pj, m = EAVE[F.ob]
    lo_s, hi_s = -F.ext0, F.L + F.ext1 + (pj + T if F.ext1 else 0.0)
    pts = [(lo_s, F.top(lo_s))] + [(a, z) for a, z in F.prof if lo_s < a < hi_s] + [(hi_s, F.top(hi_s))]
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        nseg = max(1, int(math.ceil((a1 - a0) / 1.0)))
        k = 0
        while k < nseg:
            sa = a0 + (a1 - a0) * k / nseg
            zm = z0 + (z1 - z0) * (k + 0.5) / nseg
            am = a0 + (a1 - a0) * (k + 0.5) / nseg
            if F.covered(am, zm - 0.05) or inside_any(*F.xy(am, 0.35), zm + 0.08, skip=(F.ob,)):
                k += 1
                continue
            j = k
            while j + 1 < nseg:
                am2 = a0 + (a1 - a0) * (j + 1.5) / nseg
                zm2 = z0 + (z1 - z0) * (j + 1.5) / nseg
                if F.covered(am2, zm2 - 0.05) or inside_any(*F.xy(am2, 0.35), zm2 + 0.08, skip=(F.ob,)):
                    break
                j += 1
            sb = a0 + (a1 - a0) * (j + 1) / nseg
            za_, zb_ = z0 + (z1 - z0) * k / nseg, z0 + (z1 - z0) * (j + 1) / nseg
            wo = T + pj
            cr.hexa(F.mapf, [(sa, 0.0, za_ - h), (sb, 0.0, zb_ - h), (sb, wo, zb_ - h), (sa, wo, za_ - h)],
                    [(sa, 0.0, za_ + 0.05), (sb, 0.0, zb_ + 0.05), (sb, wo, zb_ + 0.05), (sa, wo, za_ + 0.05)], m)
            k = j + 1

# ================================================================================================ portico
po = B("F_Portico", "PORTICO")
COL_U = (690.0, 693.333, 696.667, 700.0)
COL_V = -413.40
for u in COL_U:
    po.box(ME, u - 0.55, u + 0.55, COL_V - 0.55, COL_V + 0.55, Z_FLOOR - 0.30, Z_FLOOR + 0.32, WHITE, "FBLRT")   # plinth
    po.cyl(ME, u, COL_V, Z_FLOOR + 0.32, Z_FLOOR + 0.50, 0.48, 0.44, WHITE, n=16, caps="T")                       # base torus
    po.cyl(ME, u, COL_V, Z_FLOOR + 0.50, Z_ENT - 0.42, 0.39, 0.33, WHITE, n=16)                                   # shaft
    po.cyl(ME, u, COL_V, Z_ENT - 0.42, Z_ENT - 0.14, 0.36, 0.44, WHITE, n=16, caps="D")                           # capital
    po.box(ME, u - 0.50, u + 0.50, COL_V - 0.50, COL_V + 0.50, Z_ENT - 0.14, Z_ENT, WHITE, "FBLRD")               # abacus
# horizontal cornice of the pediment (front and returns) and the architrave fascia
pd_ = B("F_PorticoCornice", "CORNICE_DETAIL", collide=False)
pd_.box(ME, 689.4 - 0.30, 700.6 + 0.30, -414.2 - 0.46, -407.2, Z_TYMP - 0.26, Z_TYMP, WHITE, "BLRTD")
pd_.box(ME, 689.4 - 0.10, 700.6 + 0.10, -414.2 - 0.25, -407.2, Z_ENT, Z_ENT + 0.30, WHITE, "BLRD")
# fanlight (lunette) in the green tympanum
Fp = face("M_CH_PorticoRoof", "S")
if Fp:
    sc, zc, r = Fp.s_of(695.48), Z_TYMP + 0.42, 0.72
    lu = B("F_Lunette", "WINDOW_DETAIL", collide=False)
    gl = B("F_S_Glass", "FACADE_S")
    n = 10
    arc = lambda rr, w: [(sc + rr * math.cos(math.pi * k / n), w, zc + rr * math.sin(math.pi * k / n)) for k in range(n + 1)]
    outer, inner = arc(r + 0.12, T + 0.06), arc(r, T + 0.06)
    for k in range(n):
        lu.face(Fp.mapf, [outer[k], outer[k + 1], inner[k + 1], inner[k]], (0, 1, 0), WHITE)
    lu.face(Fp.mapf, [(sc - r - 0.12, T + 0.06, zc - 0.08), (sc + r + 0.12, T + 0.06, zc - 0.08),
                      (sc + r + 0.12, T + 0.06, zc), (sc - r - 0.12, T + 0.06, zc)], (0, 1, 0), WHITE)
    gl.face(Fp.mapf, arc(r, T + 0.05), (0, 1, 0), GLASS)
    for k in range(1, 5):
        a = math.pi * k / 5
        lu.hexa(Fp.mapf, [(sc - 0.015, T + 0.07, zc), (sc + 0.015, T + 0.07, zc), (sc + 0.015, T + 0.08, zc), (sc - 0.015, T + 0.08, zc)],
                [(sc + r * math.cos(a) - 0.015, T + 0.07, zc + r * math.sin(a)), (sc + r * math.cos(a) + 0.015, T + 0.07, zc + r * math.sin(a)),
                 (sc + r * math.cos(a) + 0.015, T + 0.08, zc + r * math.sin(a)), (sc + r * math.cos(a) - 0.015, T + 0.08, zc + r * math.sin(a))],
                WHITE, sides="S")
# portico floor: one low step up from the drive court, stone
ap = B("F_Approach", "APPROACH")
# REVIEW FIX 4: a solid plinth down to the lowest DEM under the floor - 0.2 (the DEM dips to ~51 at the porch base)
g_por = min(dem_f(TE, 688.9 + 12.2 * i / 12, -415.05 + 3.5 * j / 4) for i in range(13) for j in range(5))
ap.box(ME, 688.9, 701.1, -415.05, -411.6 + 0.05, min(g_por, Z_FLOOR) - 0.2, Z_FLOOR, CONC, "FBLRT")

# ================================================================================================ balustrades / rails
rl = B("F_Rails", "RAIL_DETAIL", collide=False)


def balustrade(mapf, pts, z_of, h=0.95, post=2.4, bal=0.30, m=WHITE, solid_bal=True):
    """Balustrade along a polyline (frame coords), base z from z_of(u, v)."""
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        L = math.hypot(u1 - u0, v1 - v0)
        if L < 0.2:
            continue
        tu, tv = (u1 - u0) / L, (v1 - v0) / L
        nu, nv = tv, -tu

        def q(a, w, z):
            return (u0 + a * tu + w * nu, v0 + a * tv + w * nv, z)

        def zb(a):
            return z_of(u0 + a * tu, v0 + a * tv)
        za, zc = zb(0.0), zb(L)
        rl.hexa(mapf, [q(0, -0.07, za + h - 0.10), q(L, -0.07, zc + h - 0.10), q(L, 0.07, zc + h - 0.10), q(0, 0.07, za + h - 0.10)],
                [q(0, -0.07, za + h), q(L, -0.07, zc + h), q(L, 0.07, zc + h), q(0, 0.07, za + h)], m)
        rl.hexa(mapf, [q(0, -0.05, za + 0.05), q(L, -0.05, zc + 0.05), q(L, 0.05, zc + 0.05), q(0, 0.05, za + 0.05)],
                [q(0, -0.05, za + 0.15), q(L, -0.05, zc + 0.15), q(L, 0.05, zc + 0.15), q(0, 0.05, za + 0.15)], m)
        npost = max(1, int(round(L / post)))
        for k in range(npost + 1):
            a = L * k / npost
            z0 = zb(a)
            rl.hexa(mapf, [q(a - 0.11, -0.11, z0), q(a + 0.11, -0.11, z0), q(a + 0.11, 0.11, z0), q(a - 0.11, 0.11, z0)],
                    [q(a - 0.11, -0.11, z0 + h + 0.06), q(a + 0.11, -0.11, z0 + h + 0.06), q(a + 0.11, 0.11, z0 + h + 0.06),
                     q(a - 0.11, 0.11, z0 + h + 0.06)], m)
        nb = int(L / bal)
        for k in range(1, nb):
            a = L * k / nb
            z0 = zb(a)
            bw = 0.045
            rl.hexa(mapf, [q(a - bw, -bw, z0 + 0.15), q(a + bw, -bw, z0 + 0.15), q(a + bw, bw, z0 + 0.15), q(a - bw, bw, z0 + 0.15)],
                    [q(a - bw, -bw, z0 + h - 0.10), q(a + bw, -bw, z0 + h - 0.10), q(a + bw, bw, z0 + h - 0.10), q(a - bw, bw, z0 + h - 0.10)],
                    m, sides="S" if solid_bal else "S")


def roof_z(name):
    def f(u, v):
        x, y = to_xy(TE, u, v)
        c = column(name, x, y)
        return c[1] if c else 56.58
    return f


# porch roofs: continuous balustrade across the south front (Street View Jul 2017), and the east porch's east edge
# REVIEW FIX 3: level over the west porch, on its parapet / fascia line (was following the sloped roof, 56.43 -> 57.36)
balustrade(ME, [(677.9, -411.55), (689.4, -411.55)], lambda u, v: Z_PORCH_TOP + 0.04)
balustrade(ME, [(689.4, -411.35), (700.6, -411.35)], lambda u, v: 56.58)
balustrade(ME, [(700.6, -411.35), (705.2, -411.35)], lambda u, v: 56.58)
balustrade(ME, [(710.8, -411.35), (723.55, -411.35), (723.55, -396.3)], lambda u, v: 56.58)
# north block roof: white railing around the street sides (Google 3D)
balustrade(ME, [(671.25, -400.4), (671.25, -386.45), (707.3, -386.45)], lambda u, v: 56.38, h=1.0, bal=2.4)
balustrade(ME, [(707.6, -391.25), (714.0, -391.25), (714.0, -396.5)], lambda u, v: 56.33, h=1.0, bal=2.4)

# ================================================================================================ approaches
# west sun-porch side door: landing at the floor level, straight stair down west along the porch front, balustrades
door_u = 678.75
LAND = (676.6, 679.6, -413.55, -411.5)
ap.box(ME, LAND[0], LAND[1], LAND[2], LAND[3], dem_f(TE, 678.0, -412.5) - 0.4, Z_FLOOR, CONC, "FBLRT")
u_top = LAND[0]
# REVIEW FIX 2: the flight now starts right at the landing edge (the old loop left a 0.30 m slot under the nosing), and
# its foot is the LOWEST DEM across the flight width, so the first riser is <= 0.18 on every lane (was 0.38)
g_foot = min(dem_f(TE, u_top - 3.5 + du, v) for du in (-0.6, -0.3, 0.0, 0.3, 0.6) for v in (-411.65, -412.5, -413.45))
nr = max(1, int(math.ceil((Z_FLOOR - g_foot) / 0.18)))
rise = (Z_FLOOR - g_foot) / nr
tread = 0.28
for k in range(1, nr):
    zt = Z_FLOOR - k * rise
    ua = u_top - (k - 1) * tread
    ap.box(ME, ua - tread, ua + (0.02 if k == 1 else 0.0), -413.45, -411.65, g_foot - 0.4, zt, CONC, "FBLRT")
u_foot = u_top - (nr - 1) * tread
stair_z = lambda u, v: Z_FLOOR - max(0.0, min(nr - 1, (u_top - u) / tread)) * rise
balustrade(ME, [(u_foot, -413.45), (u_top, -413.45), (LAND[1], -413.45)],
           lambda u, v: stair_z(u, v) if u < u_top else Z_FLOOR)
ENTR["clubhouse_west_porch"]["stair"] = {"risers": nr, "rise": round(rise, 3), "foot_world": [round(c, 2) for c in to_xy(TE, u_foot, -412.5)],
                                          "foot_grade": round(g_foot, 2)}
# bridge: brick pier under its wing end
br = B("F_Bridge_Pier", "APPROACH")
gp = dem_f(TW, 669.4, -400.9)
br.box(MW, 668.7, 670.1, -401.7, -400.2, gp - 0.4, Z_BRIDGE_BOT, BRICK, "FBLRT")

# ================================================================================================ red awning (corner entrance)
aw = B("F_Awning", "AWNING_DETAIL", collide=False)
# REVIEW FIX 1. The lidar has the awning sloping down EAST from the hall wall (49.65 at u 631.5 -> ~49.0 at u 634.5).
# It is raised so the 1.8 m player clears its valance from every side: roof 49.90 at the hall wall -> 49.65 at the
# outer (east) edge, valance 0.20 deep (bottom >= 49.45, >= 2.0 m over all grade under its edges). A red side panel
# closes it down onto the wing-porch fascia (49.30) on the north.
AW_U0, AW_U1, AW_V0, AW_V1 = 630.18, 634.8, -404.9, -401.85
AW_ZW, AW_ZE, AW_TH, AW_VAL = 49.90, 49.65, 0.08, 0.20
awz = lambda u: AW_ZW + (AW_ZE - AW_ZW) * (u - AW_U0) / (AW_U1 - AW_U0)
aw.hexa(MW, [(AW_U0, AW_V0, AW_ZW - AW_TH), (AW_U1, AW_V0, AW_ZE - AW_TH), (AW_U1, AW_V1, AW_ZE - AW_TH), (AW_U0, AW_V1, AW_ZW - AW_TH)],
        [(AW_U0, AW_V0, AW_ZW), (AW_U1, AW_V0, AW_ZE), (AW_U1, AW_V1, AW_ZE), (AW_U0, AW_V1, AW_ZW)], RED)
aw.hexa(MW, [(AW_U0, AW_V0 - 0.03, AW_ZW - AW_VAL), (AW_U1, AW_V0 - 0.03, AW_ZE - AW_VAL), (AW_U1, AW_V0, AW_ZE - AW_VAL),
             (AW_U0, AW_V0, AW_ZW - AW_VAL)],
        [(AW_U0, AW_V0 - 0.03, AW_ZW), (AW_U1, AW_V0 - 0.03, AW_ZE), (AW_U1, AW_V0, AW_ZE), (AW_U0, AW_V0, AW_ZW)], RED)   # S valance
aw.box(MW, AW_U1, AW_U1 + 0.03, AW_V0 - 0.03, AW_V1, AW_ZE - AW_VAL, AW_ZE, RED, "FBLRTD")                       # E valance
aw.face(MW, [(AW_U0, AW_V1, 49.28), (AW_U1, AW_V1, 49.28), (AW_U1, AW_V1, AW_ZE - AW_TH), (AW_U0, AW_V1, AW_ZW - AW_TH)],
        (0, -1, 0), RED)                                                                                       # N side panel
for u, v in ((AW_U1 - 0.06, AW_V0 + 0.06), (AW_U0 + 0.30, AW_V0 + 0.06)):
    aw.cyl(MW, u, v, dem_f(TW, u, v) - 0.1, awz(u) - AW_TH, 0.04, 0.04, UNIT, n=6)
# apron under the awning: a heightfield on the grade (DEM + 0.05), held at the sill in the 1.2 m landing in front of
# the door, with a skirt down into the terrain on its open edges (was a flat 47.11 slab 0.93 m over the grade on the
# east and 0.3 m under it on the south-west)
sill_aw = HALL_E_DOOR_SILL if "HALL_E_DOOR_SILL" in globals() else dem_f(TW, 630.5, -403.25) + 0.05
PU0, PU1, PV0, PV1 = AW_U0, AW_U1 + 0.25, AW_V0 - 0.45, AW_V1
NU_, NV_ = 12, 8


def apron_z(u, v):
    g = dem_f(TW, u, v) + 0.05
    if u - AW_U0 <= 1.2 and abs(v + 403.25) <= 1.2:
        return max(g, sill_aw)
    return g


apron = B("F_Apron", "APPROACH")
grid_ = [[(PU0 + (PU1 - PU0) * i / NU_, PV0 + (PV1 - PV0) * j / NV_) for i in range(NU_ + 1)] for j in range(NV_ + 1)]
gz = [[apron_z(*p) for p in rw] for rw in grid_]
for j in range(NV_):
    for i in range(NU_):
        q = [(grid_[j][i], gz[j][i]), (grid_[j][i + 1], gz[j][i + 1]), (grid_[j + 1][i + 1], gz[j + 1][i + 1]), (grid_[j + 1][i], gz[j + 1][i])]
        apron.face(MW, [(p[0], p[1], z) for p, z in q], (0, 0, 1), CONC)
edges = [([grid_[0][i] for i in range(NU_ + 1)], [gz[0][i] for i in range(NU_ + 1)], (0, -1, 0)),
         ([grid_[j][NU_] for j in range(NV_ + 1)], [gz[j][NU_] for j in range(NV_ + 1)], (1, 0, 0)),
         ([grid_[NV_][i] for i in range(NU_ + 1)], [gz[NV_][i] for i in range(NU_ + 1)], (0, 1, 0))]
for pts, zs, nrm in edges:
    for k in range(len(pts) - 1):
        (u0_, v0_), (u1_, v1_) = pts[k], pts[k + 1]
        apron.face(MW, [(u0_, v0_, zs[k] - 0.35), (u1_, v1_, zs[k + 1] - 0.35), (u1_, v1_, zs[k + 1]), (u0_, v0_, zs[k])], nrm, CONC)

# ================================================================================================ roofs: caps, units
rf = B("F_RoofDetail", "ROOF_DETAIL", collide=False)
# ridge caps
rf.box(MW, 601.37 - 0.18, 601.37 + 0.18, -423.4 - 0.30, -385.6 + 0.30, 57.60, 57.86, METALROOF, "FBLRT")
rf.box(MW, 617.69 - 0.18, 617.69 + 0.18, -423.4 - 0.30, -385.6 + 0.30, 57.60, 57.86, METALROOF, "FBLRT")
rf.box(MW, 630.0, 653.0, -391.2 - 0.16, -391.2 + 0.16, 53.10, 53.30, SHINGLE, "FBLRT")
rf.box(MW, 653.0, 668.8 + 0.3, -393.55 - 0.16, -393.55 + 0.16, 51.86, 52.06, SHINGLE, "FBLRT")
rf.box(ME, 682.5 - 0.3, 708.2 + 0.3, -401.13 - 0.16, -401.13 + 0.16, 62.98, 63.18, SHINGLE, "FBLRT")
rf.box(ME, 695.48 - 0.16, 695.48 + 0.16, -414.2 - 0.5, -403.6, 62.10, 62.30, SHINGLE, "FBLRT")
# hall standing-seam ribs (every 2.0 m across the four slopes)
for pl, ua, ub in ((NS["HALL_W1"], 592.2, 601.37), (NS["HALL_W2"], 601.37, 608.6), (NS["HALL_E1"], 610.4, 617.69),
                   (NS["HALL_E2"], 617.69, 630.0)):
    zf = lambda u, pl=pl: pl[0] + pl[1] * u
    u = ua + 1.0
    while u < ub - 0.5:
        z = zf(u)
        rf.box(MW, u - 0.03, u + 0.03, -423.4 - 0.25, -385.6 + 0.25, z, z + 0.05, METALROOF, "LRT")
        u += 2.0
# chimney caps and pots
for nm in CHIMNEYS:
    ring = PLAN[nm]
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    th = TE if CLUB(nm) else TW
    c_, s_ = math.cos(th), math.sin(th)
    uv = [(x * c_ + y * s_, -x * s_ + y * c_) for x, y in ring]
    u0, u1 = min(p[0] for p in uv), max(p[0] for p in uv)
    v0, v1 = min(p[1] for p in uv), max(p[1] for p in uv)
    zt = column(nm, sum(xs) / len(xs), sum(ys) / len(ys))[1]
    mf = MW if th == TW else ME
    rf.box(mf, u0 - 0.08, u1 + 0.08, v0 - 0.08, v1 + 0.08, zt - 0.06, zt + 0.10, CONC, "FBLRTD")
    if nm != "M_CH_EastStack":
        for k in (1, 2):
            uc = u0 + (u1 - u0) * k / 3
            rf.cyl(mf, uc, (v0 + v1) / 2, zt + 0.10, zt + 0.45, 0.13, 0.11, BRICK, n=8, caps="T")
# skylights on north block A (teal boxes, Google 3D; lidar bump to 54.2)
for u, v in ((620.6, -376.6),):     # REVIEW FIX 8: one skylight on the lidar bump (54.2); (616.3/623.7, -378.2) had none
    rf.box(MW, u - 0.95, u + 0.95, v - 0.95, v + 0.95, 52.72, 53.10, UNIT, "FBLR")
    rf.hexa(MW, [(u - 0.95, v - 0.95, 53.10), (u + 0.95, v - 0.95, 53.10), (u + 0.95, v + 0.95, 53.10), (u - 0.95, v + 0.95, 53.10)],
            [(u - 0.35, v - 0.35, 53.95), (u + 0.35, v - 0.35, 53.95), (u + 0.35, v + 0.35, 53.95), (u - 0.35, v + 0.35, 53.95)],
            SKY, sides="TS")
# rooftop units (lidar blobs): block B, block C, clubhouse north block (west half), east dining wing
# REVIEW FIX 8, re-read from the DSM (src units list): block B equipment over W u 636.5-642, v -385.5..-380.5 (lidar
# 51.0 west, 50.6 east) and a small unit at (636.6, -376.6); none at (632, -380) (lidar 49.8, removed). Clubhouse north
# block: a mechanical block over E u 673-677.5, v -394..-388.8 (57.4-57.97) plus a unit at (678.2, -388.6); none at
# (683.6, -393.2) (removed). East dining wing: one unit over E u 716.3-720.7, v -401.7..-398.3 (58.1-58.2).
for mf, u, v, a, b, z0, h in ((MW, 637.9, -382.8, 2.6, 5.0, 49.75, 1.15), (MW, 640.6, -383.2, 2.6, 3.6, 49.75, 0.75),
                              (MW, 636.6, -376.6, 1.3, 1.0, 49.75, 0.85),
                              (MW, 609.2, -378.5, 1.4, 1.1, 55.5, 0.9),   # block C
                              (ME, 675.3, -391.3, 4.4, 5.0, 56.38, 1.45), (ME, 673.9, -394.2, 2.2, 2.2, 56.38, 1.10),
                              (ME, 678.2, -388.6, 1.4, 1.2, 56.38, 1.3),
                              (ME, 718.5, -400.0, 4.4, 3.4, 56.58, 1.50)):
    rf.box(mf, u - a / 2, u + a / 2, v - b / 2, v + b / 2, z0, z0 + h, UNIT, "FBLRT")
    rf.box(mf, u - a / 2 + 0.1, u + a / 2 - 0.1, v - b / 2 + 0.1, v + b / 2 - 0.1, z0 + h, z0 + h + 0.12, UNIT, "FBLRT")

# ================================================================================================ SE vestibule awning
# REVIEW FIX 5: dark quarter-round awning roof edge along the vestibule's S end and both eaves (pano heading 65),
# R 0.6 m, 0.30 m proud of the skin, crown 0.15 m over the 56.0 lidar roof; mitred at the two convex corners.
va = B("F_VestibuleAwning", "VESTIBULE_DETAIL", collide=False)
V_R, V_OUT, V_UP, V_N = 0.60, 0.30, 0.15, 7
v_zr = column("M_CH_SouthPorch", *to_xy(TE, 708.0, -415.5))[1]
v_wc, v_zc = T + V_OUT - V_R, v_zr + V_UP - V_R
v_prof = [(v_wc + V_R * math.cos(math.pi / 2 * k / V_N), v_zc + V_R * math.sin(math.pi / 2 * k / V_N)) for k in range(V_N + 1)]
VF = [F for F in FACES if F.ob == "M_CH_SouthPorch"]


def _corner(p):
    return any(math.hypot(G.xy(0.0)[0] - p[0], G.xy(0.0)[1] - p[1]) < 0.05 or
               math.hypot(G.xy(G.L)[0] - p[0], G.xy(G.L)[1] - p[1]) < 0.05 for G in VF if G is not F_)


for F_ in VF:
    lo_c, hi_c = _corner(F_.xy(0.0)), _corner(F_.xy(F_.L))
    alo = (lambda w: -w) if lo_c else (lambda w: 0.0)
    ahi = (lambda w: F_.L + w) if hi_c else (lambda w: F_.L)
    for (w0, z0), (w1, z1) in zip(v_prof, v_prof[1:]):
        nm_ = ((w0 + w1) / 2 - v_wc, 0.0, (z0 + z1) / 2 - v_zc)
        va.face(F_.mapf, [(alo(w0), w0, z0), (ahi(w0), w0, z0), (ahi(w1), w1, z1), (alo(w1), w1, z1)], (0, nm_[0], nm_[2]), MEMB)
    wa, za = v_prof[0]
    va.face(F_.mapf, [(alo(T), T, za), (ahi(T), T, za), (ahi(wa), wa, za), (alo(wa), wa, za)], (0, 0, -1), MEMB)      # soffit
    wb, zb_ = v_prof[-1]
    va.face(F_.mapf, [(alo(wb), wb, v_zr - 0.02), (ahi(wb), wb, v_zr - 0.02), (ahi(wb), wb, zb_), (alo(wb), wb, zb_)], (0, -1, 0), MEMB)
    for a_f, sg, conv in ((alo, -1, lo_c), (ahi, 1, hi_c)):        # flat end caps where it runs into the dining wing
        if conv:
            continue
        pts = [(a_f(w), w, z) for w, z in v_prof] + [(a_f(T), T, za)]
        va.face(F_.mapf, pts, (sg, 0, 0), MEMB)

# ------------------------------------------------------------------------------------------------ emit
for (name, key), (mb, collide) in BUILDERS.items():
    emit(name, mb, key, collide=collide)
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


dg_ = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c_ in [top] + list(top.children):
    t_ = 0
    for o in c_.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg_)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t_ += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c_.name] = t_
    total += t_
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("FACES", len(FACES), sorted({(F.ob, F.side) for F in FACES}))
print("ENTRANCES", json.dumps(ENTR))
print("WINDOWS", WIN_N[0])
print("REJECTED", REJECT)
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
(SRC / "_entrances.json").write_text(json.dumps(ENTR, indent=1))
(SRC / "_plan.json").write_text(json.dumps(PLAN))          # REVIEW FIX 9: the plan after the facade-pass massing edits
bpy.ops.wm.save_mainfile()
