# Pass 3: atrium vault + glass walls, central tower, Forbes high block, penthouses, rooftops of the Tepper Building.
# Run inside Blender after south_west.py and north_east.py:
#   exec(open(r".../blender/reference/tepper/facade_src/core_roofs.py").read(), {"__name__": "__fcr__"})
# Re-runnable: before editing a massing object it keeps a pristine copy (fake-user mesh FCR_orig_<obj>) and
# restores it on every later run (flag "fcr_done"), exactly like north_east.py. The collection
# TEPPER_CORE_ROOFS is cleared and rebuilt on every run.
#
# Conventions are pass 1/2's (south_west.py helper half is executed, not copied): Wall(p0, p1) frames with u along
# the wall, w outward (right of p0->p1), z world; skins are D thick with the outer face on the lidar-true line.
# Vault / roof geometry that is not wall-aligned is built in world space (WB builder below).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

_HERE = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/tepper/facade_src"
_src = open(os.path.join(_HERE, "south_west.py")).read()
exec(_src[:_src.index("# Wall definitions")], globals())      # mat, MB, Wall, skin, cw, fascia, rail, inset_prism, ...

COLL = "TEPPER_CORE_ROOFS"
M = bpy.data.objects
FL = dict(G=-1.5, L1=3.6, L2=9.35, L3=13.84, L4=18.33, L5=22.81, R=27.3)
PAR = 27.9

mat("MAT_PVPanel", (0.035, 0.045, 0.075), 0.18, 0.35)            # rooftop photovoltaic modules (dark blue-black)
mat("MAT_DarkBronze", (0.11, 0.095, 0.08), 0.4, 0.6, update=False)
# Pale aqua fritted glass of the atrium vault, the east Planar fin wall and the atrium west glass (Google 3D
# top-down and obliques; review defect 4). Kept separate from the dark MAT_Glass of the punched windows.
mat("MAT_GlassVault", (0.55, 0.72, 0.70), 0.12, 0.1, cull=False)
OBJS = []

# ------------------------------------------------------------------ grids (same as massing_src/geom.py)
_TH = {"A": 2.6, "B": 62.5}


def _cs(fr):
    t = math.radians(_TH[fr])
    return math.cos(t), math.sin(t)


def toW(fr, u, v):
    c, s = _cs(fr)
    return (u * c - v * s, u * s + v * c)


def fromW(fr, x, y):
    c, s = _cs(fr)
    return (x * c + y * s, -x * s + y * c)


def LN(fr, const, val):
    c, s = _cs(fr)
    if const == "u":
        return toW(fr, val, 0.0), (-s, c)
    return toW(fr, 0.0, val), (c, s)


def isect(l1, l2):
    (px, py), (dx, dy) = l1
    (qx, qy), (ex, ey) = l2
    den = dx * ey - dy * ex
    t = ((qx - px) * ey - (qy - py) * ex) / den
    return (px + t * dx, py + t * dy)


# ------------------------------------------------------------------ vault (lidar fit of massing NOTES 4.5)
VC, ZC, KV = -15.5, 32.40, 0.0096
V_SE_V, V_NW_V = -31.2, 0.42
NBAY = 10                                                  # glazing bays across the span (~3.2 m, imagery)
VK = [V_SE_V + (V_NW_V - V_SE_V) * k / NBAY for k in range(NBAY + 1)]


def vz(v):                                                 # analytic parabola
    return ZC - KV * (v - VC) ** 2


def zf(v):                                                 # faceted (chord) surface actually built
    v = min(max(v, VK[0]), VK[-1])
    for k in range(NBAY):
        if v <= VK[k + 1] + 1e-9:
            t = (v - VK[k]) / (VK[k + 1] - VK[k])
            return vz(VK[k]) + t * (vz(VK[k + 1]) - vz(VK[k]))
    return vz(VK[-1])


def vnormal(v):
    c, s = _cs("B")
    dz = -2 * KV * (v - VC)
    return Vector((dz * s, -dz * c, 1.0)).normalized()     # (-dz*ev, 1), ev = (-s, c)


def vpt(u, v, depth=0.0):
    x, y = toW("B", u, v)
    return Vector((x, y, zf(v))) - vnormal(v) * depth


def vz_xy(x, y):
    return zf(fromW("B", x, y)[1])


FW_N, V_NW, V_SE = LN("A", "v", -2.7), LN("B", "v", V_NW_V), LN("B", "v", V_SE_V)
TB_SW, TB_SE, TB_NE = LN("B", "u", 21.8), LN("B", "v", -10.8), LN("B", "u", 47.55)
NE2 = LN("A", "v", 36.8)          # vault NE end, lidar (massing had B(49.5,-11)->B(55.5,-28.5), ~3.7 m short)
FWNE2 = LN("A", "v", -6.0)        # vault SW gable over the Forbes roof (lidar edge A v -5.9..-6.1, = massing)
AU12 = LN("A", "u", 12.0)
P_A, P_B, P_C = isect(FW_N, V_NW), isect(V_NW, TB_SW), isect(TB_SW, TB_SE)
P_D, P_E, P_F = isect(TB_SE, NE2), isect(NE2, V_SE), isect(V_SE, FWNE2)
P_G, P_H = isect(FWNE2, AU12), isect(AU12, FW_N)
P_TE = isect(TB_SE, TB_NE)                                 # tower E corner on the vault's NW side
VPOLY = [P_A, P_H, P_G, P_F, P_E, P_D, P_C, P_B]          # CCW
FIN0, FIN1 = (40.93, 11.05), (53.77, 35.73)               # east fin wall over the porch (pass 2 hand-off)
U_FIN0, U_FIN1 = fromW("B", *FIN0)[0], fromW("B", *FIN1)[0]
GUT_U = 26.0                                              # wide gutter (lidar 30.2-30.4 to v -32.5) from here NE


def pip(p, poly):
    x, y = p
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def seg_in_poly(a, b, poly):
    a, b = Vector(a), Vector(b)
    ts = [0.0, 1.0]
    d = b - a
    for i in range(len(poly)):
        c, e = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
        f = e - c
        den = d.x * f.y - d.y * f.x
        if abs(den) < 1e-12:
            continue
        t = ((c.x - a.x) * f.y - (c.y - a.y) * f.x) / den
        s = ((c.x - a.x) * d.y - (c.y - a.y) * d.x) / den
        if 0 < t < 1 and -1e-9 <= s <= 1 + 1e-9:
            ts.append(t)
    ts = sorted(ts)
    out = []
    for t0, t1 in zip(ts, ts[1:]):
        if t1 - t0 < 1e-6:
            continue
        pm = a + d * ((t0 + t1) / 2)
        if pip((pm.x, pm.y), poly):
            if out and abs(out[-1][1] - t0) < 1e-9:
                out[-1] = (out[-1][0], t1)
            else:
                out.append((t0, t1))
    return out


def inside_margin(p, poly, m):
    """p inside poly and at least m from every edge."""
    if not pip(p, poly):
        return False
    P = Vector(p)
    for i in range(len(poly)):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
        d = b - a
        t = max(0.0, min(1.0, (P - a).dot(d) / d.length_squared))
        if (a + d * t - P).length < m:
            return False
    return True


def clip_hp(poly, f):
    """Sutherland-Hodgman: keep f(p) >= 0, f linear."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = f(p), f(q)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def hp(fr, coord, val, sign):
    """half-plane sign*(coord - val) >= 0 in grid fr (coord 'u' or 'v')."""
    i = 0 if coord == "u" else 1
    return lambda p: sign * (fromW(fr, p[0], p[1])[i] - val)


# ------------------------------------------------------------------ world-space builder
class WB(MB):
    def fw(s, pts, nrm, m):
        s.face([(p[0], -p[1], p[2]) for p in pts], (nrm[0], -nrm[1], nrm[2]), m)

    def beam(s, p0, p1, up, wd, ht, m, align="bottom", caps=False, bottom=True):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-4:
            return
        d.normalize()
        side = d.cross(Vector(up))
        if side.length < 1e-6:
            side = d.cross(Vector((1, 0, 0)))
        side.normalize()
        upv = side.cross(d).normalized()
        o0, o1 = {"bottom": (0.0, ht), "top": (-ht, 0.0), "center": (-ht / 2, ht / 2)}[align]
        h = wd / 2
        P = lambda p, a, o: p + side * a + upv * o
        a0, b0, c0, d0 = P(p0, -h, o0), P(p0, h, o0), P(p0, h, o1), P(p0, -h, o1)
        a1, b1, c1, d1 = P(p1, -h, o0), P(p1, h, o0), P(p1, h, o1), P(p1, -h, o1)
        s.fw([d0, c0, c1, d1], upv, m)
        if bottom:
            s.fw([a0, b0, b1, a1], -upv, m)
        s.fw([b0, b1, c1, c0], side, m)
        s.fw([a0, a1, d1, d0], -side, m)
        if caps:
            s.fw([a0, b0, c0, d0], -d, m)
            s.fw([a1, b1, c1, d1], d, m)

    def prism(s, ring, z0, z1, mside, mtop=None, mbot=None, skip=()):
        ring = list(ring)
        area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
        if area < 0:
            ring = ring[::-1]
        n = len(ring)
        for i in range(n):
            if i in skip:
                continue
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
            s.fw([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], (y1 - y0, -(x1 - x0), 0), mside)
        if mtop:
            s.fw([(x, y, z1) for x, y in ring], (0, 0, 1), mtop)
        if mbot:
            s.fw([(x, y, z0) for x, y in ring], (0, 0, -1), mbot)


def emit(wall, mb, suffix, coll):
    if not mb.f:
        return None
    name = f"FCR_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll.objects.link(ob)
    ob.matrix_world = wall.M
    OBJS.append(ob)
    return ob


def emitw(name, wb, coll):
    if not wb.f:
        return None
    ob = bpy.data.objects.new("FCR_" + name, wb.mesh("FCR_" + name))
    coll.objects.link(ob)
    OBJS.append(ob)
    return ob


# ------------------------------------------------------------------ window module (pass 2's, shared mesh data)
def nwin_module(W, H, top=0.5):
    key = f"FM_NWin_{W:.2f}x{H:.2f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    g, mw, md = -0.18, 0.035, 0.07
    mb.rect_w(0, W, 0, H, g, 1, "MAT_Glass")
    mb.box(0, mw, g, g + md, 0, H, "MAT_MullionSilver", "FR")
    mb.box(W - mw, W, g, g + md, 0, H, "MAT_MullionSilver", "FL")
    mb.box(0, W, g, g + md, H - 0.06, H, "MAT_MullionSilver", "FD")
    mb.box(0, W, g, g + md, H - top - 0.035, H - top + 0.035, "MAT_MullionSilver", "FTD")
    mb.box(0, W, g, g + md, 0.03, 0.09, "MAT_MullionSilver", "FT")
    mb.box(0, W, -0.20, 0.05, -0.05, 0.03, "MAT_CastStone", "FT")
    mb.face([(0, 0, -0.05), (W, 0, -0.05), (W, 0.05, -0.05), (0, 0.05, -0.05)], (0, 0, -1), "MAT_CastStone")
    return mb.mesh(key)


def wins(wall, coll, holes, u0, n, z_sill, W, H):
    me = nwin_module(W, H)
    ob = bpy.data.objects.new(f"FCR_{wall.name}_win_{u0:.1f}_{z_sill:.1f}", me)
    coll.objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u0, 0, z_sill))
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (W, 0, 0)
    OBJS.append(ob)
    holes.append((u0, u0 + n * W, z_sill, z_sill + H))


def door_pair(mb, u0, w, z0, n=2, dw=0.95, dh=2.45, m="MAT_MullionSilver"):
    for i in range(n + 1):
        a = u0 + i * dw
        mb.box(a - 0.04, a + 0.04, w, w + 0.12, z0, z0 + dh, m, "FLR")
    mb.box(u0 - 0.04, u0 + n * dw + 0.04, w, w + 0.12, z0 + dh - 0.08, z0 + dh, m, "FTD")
    for i in range(n):
        a = u0 + i * dw
        mb.box(a + 0.15, a + 0.18, w + 0.12, w + 0.18, z0 + 0.9, z0 + 1.1, m, "FLR")


def solid_door(mb, u0, z0, dw=1.0, dh=2.4, m="MAT_MetalPanel"):
    """service door in a panel/brick wall: recessed leaf + frame."""
    mb.rect_w(u0, u0 + dw, z0, z0 + dh, -0.08, 1, m)
    mb.box(u0 - 0.06, u0, -0.08, 0.04, z0, z0 + dh + 0.06, "MAT_MullionSilver", "FLR")
    mb.box(u0 + dw, u0 + dw + 0.06, -0.08, 0.04, z0, z0 + dh + 0.06, "MAT_MullionSilver", "FLR")
    mb.box(u0, u0 + dw, -0.08, 0.04, z0 + dh, z0 + dh + 0.06, "MAT_MullionSilver", "FTD")


def louvre(mb, u0, u1, z0, z1, w=0.0, pitch=0.22, m="MAT_MetalPanel"):
    """louvre panel: dark void behind, sloped blades as thin boxes, frame."""
    mb.rect_w(u0, u1, z0, z1, w - 0.12, 1, "MAT_Void")
    z = z0 + 0.08
    while z + 0.1 < z1:
        mb.face([(u0, w - 0.10, z), (u1, w - 0.10, z), (u1, w + 0.02, z + 0.10), (u0, w + 0.02, z + 0.10)],
                (0, 1, -1), m)
        z += pitch
    mb.box(u0 - 0.05, u0, w - 0.12, w + 0.03, z0, z1, m, "FLR")
    mb.box(u1, u1 + 0.05, w - 0.12, w + 0.03, z0, z1, m, "FLR")
    mb.box(u0 - 0.05, u1 + 0.05, w - 0.12, w + 0.03, z1, z1 + 0.05, m, "FTD")
    mb.box(u0 - 0.05, u1 + 0.05, w - 0.12, w + 0.03, z0 - 0.05, z0, m, "FTD")


def panel_seams(mb, u0, u1, z0, z1, sp=1.2, w=0.0):
    cw(mb, u0, u1, z0, z1, g=w, glass=False, sp=sp, md=0.03, mw=0.05, mm="MAT_MullionSilver", ends=False)


def skin_over_vault(wall, ua, ub, ztop, m, roof=None, step=1.0, below=0.15, coping=True):
    """skin whose bottom follows the vault surface along the wall's outer line (above-glass part of a wall)."""
    mb = wall.mb
    n = max(1, int(math.ceil((ub - ua) / step)))
    us = [ua + (ub - ua) * i / n for i in range(n + 1)]
    zb = [vz_xy(*wall.at(u).xy) - below for u in us]
    for i in range(n):
        a, b = us[i], us[i + 1]
        if min(zb[i], zb[i + 1]) >= ztop:
            continue
        mb.face([(a, 0, zb[i]), (b, 0, zb[i + 1]), (b, 0, ztop), (a, 0, ztop)], (0, 1, 0), m)
        if roof is not None:
            mb.face([(a, -D, max(roof, zb[i])), (b, -D, max(roof, zb[i + 1])), (b, -D, ztop), (a, -D, ztop)],
                    (0, -1, 0), m)
    if coping:
        mb.box(ua, ub, -D - 0.03, 0.04, ztop, ztop + 0.07, "MAT_MetalPanel", "FBT")


# ------------------------------------------------------------------ massing edits
def snapshot_restore(names):
    for n in names:
        o = M[n]
        key = "FCR_orig_" + n
        snap = bpy.data.meshes.get(key)
        if o.get("fcr_done"):
            if snap is None:
                continue
            old = o.data
            oname = old.name
            new = snap.copy()
            o.data = new
            bpy.data.meshes.remove(old)
            new.name = oname
            del o["fcr_done"]
        else:
            if snap is not None:
                bpy.data.meshes.remove(snap)
            snap = o.data.copy()
            snap.name = key
            snap.use_fake_user = True


TOWER = [(19.65, 14.35), (31.54, 37.19), (16.67, 44.93), (14.48, 40.72), (10.25, 42.91), (0.56, 24.29)]
HIGHB = [(-26.89, -17.44), (-20.24, -17.14), (-20.18, -18.63), (12.69, -17.14), (12.02, -2.46), (-27.49, -4.25)]
PENTN = [(45.76, 50.33), (54.65, 50.73), (54.05, 63.97), (45.16, 63.56)]
PENTW = [(-47.33, -16.96), (-43.43, -16.79), (-43.73, -10.19), (-47.63, -10.37)]
STAIRT_E = (-50.77, -28.23)
EDITED = ("M_Atrium", "M_AtriumNE_VaultEnd", "M_AtriumNE_EaveStrip", "M_CentralTower", "M_ForbesHighBlock",
          "M_Penthouse_NorthWing", "M_Penthouse_ForbesW", "M_WestStairTower")


def vault_mesh(name):
    """M_Atrium rebuilt: plan VPOLY, faceted parabolic top (NBAY chords), side faces tagged by edge."""
    wb = WB()
    z0 = -1.01
    # boundary with v-crossings; edge tags -> material
    edges = []
    for i in range(len(VPOLY)):
        p, q = VPOLY[i], VPOLY[(i + 1) % len(VPOLY)]
        edges.append((p, q))
    pts = []
    for p, q in edges:
        vp, vq = fromW("B", *p)[1], fromW("B", *q)[1]
        ts = [0.0]
        for vk in VK[1:-1]:
            if (vp - vk) * (vq - vk) < 0:
                ts.append((vk - vp) / (vq - vp))
        # split the V_SE edge at the fin wall ends and the NW edge at the tower corner (material changes)
        for split in (FIN0, FIN1, P_TE):
            sp = Vector(split) - Vector(p)
            d = Vector(q) - Vector(p)
            t = sp.dot(d) / d.length_squared
            if 1e-4 < t < 1 - 1e-4 and (sp - d * t).length < 0.05:
                ts.append(t)
        for t in sorted(ts):
            pts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        um, vm = fromW("B", mx, my)
        am = fromW("A", mx, my)
        if abs(vm - V_SE_V) < 0.05:
            m = "MAT_GlassVault" if U_FIN0 - 0.05 < um < U_FIN1 + 0.05 else "MAT_MetalPanel"
        elif abs(vm - V_NW_V) < 0.05:
            m = "MAT_GlassVault"
        elif abs(um - 21.8) < 0.05:
            m = "MAT_Glass"
        elif abs(vm + 10.8) < 0.05:
            m = "MAT_Glass" if um < 47.55 else "MAT_MetalPanel"
        else:
            m = "MAT_MetalPanel"                            # NE and SW gable ends, faces against the high block
        za, zb = zf(fromW("B", *a)[1]), zf(fromW("B", *b)[1])
        wb.fw([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], zb), (a[0], a[1], za)],
              (b[1] - a[1], -(b[0] - a[0]), 0), m)
    wb.fw([(x, y, z0) for x, y in pts], (0, 0, -1), "MAT_Glass")
    for k in range(NBAY):
        strip = clip_hp(clip_hp(VPOLY, hp("B", "v", VK[k], 1)), hp("B", "v", VK[k + 1], -1))
        if len(strip) >= 3:
            wb.fw([(x, y, zf(fromW("B", x, y)[1])) for x, y in strip], (0, 0, 1), "MAT_GlassVault")
    return wb.mesh(name)


def massing_edits():
    log = []
    snapshot_restore(EDITED)
    o = M["M_Atrium"]
    if not o.get("fcr_done"):
        old = o.data
        oname = old.name
        new = vault_mesh("FCR_tmp_vault")
        o.data = new
        bpy.data.meshes.remove(old)
        new.name = oname
        o.matrix_world = Matrix.Identity(4)
        o["fcr_done"] = True
        log.append("M_Atrium: rebuilt; NE end moved to grid-A v 36.8 (lidar), 10 facets, side faces tagged")
    for n in ("M_AtriumNE_VaultEnd", "M_AtriumNE_EaveStrip"):
        o = M[n]
        if not o.get("fcr_done"):
            for v in o.data.vertices:
                if v.co.z > 27.35:
                    v.co.z = 27.32
            o.data.update()
            o["fcr_done"] = True
            log.append(f"{n}: collapsed to 27.32 (patch of the vault, now part of M_Atrium)")
    for n, ring in (("M_CentralTower", TOWER), ("M_ForbesHighBlock", HIGHB), ("M_Penthouse_NorthWing", PENTN),
                    ("M_Penthouse_ForbesW", PENTW)):
        o = M[n]
        if not o.get("fcr_done"):
            inset_prism(o, [(p, D) for p in ring])
            if n == "M_ForbesHighBlock":
                me = o.data
                if "MAT_MetalPanel" not in [m.name for m in me.materials if m]:
                    me.materials.append(bpy.data.materials["MAT_MetalPanel"])
                mi = [m.name if m else None for m in me.materials].index("MAT_MetalPanel")
                for p in me.polygons:
                    if abs(p.normal.z) < 0.5:
                        p.material_index = mi
            o["fcr_done"] = True
            log.append(f"{n}: all side faces inset {D} m" + (" ; walls -> MAT_MetalPanel" if "High" in n else ""))
    o = M["M_WestStairTower"]
    if not o.get("fcr_done"):
        inset_prism(o, [(STAIRT_E, D)])
        o["fcr_done"] = True
        log.append("M_WestStairTower: east face (above the wing roof) inset 0.3")
    bpy.context.view_layer.update()
    return log


# ================================================================== build
def build():
    tep = bpy.data.collections["TEPPER"]
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        tep.children.link(coll)
    for o in list(coll.objects):
        me = o.data
        bpy.data.objects.remove(o)
        if me and me.users == 0 and not me.name.startswith("FM_"):
            bpy.data.meshes.remove(me)
    OBJS.clear()

    # ---------------------------------------------------------- vault: glazing caps, end bands, eyebrows, gutter
    caps = WB()
    for u in [3.0 * i for i in range(-2, 22)]:                       # cross-span caps every 3.0 m (imagery)
        for k in range(NBAY):
            a, b = toW("B", u, VK[k]), toW("B", u, VK[k + 1])
            for t0, t1 in seg_in_poly(a, b, VPOLY):
                va, vb = VK[k] + t0 * (VK[k + 1] - VK[k]), VK[k] + t1 * (VK[k + 1] - VK[k])
                caps.beam(vpt(u, va), vpt(u, vb), vnormal((va + vb) / 2), 0.11, 0.07, "MAT_WhiteSteel")
    for vk in VK[1:-1]:                                              # longitudinal caps on the facet joints
        a, b = toW("B", -10.0, vk), toW("B", 70.0, vk)
        for t0, t1 in seg_in_poly(a, b, VPOLY):
            ua, ub = -10 + 80 * t0, -10 + 80 * t1
            caps.beam(vpt(ua, vk), vpt(ub, vk), vnormal(vk), 0.08, 0.05, "MAT_MullionSilver")
    emitw("Vault_Caps", caps, coll)

    band = WB()                                                      # opaque metal end bands (imagery: light band)
    for k in range(NBAY):
        strip = clip_hp(clip_hp(VPOLY, hp("B", "v", VK[k], 1)), hp("B", "v", VK[k + 1], -1))
        if len(strip) < 3:
            continue
        for f in ((hp("A", "v", 36.8 - 1.8, 1),),
                  (hp("A", "v", -6.0 + 1.8, -1), hp("A", "u", 12.05, 1))):
            poly = strip
            for g in f:
                poly = clip_hp(poly, g)
            if len(poly) >= 3:
                band.fw([(x, y, zf(fromW("B", x, y)[1]) + 0.05) for x, y in poly], (0, 0, 1), "MAT_MetalPanel")
    emitw("Vault_EndBands", band, coll)

    # gables: NE end (over the north wing roof) and SW end (over the Forbes roof): metal, seams, eyebrow fascia
    for name, p0, p1, zbase in (("Vault_GableNE", P_E, P_D, FL["R"]), ("Vault_GableSW", P_G, P_F, FL["R"])):
        w = Wall(name, p0, p1)
        mb = w.mb
        n = max(2, int(math.ceil(w.L / 0.8)))
        us = [w.L * i / n for i in range(n + 1)]
        zt = [vz_xy(*w.at(u).xy) for u in us]
        for i in range(n):
            a, b = us[i], us[i + 1]
            mb.face([(a, 0.15, zt[i] - 0.55), (b, 0.15, zt[i + 1] - 0.55), (b, 0.15, zt[i + 1] + 0.1),
                     (a, 0.15, zt[i] + 0.1)], (0, 1, 0), "MAT_MetalPanel")
            mb.face([(a, -0.4, zt[i] + 0.1), (b, -0.4, zt[i + 1] + 0.1), (b, 0.15, zt[i + 1] + 0.1),
                     (a, 0.15, zt[i] + 0.1)], (0, 0, 1), "MAT_MetalPanel")
            mb.face([(a, 0.0, zt[i] - 0.55), (b, 0.0, zt[i + 1] - 0.55), (b, 0.15, zt[i + 1] - 0.55),
                     (a, 0.15, zt[i] - 0.55)], (0, 0, -1), "MAT_MetalPanel")
        for i in range(1, n, 1):                                     # vertical standing seams on the gable
            u = us[i]
            if zt[i] - 0.6 > zbase + 0.3:
                mb.box(u - 0.025, u + 0.025, 0.0, 0.04, zbase + 0.3, zt[i] - 0.55, "MAT_MullionSilver", "FLR")
        mb.box(0, w.L, 0.0, 0.10, zbase, zbase + 0.3, "MAT_MetalPanel", "FT")      # base flashing
        emit(w, mb, "Gable", coll)

    # SE eave: gutter along V_SE (wide over the porch / north wing, lidar 30.2-30.4 out to v -32.5)
    g = Wall("Vault_GutterSE", P_F, P_E)
    uc = (Vector(toW("B", GUT_U, V_SE_V)) - Vector(P_F)).length
    for a, b, wd in ((0.0, uc, 0.35), (uc, g.L, 1.30)):
        g.mb.box(a, b, -0.05, wd, 29.62, 30.38, "MAT_MetalPanel", "FTD")
        g.mb.box(a, b, wd - 0.05, wd + 0.03, 30.38, 30.48, "MAT_MetalPanel", "FBT")      # gutter lip
    g.mb.box(uc - 0.03, uc, 0.35, 1.30, 29.62, 30.38, "MAT_MetalPanel", "L")
    g.mb.box(g.L, g.L + 0.03, -0.05, 1.30, 29.62, 30.38, "MAT_MetalPanel", "R")
    g.mb.box(-0.03, 0.0, -0.05, 0.35, 29.62, 30.38, "MAT_MetalPanel", "L")
    # upstand faces along the Forbes part are the M_Atrium side (metal); a raised eave deck at 28.7 beside it
    ud = (Vector(toW("B", 24.0, V_SE_V)) - Vector(P_F)).length
    g.mb.box(0.3, ud, 0.35, 5.0, FL["R"], 28.70, "MAT_MetalPanel", "FLR")
    g.mb.face([(0.3, 0.35, 28.7), (ud, 0.35, 28.7), (ud, 5.0, 28.7), (0.3, 5.0, 28.7)], (0, 0, 1), "MAT_RoofMembrane")
    g.mb.box(0.3, ud, 4.92, 5.04, 28.70, 28.80, "MAT_MetalPanel", "FBT")
    emit(g, g.mb, "Eave", coll)
    # mechanical plenums against the NE gable (lidar 29.2-30.1 at x 30.5-38.3, 30.4 at x 38.3-41.2, y 38.3-40.3);
    # they extend the massing boxes M_RoofMech_08/10 south to the vault end
    pl = WB()
    pl.prism([(30.5, 38.25), (38.3, 38.6), (38.25, 40.5), (30.45, 40.15)], FL["R"], 29.55, "MAT_MetalPanel",
             "MAT_MetalPanel")
    pl.prism([(38.3, 38.6), (41.2, 38.72), (41.15, 39.9), (38.25, 39.8)], FL["R"], 30.35, "MAT_MetalPanel",
             "MAT_MetalPanel")
    emitw("NE_Plenums", pl, coll)

    # NW eave over the atrium west glass: fascia + gutter
    gw = Wall("Vault_GutterNW", P_B, P_A)
    gw.mb.box(0.0, gw.L, -0.05, 0.45, 29.55, 30.40, "MAT_MetalPanel", "FTDLR")
    emit(gw, gw.mb, "Eave", coll)

    # ---------------------------------------------------------- vault structure (white truss arches, imagery)
    st = WB()
    ARCH_U = [3.0 + 6.0 * i for i in range(10)]
    for ua in ARCH_U:
        a, b = toW("B", ua, V_SE_V - 0.5), toW("B", ua, V_NW_V + 0.5)
        for t0, t1 in seg_in_poly(a, b, VPOLY):
            v0 = V_SE_V - 0.5 + t0 * (V_NW_V - V_SE_V + 1.0)
            v1 = V_SE_V - 0.5 + t1 * (V_NW_V - V_SE_V + 1.0)
            v0, v1 = max(v0, V_SE_V + 0.25), min(v1, V_NW_V - 0.25)
            while v0 < v1 and not inside_margin(toW("B", ua, v0 + 0.01), VPOLY, 0.45):
                v0 += 0.05
            while v1 > v0 and not inside_margin(toW("B", ua, v1 - 0.01), VPOLY, 0.45):
                v1 -= 0.05
            if v1 - v0 < 1.0:
                continue
            nodes = [v0] + [v for v in VK if v0 + 0.3 < v < v1 - 0.3] + [v1]
            for i in range(len(nodes) - 1):
                va, vb = nodes[i], nodes[i + 1]
                vm = (va + vb) / 2
                st.beam(vpt(ua, va, 1.15), vpt(ua, vb, 1.15), vnormal(vm), 0.45, 0.40, "MAT_WhiteSteel", "top")
                st.beam(vpt(ua, va, 0.12), vpt(ua, vb, 0.12), vnormal(vm), 0.14, 0.14, "MAT_WhiteSteel", "top")
                st.beam(vpt(ua, va, 0.26), vpt(ua, vm, 1.15), vnormal(vm), 0.09, 0.09,
                        "MAT_WhiteSteel", "center")
                st.beam(vpt(ua, vm, 1.15), vpt(ua, vb, 0.26), vnormal(vm), 0.09, 0.09, "MAT_WhiteSteel", "center")
    for k in range(1, NBAY):                                         # purlins under the longitudinal joints
        vk = VK[k]
        a, b = toW("B", -10.0, vk), toW("B", 70.0, vk)
        for t0, t1 in seg_in_poly(a, b, VPOLY):
            ua, ub = -10 + 80 * t0, -10 + 80 * t1
            ua, ub = ua + 0.3, ub - 0.3
            if ub - ua > 0.5:
                st.beam(vpt(ua, vk, 0.12), vpt(ub, vk, 0.12), vnormal(vk), 0.10, 0.16, "MAT_WhiteSteel", "top")
    for ua, ub in zip(ARCH_U, ARCH_U[1:]):                           # plan bracing between arches
        for k in range(NBAY):
            for (u0, v0), (u1, v1) in (((ua, VK[k]), (ub, VK[k + 1])), ((ua, VK[k + 1]), (ub, VK[k]))):
                p0, p1 = toW("B", u0, v0), toW("B", u1, v1)
                if inside_margin(p0, VPOLY, 0.3) and inside_margin(p1, VPOLY, 0.3):
                    st.beam(vpt(u0, v0, 0.30), vpt(u1, v1, 0.30), vnormal((v0 + v1) / 2), 0.07, 0.07,
                            "MAT_WhiteSteel", "center")
    emitw("Vault_Structure", st, coll)

    # ---------------------------------------------------------- east fin wall over the porch (Pilkington Planar)
    w = Wall("Atrium_EastFin", FIN0, FIN1)
    mb = w.mb
    NC, NR, ZB, ZT = 9, 7, 14.45, 29.62                       # 10 ft x 7 ft 5 in units, 51 ft wall (Pilkington)
    cwid, rh = w.L / NC, (ZT - ZB) / NR
    for i in range(1, NC):
        u = i * cwid
        mb.box(u - 0.015, u + 0.015, 0.0, 0.012, ZB, ZT, "MAT_MullionSilver", "FLR")             # joint
        mb.box(u - 0.025, u + 0.025, -0.60, -0.02, ZB, ZT, "MAT_GlassVault", "FLR")              # glass fin
        for j in range(1, NR):
            z = ZB + j * rh
            mb.box(u - 0.09, u + 0.09, 0.0, 0.035, z - 0.09, z + 0.09, "MAT_MullionSilver", "FTDLR")   # fitting
    for j in range(1, NR):
        z = ZB + j * rh
        mb.box(0, w.L, 0.0, 0.012, z - 0.012, z + 0.012, "MAT_MullionSilver", "FTD")
    mb.box(0, w.L, -0.10, 0.25, 14.14, ZB, "MAT_MetalPanel", "FT")                                  # base flashing
    # roof-level steel truss the fins hang from (interior, seen through the glass)
    TZ0, TZ1, TW = 28.0, 29.45, -0.9
    mb.box(0, w.L, TW - 0.15, TW + 0.15, TZ1 - 0.3, TZ1, "MAT_WhiteSteel", "FBTD")
    mb.box(0, w.L, TW - 0.15, TW + 0.15, TZ0, TZ0 + 0.25, "MAT_WhiteSteel", "FBTD")
    for i in range(NC + 1):
        u = min(max(i * cwid, 0.1), w.L - 0.1)
        mb.box(u - 0.07, u + 0.07, TW - 0.07, TW + 0.07, TZ0 + 0.25, TZ1 - 0.3, "MAT_WhiteSteel", "FBLR")
    emit(w, mb, "CW", coll)
    # inside: curved white balcony fronts of the atrium terraces behind the glass (photo 13), cheap bands
    ib = Wall("Atrium_Balconies", toW("B", U_FIN0 + 4.0, V_SE_V + 7.0), toW("B", U_FIN1 - 4.0, V_SE_V + 7.0))
    for z in (FL["L3"], FL["L4"], FL["L5"]):
        ib.mb.box(0, ib.L, -0.25, 0.0, z - 0.35, z + 1.05, "MAT_WhiteSteel", "FTD")
    emit(ib, ib.mb, "Slabs", coll)

    # ---------------------------------------------------------- atrium west glass (above the L3 podium roof)
    w = Wall("Atrium_WestGlass", P_B, P_A)
    cw(w.mb, 0.0, w.L, 14.22, 29.55, glass=False, sp=1.52, transoms=(16.3, FL["L4"], 20.6, FL["L5"], 25.1, FL["R"]),
       bands=((FL["L4"] - 0.25, FL["L4"] + 0.35, "MAT_SpandrelGlass"), (FL["L5"] - 0.25, FL["L5"] + 0.35,
                                                                        "MAT_SpandrelGlass"),
              (FL["R"] - 0.25, FL["R"] + 0.35, "MAT_SpandrelGlass")), proud=0.03)
    emit(w, w.mb, "CW", coll)

    # ---------------------------------------------------------- central tower
    T = TOWER
    T_SE, T_NE, T_N1, T_N2, T_NW, T_SW = [Wall(n, T[i], T[(i + 1) % 6]) for i, n in
                                          enumerate(("Tower_SE", "Tower_NE", "Tower_N1", "Tower_N2", "Tower_NW",
                                                     "Tower_SW"))]
    TR, TP = 32.82, 33.60                                    # roof, parapet top (lidar 33.5-33.7)
    # NW face toward the field: windows, glazed slot, small top-storey window (Google 3D, heading 117)
    w = T_NW
    h = []
    for f in ("L2", "L3", "L4", "L5"):
        wins(w, coll, h, 1.0, 2, FL[f] + 0.10, 1.40, 2.75)
        wins(w, coll, h, 17.6, 1, FL[f] + 0.10, 1.60, 2.75)
    wins(w, coll, h, 1.0, 2, FL["L1"] + 0.4, 1.40, 2.50)
    wins(w, coll, h, 17.6, 1, FL["L1"] + 0.4, 1.60, 2.50)
    SL = (9.6, 14.4, 4.0, FL["R"] - 0.3)
    h.append(SL)
    h.append((13.7, 14.6, 28.4, 31.7))
    skin(w.mb, 0.0, w.L, 3.5, TP, h, roof=TR)
    cw(w.mb, SL[0], SL[1], SL[2], SL[3], g=-0.15, sp=1.2, transoms=(6.6, 11.6, 16.1, 20.6, 25.0),
       bands=tuple((FL[f] - 0.3, FL[f] + 0.45, "MAT_SpandrelGlass") for f in ("L2", "L3", "L4", "L5")))
    cw(w.mb, 13.7, 14.6, 28.4, 31.7, g=-0.15, sp=0.9)
    emit(w, w.mb, "Skin", coll)
    # SW face: above L2 podium (v 10.72..6.35), above L3 podium (6.35..0.42), above the vault (0.42..-10.8)
    w = T_SW
    h = []
    for f in ("L3", "L4", "L5"):
        wins(w, coll, h, 1.0, 2, FL[f] + 0.10, 1.40, 2.75)
    for f in ("L4", "L5"):
        wins(w, coll, h, 6.0, 2, FL[f] + 0.10, 1.40, 2.75)
    skin(w.mb, 0.0, 4.37, 9.2, TP, h, roof=TR, end_caps=(False, False))
    skin(w.mb, 4.37, 10.30, 14.1, TP, h, roof=TR)
    skin_over_vault(w, 10.30, w.L, TP, "MAT_Brick", roof=TR)
    emit(w, w.mb, "Skin", coll)
    # SE face over the vault: brick strip above the glass, parapet outside the clerestory
    w = T_SE
    CL0, CL1 = 3.10, 16.30                                    # clerestory along u (massing u_B 24.9-38.1)
    skin_over_vault(w, 0.0, w.L, TR, "MAT_Brick", coping=False)
    for a, b in ((0.0, CL0), (CL1, w.L)):
        skin(w.mb, a, b, TR, TP, [], roof=TR)
    emit(w, w.mb, "Skin", coll)
    # top storey over the north wing roof: light metal panels with service doors and louvres (Google 3D 200/225)
    for w, extras in ((T_NE, "ne"), (T_N1, ""), (T_N2, "")):
        h = []
        if extras:
            h += [(7.2, 9.3, FL["R"], FL["R"] + 2.6), (11.0, 15.0, 28.6, 31.4)]
        skin(w.mb, 0.0, w.L, FL["R"] - 0.2, TP, h, m="MAT_MetalPanel", roof=TR,
             end_caps=(False, False))
        panel_seams(w.mb, 0.0, w.L, FL["R"], TP - 0.05)
        if extras:
            solid_door(w.mb, 7.25, FL["R"], dw=1.0)
            solid_door(w.mb, 8.25, FL["R"], dw=1.0)
            louvre(w.mb, 11.0, 15.0, 28.6, 31.4, w=-0.15)
        emit(w, w.mb, "Skin", coll)
    # clerestory monitor on the SE edge (34.38): metal box detail
    cl = [(21.08, 17.10), (27.17, 28.81), (23.89, 30.52), (17.80, 18.81)]
    for i in range(4):
        w = Wall(f"Tower_Clerestory{i}", cl[i], cl[(i + 1) % 4])
        panel_seams(w.mb, 0.0, w.L, TR, 34.38, sp=1.0)
        w.mb.box(-0.06, w.L + 0.06, -0.35, 0.06, 34.38, 34.50, "MAT_MetalPanel", "FBTLR")
        emit(w, w.mb, "Trim", coll)
    # tower roof: two tilted dark panels (Google 3D NW + lidar ribs u_B 38/41.5), units, hatches
    tr = WB()
    for u0, u1 in ((37.4, 38.9), (40.9, 42.4)):
        a0, a1 = toW("B", u0, -5.0), toW("B", u0, 4.0)
        b0, b1 = toW("B", u1, -5.0), toW("B", u1, 4.0)
        lo, hi = TR + 0.25, 34.0
        tr.fw([(a0[0], a0[1], lo), (a1[0], a1[1], lo), (b1[0], b1[1], hi), (b0[0], b0[1], hi)], (0, 0, 1),
              "MAT_PVPanel")
        tr.fw([(b0[0], b0[1], TR), (b1[0], b1[1], TR), (b1[0], b1[1], hi), (b0[0], b0[1], hi)],
              (math.cos(math.radians(62.5)), math.sin(math.radians(62.5)), 0), "MAT_MetalPanel")
        for vv in (-5.0, 4.0):
            p, q = toW("B", u0, vv), toW("B", u1, vv)
            sgn = 1 if vv > 0 else -1
            tr.fw([(p[0], p[1], TR), (q[0], q[1], TR), (q[0], q[1], hi), (p[0], p[1], lo)],
                  (-sgn * math.sin(math.radians(62.5)), sgn * math.cos(math.radians(62.5)), 0), "MAT_MetalPanel")
    for (u0, u1, v0, v1, top) in ((27.0, 28.6, -1.0, 7.0, 34.2), (23.0, 27.0, 1.0, 3.0, 34.1),
                                  (44.0, 45.6, -5.0, -2.0, 34.1), (46.0, 47.0, -6.2, -5.0, 34.8),
                                  (22.4, 23.6, 6.0, 7.2, 34.7)):
        ring = [toW("B", u0, v0), toW("B", u1, v0), toW("B", u1, v1), toW("B", u0, v1)]
        tr.prism(ring, TR, top, "MAT_MetalPanel", "MAT_MetalPanel")
    for (uc, vc) in ((33.0, 6.0), (30.0, -4.0)):                                       # roof hatches
        ring = [toW("B", uc - 0.5, vc - 0.5), toW("B", uc + 0.5, vc - 0.5), toW("B", uc + 0.5, vc + 0.5),
                toW("B", uc - 0.5, vc + 0.5)]
        tr.prism(ring, TR, TR + 0.45, "MAT_MetalPanel", "MAT_MetalPanel")
    emitw("Tower_Roof", tr, coll)

    # ---------------------------------------------------------- Forbes high block (mechanical penthouse)
    HB = HIGHB
    H_S1, H_SN, H_S2, H_E, H_N, H_W = [Wall(n, HB[i], HB[(i + 1) % 6]) for i, n in
                                       enumerate(("HighB_S1", "HighB_SN", "HighB_S2", "HighB_E", "HighB_N",
                                                  "HighB_W"))]
    HR, HP = 32.82, 33.60
    for w in (H_S1, H_SN, H_S2, H_W):
        h = []
        if w is H_S2:                                         # louvre panels / door on the south (Google 3D, h 0)
            h += [(1.2, 4.4, FL["R"] + 0.1, 30.3), (8.3, 11.5, FL["R"] + 0.1, 30.3), (20.7, 23.4, FL["R"] + 0.1, 30.3)]
        skin(w.mb, 0.0, w.L, FL["R"] - 0.2, HP, h, m="MAT_MetalPanel", roof=HR)
        panel_seams(w.mb, 0.0, w.L, FL["R"], HP - 0.05)
        if w is H_S2:
            louvre(w.mb, 1.2, 4.4, FL["R"] + 0.1, 30.3, w=-0.15)
            louvre(w.mb, 8.3, 11.5, FL["R"] + 0.1, 30.3, w=-0.15)
            solid_door(w.mb, 20.7, FL["R"] + 0.1, dw=1.2, dh=2.5)
            solid_door(w.mb, 22.0, FL["R"] + 0.1, dw=1.2, dh=2.5)
        emit(w, w.mb, "Skin", coll)
    # east face: metal over the Forbes roof, above the vault where the vault abuts (A v > -7.5)
    w = H_E
    ue = 11.7                                                 # A v = -6.0 along this face (v runs -17.7 -> -3.0)
    skin(w.mb, 0.0, ue, FL["R"] - 0.2, HP, [], m="MAT_MetalPanel", roof=HR)
    panel_seams(w.mb, 0.0, ue, FL["R"], HP - 0.05)
    skin_over_vault(w, ue, w.L, HP, "MAT_MetalPanel", roof=HR)
    emit(w, w.mb, "Skin", coll)
    # north face: brick, continuing the field elevation, with a vertical slot window (Google 3D, heading 117)
    w = H_N
    ux = (12.02 - (-1.9)) / math.cos(math.radians(2.6))       # x = -1.9: west of it the wing wall is below
    h = [(19.3, 20.2, 28.6, 32.2)]
    skin_over_vault(w, 0.0, ux, HP, "MAT_Brick", roof=HR)
    skin(w.mb, ux, w.L, 27.97, HP, h, roof=HR)
    cw(w.mb, 19.3, 20.2, 28.6, 32.2, g=-0.15, sp=0.9)
    emit(w, w.mb, "Skin", coll)
    # roof: PV rows (lidar A v -11/-14, u -16..-7), small units
    hr = WB()
    for v_hi, v_lo, u0, u1 in ((-10.5, -12.4, -16.4, -7.6), (-13.5, -15.4, -16.4, -6.6)):
        p = [toW("A", u0, v_lo), toW("A", u1, v_lo), toW("A", u1, v_hi), toW("A", u0, v_hi)]
        lo, hi = HR + 0.55, 34.0
        hr.fw([(p[0][0], p[0][1], lo), (p[1][0], p[1][1], lo), (p[2][0], p[2][1], hi), (p[3][0], p[3][1], hi)],
              (0, 0, 1), "MAT_PVPanel")
        hr.fw([(p[0][0], p[0][1], lo - 0.06), (p[1][0], p[1][1], lo - 0.06), (p[1][0], p[1][1], lo),
               (p[0][0], p[0][1], lo)], (0.045, -1, 0), "MAT_MullionSilver")
        for uu in (u0 + 0.3, (u0 + u1) / 2, u1 - 0.3):                 # rack legs
            for vv, top in ((v_lo + 0.2, lo), (v_hi - 0.2, hi - 0.05)):
                c = toW("A", uu, vv)
                hr.prism([(c[0] - 0.05, c[1] - 0.05), (c[0] + 0.05, c[1] - 0.05), (c[0] + 0.05, c[1] + 0.05),
                          (c[0] - 0.05, c[1] + 0.05)], HR, top, "MAT_MullionSilver")
    for (u0, u1, v0, v1, top) in ((-7.4, -5.8, -6.4, -4.8, 34.6), (-15.2, -12.6, -8.3, -6.8, 34.0),
                                  (-0.2, 1.6, -10.4, -8.8, 34.1), (1.8, 3.2, -6.1, -4.7, 33.9)):
        ring = [toW("A", u0, v0), toW("A", u1, v0), toW("A", u1, v1), toW("A", u0, v1)]
        hr.prism(ring, HR, top, "MAT_MetalPanel", "MAT_MetalPanel")
    emitw("HighB_Roof", hr, coll)

    # ---------------------------------------------------------- north-wing penthouse (stair tower top, brick)
    PN = PENTN
    P_S, P_E_, P_N, P_W = [Wall(n, PN[i], PN[(i + 1) % 4]) for i, n in
                           enumerate(("PentN_S", "PentN_E", "PentN_N", "PentN_W"))]
    PR, PP = 31.04, 31.90                                     # roof (lidar 31.0-31.1), parapet (lidar 31.8-31.9)
    for w in (P_S, P_E_, P_W):
        h = []
        if w is P_S:
            h.append((3.6, 5.6, FL["R"], FL["R"] + 2.5))
        skin(w.mb, 0.0, w.L, FL["R"] - 0.2, PP, h, roof=PR)
        if w is P_S:
            solid_door(w.mb, 3.6, FL["R"], dw=1.0)
            solid_door(w.mb, 4.6, FL["R"], dw=1.0)
        emit(w, w.mb, "Skin", coll)
    w = P_N                                                   # stair slot glazing continued from N_NorthE
    s0 = (Vector((54.05, 63.97)) - Vector((51.1, 63.84))).length
    s1 = (Vector((54.05, 63.97)) - Vector((45.9, 63.60))).length
    h = [(s0, s1, FL["R"], 31.35)]
    skin(w.mb, 0.0, w.L, FL["R"], PP, h, roof=PR)
    cw(w.mb, s0, s1, FL["R"], 31.35, g=-0.15, sp=1.3, transoms=(29.2,))
    emit(w, w.mb, "Skin", coll)
    pr = WB()
    pr.prism([(50.0, 51.0), (51.2, 51.05), (51.15, 52.2), (49.95, 52.15)], PR, 32.6, "MAT_MetalPanel",
             "MAT_MetalPanel")
    emitw("PentN_Roof", pr, coll)

    # ---------------------------------------------------------- Forbes west penthouse (fan room): metal, louvres
    PW_ = PENTW
    for i, n in enumerate(("PentW_S", "PentW_E", "PentW_N", "PentW_W")):
        w = Wall(n, PW_[i], PW_[(i + 1) % 4])
        h = [(0.5, w.L - 0.5, 28.2, 31.2)] if i in (0, 2) else [(0.6, 1.6, FL["R"], FL["R"] + 2.4)] if i == 3 else []
        skin(w.mb, 0.0, w.L, FL["R"] - 0.2, 32.45, h, m="MAT_MetalPanel", roof=31.96)
        panel_seams(w.mb, 0.0, w.L, FL["R"], 32.4)
        if i in (0, 2):
            louvre(w.mb, 0.5, w.L - 0.5, 28.2, 31.2, w=-0.15)
        if i == 3:
            solid_door(w.mb, 0.6, FL["R"], dw=1.0)
        emit(w, w.mb, "Skin", coll)
    fan = MB()                                                 # big round exhaust fan on the roof (Google top-down)
    c = (-45.55, -15.2)
    fan.cyl(c[0], -c[1], 1.05, 31.96, 32.55, "MAT_MetalPanel", seg=16)
    ring = [(c[0] + 1.05 * math.cos(2 * math.pi * i / 16), -(c[1] + 1.05 * math.sin(2 * math.pi * i / 16)), 32.55)
            for i in range(16)]
    fan.face(ring, (0, 0, 1), "MAT_Void")
    fan.box(c[0] - 1.05, c[0] + 1.05, -c[1] - 0.04, -c[1] + 0.04, 32.55, 32.62, "MAT_MullionSilver", "FBT")
    fan.box(c[0] - 0.04, c[0] + 0.04, -c[1] - 1.05, -c[1] + 1.05, 32.55, 32.62, "MAT_MullionSilver", "TLR")
    ob = bpy.data.objects.new("FCR_PentW_Fan", fan.mesh("FCR_PentW_Fan"))
    coll.objects.link(ob)
    OBJS.append(ob)

    # ---------------------------------------------------------- SE corner lantern (glass top storey)
    LN_ = [(25.5, -30.22), (38.35, -29.64), (42.32, -22.0), (34.55, -22.36), (33.67, -25.1), (25.28, -25.48)]
    for i in range(6):
        w = Wall(f"Lantern_{i}", LN_[i], LN_[(i + 1) % 6])
        cw(w.mb, 0.0, w.L, FL["R"], 30.42, g=0.0, glass=False, sp=1.6, transoms=(29.55,),
           bands=((29.55, 30.42, "MAT_SpandrelGlass"),), proud=0.02)
        w.mb.box(-0.04, w.L + 0.04, -0.45, 0.06, 30.42, 30.80, "MAT_MetalPanel", "FBTLR")   # coping (lidar 30.7-30.9)
        emit(w, w.mb, "CW", coll)

    # ---------------------------------------------------------- west stair tower: top above the wing roof
    w = Wall("StairT_E", STAIRT_E, (-51.21, -18.54))
    h = [(4.3, 6.3, FL["R"], FL["R"] + 2.5)]
    skin(w.mb, 0.0, w.L, FL["R"] - 0.2, 30.75, h, roof=30.42)
    door_pair(w.mb, 4.35, -0.15, FL["R"], n=2, dw=0.95, dh=2.45)
    w.mb.rect_w(4.3, 6.3, FL["R"], FL["R"] + 2.5, -0.15, 1, "MAT_Glass")
    emit(w, w.mb, "Skin", coll)
    for name, p0, p1, ua, ub in (("StairT_S", (-58.15, -28.87), (-50.76, -28.53), 6.05, None),
                                 ("StairT_N", (-51.23, -18.24), (-58.62, -18.58), 0.0, 1.3)):
        w = Wall(name, p0, p1)
        ub = w.L if ub is None else ub
        h = [(ua, ub, 27.0, 30.75)]
        skin(w.mb, ua, ub, FL["R"] - 0.2, 30.75, h, roof=30.42)
        cw(w.mb, ua, ub, 27.0, 30.42 + 0.45, g=-0.12, sp=1.3, transoms=(FL["R"],),
           bands=((FL["R"] - 0.2, FL["R"] + 0.4, "MAT_SpandrelGlass"),))
        w.mb.box(ua, ub, -D - 0.03, 0.04, 30.75, 30.82, "MAT_MetalPanel", "FBT")
        emit(w, w.mb, "Top", coll)

    # ---------------------------------------------------------- rooftop mechanical: louvred enclosures, ducts
    mech_names = sorted(n for n in M.keys() if n.startswith("M_RoofMech_"))
    for n in mech_names + ["M_NorthWing_MechSpine", "M_ForbesWing_RoofStep", "M_NorthWing_RoofStep_E"]:
        o = M.get(n)
        if o is None:
            continue
        me = o.data
        top = max(me.polygons, key=lambda p: p.normal.z)
        ring = [tuple(me.vertices[i].co.xy) for i in top.vertices]
        zt = me.vertices[top.vertices[0]].co.z
        zb = min(v.co.z for v in me.vertices)
        duct = not n.startswith("M_RoofMech_")
        for i in range(len(ring)):
            w = Wall(f"{n[2:]}_{i}", ring[i], ring[(i + 1) % len(ring)])
            if w.L < 0.3:
                continue
            if duct:                                          # duct runs: flanges every 2 m, top seam
                u = 1.0
                while u < w.L - 0.5:
                    w.mb.box(u - 0.04, u + 0.04, 0.0, 0.05, zb + 0.05, zt + 0.0, "MAT_MullionSilver", "FLR")
                    u += 2.0
                w.mb.box(0.0, w.L, 0.0, 0.05, zt - 0.08, zt, "MAT_MullionSilver", "FTD")
                w.mb.box(0.0, w.L, 0.0, 0.08, zb, zb + 0.25, "MAT_Concrete", "FT")       # curb
            else:                                             # louvred enclosure + cap
                if zt - zb > 0.9 and w.L > 0.8:
                    louvre(w.mb, 0.12, w.L - 0.12, zb + 0.35, zt - 0.15, w=0.14, pitch=0.25)
                w.mb.box(-0.06, w.L + 0.06, -0.06, 0.06, zt, zt + 0.06, "MAT_MetalPanel", "FTD")
            emit(w, w.mb, "Mech", coll)
    # sleepers under the north-wing spine (it stands on supports, Google 3D)

    # ---------------------------------------------------------- green roofs and terraces
    gr = WB()
    # north court (18.65): planter along the north parapet (lidar 19.6), paver path along the walls
    gr.prism([toW("A", 34.9, 60.3), toW("A", 47.6, 60.3), toW("A", 47.6, 61.1), toW("A", 34.9, 61.1)], 18.65, 19.55,
             "MAT_CastStone", "MAT_GreenRoof")
    gr.prism([toW("A", 34.6, 57.25), toW("A", 47.7, 57.25), toW("A", 47.7, 58.2), toW("A", 34.6, 58.2)], 18.65,
             18.72, "MAT_Concrete", "MAT_Concrete")
    # Forbes north terrace (18.64): planters (lidar 19.3-19.5), vent (21.6)
    for ring, top in (([(-36.8, -13.4), (-35.2, -13.3), (-35.3, -11.6), (-36.9, -11.7)], 19.4),
                      ([(-33.6, -11.6), (-31.8, -11.5), (-31.9, -9.9), (-33.7, -10.0)], 19.35),
                      ([(-38.0, -6.4), (-29.0, -6.0), (-29.03, -5.2), (-38.03, -5.6)], 19.5)):
        gr.prism(ring, 18.64, top, "MAT_CastStone", "MAT_GreenRoof")
    gr.prism([(-39.6, -17.3), (-38.2, -17.25), (-38.25, -15.8), (-39.65, -15.85)], 18.64, 21.6, "MAT_MetalPanel",
             "MAT_MetalPanel")
    # Coulter roof (18.65): planters (lidar 19.3-19.4)
    for (cx, cy) in ((-12.2, -30.4), (-9.4, -28.6), (-6.6, -28.2)):
        gr.prism([(cx - 0.7, cy - 0.5), (cx + 0.7, cy - 0.5), (cx + 0.7, cy + 0.5), (cx - 0.7, cy + 0.5)], 18.65, 19.35,
                 "MAT_CastStone", "MAT_GreenRoof")
    emitw("Terraces", gr, coll)
    # Coulter roof guard rail along the prow (lidar ring 19.6-19.8 about 0.8 m inside the fascia)
    COUL = [(-16.50, -34.30), (-14.50, -36.30), (-12.00, -37.20), (-9.00, -35.90), (-6.00, -34.60),
            (-3.00, -33.20), (-0.20, -31.50)]
    for i in range(len(COUL) - 1):
        w = Wall(f"Coulter_Rail{i}", COUL[i], COUL[i + 1])
        rail(w.mb, 0.5 if i == 0 else 0.0, w.L - (0.5 if i == len(COUL) - 2 else 0.0), -0.8, 18.65)
        emit(w, w.mb, "Rail", coll)

    # ---------------------------------------------------------- north court: diagonal west wall (lidar parapet 28.0)
    wd = WB()
    WEDGE = [(32.08, 55.16), (34.40, 55.26), (34.40, 56.00), (31.86, 60.23)]
    wd.prism(WEDGE, 18.60, FL["R"], "MAT_Brick", "MAT_RoofMembrane", skip=(3,))
    emitw("Court_Wedge", wd, coll)
    for name, p0, p1 in (("Court_WedgeDiag", (34.40, 56.00), (31.86, 60.23)),
                         ("Court_WedgeEnd", (34.40, 55.26), (34.40, 56.00))):
        w = Wall(name, p0, p1)
        skin(w.mb, 0.0, w.L, FL["R"], 28.0, [], roof=FL["R"])
        emit(w, w.mb, "Parapet", coll)

    # ---------------------------------------------------------- north stair: landing at the stair-slot door (lidar 6.6)
    yf = lambda x: 63.56 + (x - 45.16) * (65.25 - 63.56) / (82.39 - 45.16)
    ld = WB()
    LRING = [(46.5, yf(46.5)), (52.6, yf(52.6)), (52.6, 66.75), (46.5, 66.75)]
    ld.prism(LRING, 2.4, 6.6, "MAT_CastStone", "MAT_Concrete", skip=(0,))
    ld.prism([(46.5, 66.45), (52.6, 66.45), (52.6, 66.75), (46.5, 66.75)], 6.6, 7.7, "MAT_CastStone", "MAT_CastStone")
    ld.prism([(46.5, yf(46.5) + 0.3), (46.8, yf(46.8) + 0.3), (46.8, 66.45), (46.5, 66.45)], 6.6, 7.7,
             "MAT_CastStone", "MAT_CastStone")
    ld.prism([(46.45, 66.55), (52.65, 66.55), (52.65, 66.8), (46.45, 66.8)], 7.7, 7.76, "MAT_CastStone",
             "MAT_CastStone")
    emitw("N_StairLanding", ld, coll)
    w = Wall("N_SlotDoor", (82.39, 65.25), (45.16, 63.56))
    door_pair(w.mb, 32.75, -0.15, 6.6, n=2, dh=2.5)
    emit(w, w.mb, "Door", coll)

    for o in OBJS:
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = False
    return coll


LOG = massing_edits()
COLL_OBJ = build()
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in COLL_OBJ.objects:
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    ev.to_mesh_clear()
RESULT = {"objects": len(COLL_OBJ.objects), "triangles": tris, "massing_log": LOG,
          "pts": {k: [round(c, 2) for c in p] for k, p in
                  (("A", P_A), ("B", P_B), ("C", P_C), ("D", P_D), ("E", P_E), ("F", P_F), ("G", P_G), ("H", P_H))}}
