# Fixes after the independent review (REVIEW.md, "Fixes after review").
# Run inside Blender after the other passes:
#   massing_src/build.py -> south_west.py -> north_east.py -> core_roofs.py -> fixes.py
#   exec(open(r".../blender/reference/tepper/facade_src/fixes.py").read(), {"__name__": "__fix__"})
# Re-runnable: the collection TEPPER_FIXES is cleared and rebuilt; the two massing meshes it edits are
# snapshotted as fake-user meshes FIX_orig_<object> and restored before the edits are re-applied
# (unless an earlier pass regenerated them, detected by a geometry hash).
#
# What it does (review defect numbers in brackets):
#   [1]  west field-level substructure on S Neville St: retaining wall, curved plaza deck on a round column,
#        loading yard with two roll-up doors, louvre band, louvred doors (terrain is patched to match in
#        data/terrain_patches.json, applied by pipeline/build_terrain.py)
#   [4]  hides the vault structure and atrium balconies (they sit behind opaque glass) from render/export
#   [6]  widens the north roof court north of y 60.2 to the lidar diagonal (34.4,55.3) -> (30.3,62.9)
#   [7]  raised mech deck on the Forbes east roof
#   [8]  roof pinhole fillers
#   [9]  north-wing mech spine trimmed to x 18.3, duct riser added at (24.5, 47)
#   [10] coplanar overlaps nudged apart
#   [3]  box-projected UVs (1 unit = 1 m) on every mesh in TEPPER
import bpy, bmesh, math, os, hashlib
from mathutils import Vector, Matrix

_HERE = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/tepper/facade_src"
_src = open(os.path.join(_HERE, "south_west.py")).read()
exec(_src[:_src.index("# Wall definitions")], globals())      # mat, MB, Wall, skin, cw, fascia, rail, ...

COLL = "TEPPER_FIXES"
M = bpy.data.objects
OBJS = []
LOG = []

mat("MAT_Louvre", (0.16, 0.17, 0.18), 0.5, 0.3)                 # dark grey louvre band / grilles


class WB(MB):
    """World-coordinate mesh builder (same convention as core_roofs.py: world (x, y, z) -> MB (x, -y, z))."""
    def fw(s, pts, nrm, m):
        s.face([(p[0], -p[1], p[2]) for p in pts], (nrm[0], -nrm[1], nrm[2]), m)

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

    def cyl(s, cx, cy, r, z0, z1, m, seg=16):
        P = [(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = P[i], P[(i + 1) % seg]
            s.fw([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                 ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)


def emit(wall, mb, suffix, coll):
    if not mb.f:
        return None
    name = f"FIX_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll.objects.link(ob)
    ob.matrix_world = wall.M
    OBJS.append(ob)
    return ob


def emitw(name, wb, coll):
    if not wb.f:
        return None
    ob = bpy.data.objects.new("FIX_" + name, wb.mesh("FIX_" + name))
    coll.objects.link(ob)
    OBJS.append(ob)
    return ob


def tepper_objects(c=None):
    """Objects of TEPPER and its child collections (walked explicitly: all_objects can be stale right after
    objects are removed in the same script run)."""
    c = c or bpy.data.collections["TEPPER"]
    out = list(c.objects)
    for ch in c.children:
        out += tepper_objects(ch)
    return out


# ------------------------------------------------------------------ massing snapshots
def _hash(me):
    h = hashlib.md5()
    for v in me.vertices:
        h.update(("%.4f,%.4f,%.4f;" % tuple(v.co)).encode())
    return h.hexdigest()


def snapshot_restore(names):
    """Restore FIX_orig_<name> if the object still carries this script's edits; otherwise (fresh massing from an
    earlier pass) take a new snapshot."""
    for n in names:
        o = M[n]
        key = "FIX_orig_" + n
        snap = bpy.data.meshes.get(key)
        if snap is not None and o.get("fix_hash") == _hash(o.data):
            old = o.data
            oname = old.name
            new = snap.copy()
            o.data = new
            bpy.data.meshes.remove(old)
            new.name = oname
        else:
            if snap is not None:
                bpy.data.meshes.remove(snap)
            snap = o.data.copy()
            snap.name = key
            snap.use_fake_user = True
        if "fix_hash" in o:
            del o["fix_hash"]


def mark_done(names):
    for n in names:
        M[n]["fix_hash"] = _hash(M[n].data)


def evaluated_copy(o):
    """Replace o's mesh by its evaluated mesh (modifiers applied, own datablock) and drop the modifiers."""
    deps = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
    old = o.data
    o.modifiers.clear()
    name = old.name if old.users == 1 else o.name
    o.data = new
    if old.users == 0 and not old.name.startswith("FM_"):
        bpy.data.meshes.remove(old)
    new.name = name


def cut_prism_faces(o, ring, z0, z1):
    """Delete the part of an (open) facade mesh inside a vertical prism over convex `ring` (world xy), z0..z1.
    Bisects along every prism plane first, so faces are split exactly on the cut."""
    if o.modifiers:
        evaluated_copy(o)
    mw = o.matrix_world
    inv = mw.inverted()
    nrm_mat = mw.to_3x3().transposed()                             # world -> local for plane normals (rigid)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    planes = [(Vector((0, 0, z0)), Vector((0, 0, 1))), (Vector((0, 0, z1)), Vector((0, 0, -1)))]
    n = len(ring)
    area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(n))
    for i in range(n):
        a, b = Vector((*ring[i], 0)), Vector((*ring[(i + 1) % n], 0))
        d = (b - a).normalized()
        inward = Vector((-d.y, d.x, 0)) if area > 0 else Vector((d.y, -d.x, 0))
        planes.append((a, inward))
    for co, no in planes:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=inv @ co, plane_no=(nrm_mat @ no).normalized(), dist=1e-5)
    kill = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        if all((c - co).dot(no) > 1e-4 for co, no in planes):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return len(kill)


def bool_cut(target, ring, z0, z1, mats):
    """EXACT boolean difference of a closed massing object with a prism; mats: side material per ring edge index
    plus 'T'/'D' for top/bottom (the faces of the cutter that survive on the target)."""
    wb = WB()
    n = len(ring)
    area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(n))
    assert area > 0, "ring must be CCW"
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        wb.fw([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], (y1 - y0, -(x1 - x0), 0), mats.get(i, "MAT_Brick"))
    wb.fw([(x, y, z1) for x, y in ring], (0, 0, 1), mats.get("T", "MAT_RoofMembrane"))
    wb.fw([(x, y, z0) for x, y in ring], (0, 0, -1), mats.get("D", "MAT_GreenRoof"))
    me = wb.mesh("FIX_tmp_cutter")
    c = bpy.data.objects.new("FIX_tmp_cutter", me)
    bpy.context.scene.collection.objects.link(c)
    bool_apply(target, c)


# ------------------------------------------------------------------ [1] west substructure (S Neville St)
# Evidence: Street View 499 / 485 S Neville St (Mar 2025, h 95 / 115), Google 3D top-down, 1 m DSM/DEM.
# DSM plaza edge lies between x -70 and -69 (y -14 .. -35); the curved deck edge passes (-68.5,-12.5),
# (-65.5,-8), (-61.5,-6): circle C (-59.65,-15.4), R 9.65, tangent to the wall line x -69.3 and to the deck's
# north edge y -5.75 (DSM row y -6 = deck 0.5-1.2, y -5 = planted bank).
XW = -69.30                     # retaining-wall outer face
XWI = -67.95                    # wall solid back face (hides the terrain step between nodes x -69 and -68)
YS, YN = -39.5, -15.4           # retaining wall south end (Forbes) / north end (start of the curve)
CX, CY, R = -59.65, -15.4, 9.65
DT, DU = 0.40, -0.50            # deck top / underside
PT = 1.30                       # parapet top on the deck edge (lidar 1.1-1.6)
FB = -1.40                      # bottom of the curved fascia downstand
ZY = -11.65                     # loading-yard / apron slab (terrain patched to -11.7)
ZF = -12.60                     # footing level of all walls
XB = -63.0                      # yard back wall (dock doors); solid to XB + 1.05
YYS = -14.95                    # yard south wall face (solid to -16.05)
YNE = -5.75                     # deck north edge


def plaza(y):                   # plaza grade along the wall top (DEM at x -64: 0.5 @ y -16 .. 2.1 @ y -36)
    return -0.78 - 0.08 * y


def bldg_x(y):                  # west face of the Forbes wing (W_North line), minus 5 cm
    return -53.22 + (y + 5.12) / (-18.31 + 5.12) * 0.60 - 0.05


def arc(theta_deg, r=R):
    t = math.radians(theta_deg)
    return (CX + r * math.cos(t), CY + r * math.sin(t))


def west_substructure(coll):
    wb = WB()
    C = "MAT_Concrete"
    top = lambda y: plaza(y) + 1.10                      # parapet top (lidar 1.7-3.4 along x -69)
    cap = lambda y: plaza(y) + 0.03
    # --- retaining wall along S Neville St (with its own parapet: lidar 1.7-3.4 along x -69). Landscape items on
    # the plaza edge must stand east of XWI (x -67.95): the terrain step between nodes x -69 and -68 is inside this wall.
    wb.fw([(XW, YS, ZF), (XW, YN, ZF), (XW, YN, top(YN)), (XW, YS, top(YS))], (-1, 0, 0), C)
    wb.fw([(XW, YS, top(YS)), (XW, YN, top(YN)), (XW + 0.3, YN, top(YN)), (XW + 0.3, YS, top(YS))], (0, 0, 1), C)
    wb.fw([(XW + 0.3, YS, cap(YS)), (XW + 0.3, YN, cap(YN)), (XW + 0.3, YN, top(YN)), (XW + 0.3, YS, top(YS))],
          (1, 0, 0), C)
    wb.fw([(XW + 0.3, YS, cap(YS)), (XW + 0.3, YN, cap(YN)), (XWI, YN, cap(YN)), (XWI, YS, cap(YS))], (0, 0, 1), C)
    wb.fw([(XW, YS, ZF), (XWI, YS, ZF), (XWI, YS, cap(YS)), (XW + 0.3, YS, top(YS)), (XW, YS, top(YS))],
          (0, -1, 0), C)
    # dark louvre band high on the wall and two louvred service doors at street level
    LB = (-27.0, -17.0, plaza(-22) + 1.1 - 3.6, plaza(-22) + 1.1 - 0.6)
    y0, y1, z0, z1 = LB
    wb.fw([(XW - 0.05, y0, z0), (XW - 0.05, y1, z0), (XW - 0.05, y1, z1), (XW - 0.05, y0, z1)], (-1, 0, 0), "MAT_Louvre")
    for yy in (y0, y1):
        wb.prism([(XW - 0.12, yy - 0.08), (XW, yy - 0.08), (XW, yy + 0.08), (XW - 0.12, yy + 0.08)], z0 - 0.08,
                 z1 + 0.08, "MAT_MetalPanel", "MAT_MetalPanel")
    zz = z0 + 0.2
    while zz < z1 - 0.1:
        wb.fw([(XW - 0.13, y0, zz), (XW - 0.13, y1, zz), (XW - 0.13, y1, zz + 0.05), (XW - 0.13, y0, zz + 0.05)],
              (-1, 0, 0), "MAT_Louvre")
        wb.fw([(XW - 0.13, y0, zz + 0.05), (XW - 0.13, y1, zz + 0.05), (XW - 0.05, y1, zz + 0.05),
               (XW - 0.05, y0, zz + 0.05)], (0, 0, 1), "MAT_Louvre")
        zz += 0.3
    for ya, yb in ((-22.6, -19.4), (-27.2, -24.0)):
        wb.fw([(XW - 0.05, ya, ZY), (XW - 0.05, yb, ZY), (XW - 0.05, yb, ZY + 4.4), (XW - 0.05, ya, ZY + 4.4)],
              (-1, 0, 0), "MAT_MetalPanel")
        zz = ZY + 0.15
        while zz < ZY + 4.3:
            wb.fw([(XW - 0.10, ya, zz), (XW - 0.10, yb, zz), (XW - 0.10, yb, zz + 0.06), (XW - 0.10, ya, zz + 0.06)],
                  (-1, 0, 0), "MAT_Louvre")
            wb.fw([(XW - 0.10, ya, zz + 0.06), (XW - 0.10, yb, zz + 0.06), (XW - 0.05, yb, zz + 0.06),
                   (XW - 0.05, ya, zz + 0.06)], (0, 0, 1), "MAT_Louvre")
            zz += 0.2
        wb.prism([(XW - 0.15, ya - 0.15), (XW, ya - 0.15), (XW, yb + 0.15), (XW - 0.15, yb + 0.15)], ZY + 4.4,
                 ZY + 4.65, "MAT_MetalPanel", "MAT_MetalPanel", "MAT_MetalPanel")
    emitw("West_RetainingWall", wb, coll)

    # --- curved plaza deck over the loading yard
    db = WB()
    N = 18
    th_b = math.degrees(math.acos((XB - CX) / R))                     # where the arc meets the yard back wall
    angs = [180 - (180 - 90) * i / N for i in range(N + 1)]
    xe_n, xe_s = bldg_x(YNE + 0.2), bldg_x(YN)
    # deck top (inside the parapet) and the yard soffit
    ring = [arc(a, R - 0.25) for a in angs] + [(xe_n, YNE - 0.2), (xe_s, YN)]
    db.fw([(x, y, DT) for x, y in ring[::-1]], (0, 0, 1), C)
    r_u = R - 0.4
    th0 = 180 - math.degrees(math.asin((YYS - CY) / r_u))
    th1 = math.degrees(math.acos((XB - CX) / r_u))
    sring = [arc(th0 - (th0 - th1) * i / 12, r_u) for i in range(13)] + [(XB, YYS)]
    db.fw([(x, y, DU) for x, y in sring], (0, 0, -1), C)
    # curved edge: parapet everywhere; open downstand over the yard, full-height wall where the bank rises
    for a, b in zip(angs, angs[1:]):
        p, q = arc(a), arc(b)
        pi_, qi = arc(a, R - 0.25), arc(b, R - 0.25)
        mid = arc((a + b) / 2)
        nrm = (mid[0] - CX, mid[1] - CY, 0)
        zb = FB if (a + b) / 2 > th_b else ZF
        db.fw([(p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], PT), (p[0], p[1], PT)], nrm, C)
        db.fw([(p[0], p[1], PT), (q[0], q[1], PT), (qi[0], qi[1], PT), (pi_[0], pi_[1], PT)], (0, 0, 1), C)
        db.fw([(pi_[0], pi_[1], DT), (qi[0], qi[1], DT), (qi[0], qi[1], PT), (pi_[0], pi_[1], PT)],
              (-nrm[0], -nrm[1], 0), C)
        if zb == FB:
            pu, qu = arc(a, R - 0.4), arc(b, R - 0.4)
            db.fw([(p[0], p[1], FB), (q[0], q[1], FB), (qu[0], qu[1], FB), (pu[0], pu[1], FB)], (0, 0, -1), C)
            db.fw([(pu[0], pu[1], FB), (qu[0], qu[1], FB), (qu[0], qu[1], DU), (pu[0], pu[1], DU)],
                  (-nrm[0], -nrm[1], 0), C)
    # straight north edge to the building: retaining wall face against the planted bank + parapet
    x0, x1 = CX, xe_n
    db.fw([(x0, YNE, ZF), (x1, YNE, ZF), (x1, YNE, PT), (x0, YNE, PT)], (0, 1, 0), C)
    db.fw([(x0, YNE, PT), (x1, YNE, PT), (x1, YNE - 0.2, PT), (x0, YNE - 0.2, PT)], (0, 0, 1), C)
    db.fw([(x0, YNE - 0.2, DT), (x1, YNE - 0.2, DT), (x1, YNE - 0.2, PT), (x0, YNE - 0.2, PT)], (0, -1, 0), C)
    # yard back wall (dock doors), yard south wall (slot windows + door); tops close the terrain step
    ya = CY + math.sqrt(R * R - (XB - CX) ** 2)
    db.fw([(XB, YYS, ZF), (XB, ya, ZF), (XB, ya, DU), (XB, YYS, DU)], (-1, 0, 0), C)
    db.fw([(XW, YYS, ZF), (XB, YYS, ZF), (XB, YYS, DU), (XW, YYS, DU)], (0, 1, 0), C)
    db.fw([(XW, -16.05, DT), (XB + 1.05, -16.05, DT), (XB + 1.05, YN, DT), (XW, YN, DT)], (0, 0, 1), C)
    for ya_, yb_ in ((-13.6, -11.2), (-10.4, -8.0)):                  # ribbed roll-up doors
        db.fw([(XB - 0.04, ya_, ZY), (XB - 0.04, yb_, ZY), (XB - 0.04, yb_, ZY + 3.2), (XB - 0.04, ya_, ZY + 3.2)],
              (-1, 0, 0), "MAT_MetalPanel")
        zz = ZY + 0.25
        while zz < ZY + 3.1:
            db.prism([(XB - 0.08, ya_), (XB - 0.04, ya_), (XB - 0.04, yb_), (XB - 0.08, yb_)], zz, zz + 0.04,
                     "MAT_MullionSilver", "MAT_MullionSilver")
            zz += 0.4
        db.prism([(XB - 0.25, ya_ - 0.15), (XB, ya_ - 0.15), (XB, yb_ + 0.15), (XB - 0.25, yb_ + 0.15)], ZY + 3.2,
                 ZY + 3.6, "MAT_MetalPanel", "MAT_MetalPanel", "MAT_MetalPanel")
    for xa_, xb_ in ((-67.6, -67.0), (-66.4, -65.8)):                 # narrow dark slot windows
        db.fw([(xa_, YYS + 0.03, ZY + 1.2), (xb_, YYS + 0.03, ZY + 1.2), (xb_, YYS + 0.03, ZY + 3.8),
               (xa_, YYS + 0.03, ZY + 3.8)], (0, 1, 0), "MAT_Glass")
    db.fw([(-64.9, YYS + 0.03, ZY), (-63.9, YYS + 0.03, ZY), (-63.9, YYS + 0.03, ZY + 2.3), (-64.9, YYS + 0.03, ZY + 2.3)],
          (0, 1, 0), "MAT_MetalPanel")
    # round column under the deck edge (Street View: left end of the curve)
    cx, cy = arc(120, R - 1.0)
    db.cyl(cx, cy, 0.40, ZY, DU, C)
    # yard / apron slab (concrete, 5 cm above the patched terrain)
    db.fw([(XW, YYS, ZY), (XB, YYS, ZY), (XB, ya, ZY), (XW, ya, ZY)], (0, 0, 1), C)
    emitw("West_PlazaDeck", db, coll)
    LOG.append(f"[1] west substructure: wall x {XW} y {YS}..{YN}, deck R {R} on column ({cx:.1f},{cy:.1f}), yard {ZY}")


# ------------------------------------------------------------------ [6] north court widening
A_C = (31.86, 60.23)            # end of core_roofs' diagonal court parapet (Court_WedgeDiag)
C_C = (30.266, 62.884)          # the same lidar diagonal (34.4,56.0)->(31.86,60.23) meets the north face here
D_C = Vector((C_C[0] - A_C[0], C_C[1] - A_C[1], 0)).normalized()
XQ = 32.014


def court_widening(coll):
    q1 = (A_C[0] - 0.3 * D_C.x, A_C[1] - 0.3 * D_C.y)
    q3 = (C_C[0] + 0.35 * D_C.x, C_C[1] + 0.35 * D_C.y)
    q1 = (XQ, q1[1] + (XQ - q1[0]) * D_C.y / D_C.x)                # keep q1 on the diagonal, at x = XQ
    ring = [q1, (XQ, 63.30), q3]                                    # CCW? fix below
    area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(3))
    if area < 0:
        ring = ring[::-1]
    # massing: exact boolean (court floor = cutter bottom, green roof; new diagonal face = brick)
    bool_cut(M["M_NorthWing"], ring, 18.66, 29.5, {"D": "MAT_GreenRoof", "T": "MAT_RoofMembrane"})
    # facade skins / windows in the triangle: split and delete
    cut = {}
    for o in tepper_objects():
        if o.type != "MESH" or o.name.startswith(("M_", "FIX_")):
            continue
        deps = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        mw = o.matrix_world
        hit = False
        for v in me.vertices:
            w = mw @ v.co
            if w.z > 18.7 and _in_ring((w.x, w.y), ring):
                hit = True
                break
        ev.to_mesh_clear()
        if hit:
            cut[o.name] = cut_prism_faces(o, ring, 18.66, 29.5)
    # new diagonal parapet (continues Court_WedgeDiag) and the court parapet along the widened north edge
    w = Wall("CourtW_Diag", A_C, C_C)
    skin(w.mb, 0.0, w.L + 0.15, FL["R"], 28.0, [], roof=FL["R"])
    emit(w, w.mb, "Parapet", coll)
    yN = lambda x: 62.95 - 0.0451 * (31.73 - x)
    w = Wall("CourtN_Ext", (XQ, yN(XQ)), (C_C[0] - 0.05, yN(C_C[0] - 0.05)))
    skin(w.mb, 0.0, w.L, 18.0, 19.75, [], roof=18.66)
    emit(w, w.mb, "Parapet", coll)
    LOG.append(f"[6] court widened: triangle {[tuple(round(c, 2) for c in p) for p in ring]}, cut {cut}")


def _in_ring(p, ring):
    n = len(ring)
    s = [(ring[(i + 1) % n][0] - ring[i][0]) * (p[1] - ring[i][1]) - (ring[(i + 1) % n][1] - ring[i][1]) * (p[0] - ring[i][0])
         for i in range(n)]
    return all(v >= 0 for v in s) or all(v <= 0 for v in s)


# ------------------------------------------------------------------ [7] [8] [9] roof fixes
TA = Vector((math.cos(math.radians(2.6)), math.sin(math.radians(2.6)), 0))   # grid A axis


def roof_fixes(coll):
    rb = WB()
    # [7] raised mech deck under the units on the Forbes east roof (DSM 28.6-29.8 continuous)
    rb.prism([(21.6, -15.2), (26.6, -15.2), (27.6, -16.5), (28.0, -23.3), (21.6, -23.3)], FL["R"] - 0.05, 29.0,
             "MAT_MetalPanel", "MAT_MetalPanel")
    # [9] duct riser at the east end of the north-wing spine (DSM 31.0) with a lower plenum (30.0)
    rb.prism([(23.4, 43.8), (26.4, 43.8), (26.4, 50.2), (23.4, 50.2)], FL["R"] - 0.05, 31.0, "MAT_MetalPanel",
             "MAT_MetalPanel")
    rb.prism([(26.4, 44.0), (27.6, 44.0), (27.6, 49.8), (26.4, 49.8)], FL["R"] - 0.05, 30.0, "MAT_MetalPanel",
             "MAT_MetalPanel")
    # [8] pinholes at re-entrant roof corners
    rb.prism([(-20.30, -17.20), (-19.85, -17.20), (-19.85, -16.80), (-20.30, -16.80)], FL["R"] - 0.05, 32.80,
             "MAT_MetalPanel", "MAT_MetalPanel")                         # high block SW corner
    rb.prism([(10.90, -2.50), (12.25, -2.50), (12.25, -2.12), (10.90, -2.12)], FL["R"] - 0.05, 32.18,
             "MAT_MetalPanel", "MAT_MetalPanel")                         # high block / vault SW gable
    rb.prism([(12.00, -2.92), (12.25, -2.92), (12.25, -2.50), (12.00, -2.50)], FL["R"] - 0.05, 32.18,
             "MAT_MetalPanel", "MAT_MetalPanel")
    rb.prism([(36.10, 40.42), (37.05, 40.42), (37.00, 41.50), (36.80, 41.50), (36.10, 40.78)], FL["R"] - 0.05, 29.50,
             "MAT_MetalPanel", "MAT_MetalPanel")                         # NE plenums / vault NE gable
    emitw("RoofFixes", rb, coll)
    # [9] trim the mech spine to x 18.3 (DSM is flat 27.3 roof at x 15-17)
    XT = 18.3
    sp = M["M_NorthWing_MechSpine"]
    me = sp.data
    xs = sorted(v.co.x for v in me.vertices)
    if xs[0] < XT - 0.2:
        d = (XT - xs[0]) / TA.x
        for v in me.vertices:
            if v.co.x < xs[0] + 1.0:
                v.co += TA * d
        me.update()
        LOG.append(f"[9] spine west end moved {d:.2f} m east")
    for n in ("FCR_NorthWing_MechSpine_0_Mech", "FCR_NorthWing_MechSpine_2_Mech"):
        o = M.get(n)
        if o is not None:
            P0, PP = Vector((XT, 47.0, 0)), Vector((-TA.y, TA.x, 0))   # cut plane through (XT, 47), normal to the spine
            ring = [P0 + PP * 8, P0 - PP * 8, P0 - PP * 8 - TA * 10, P0 + PP * 8 - TA * 10]
            cut_prism_faces(o, [(p.x, p.y) for p in ring], 20.0, 40.0)
    o = M.get("FCR_NorthWing_MechSpine_3_Mech")
    if o is not None:
        wx = min((o.matrix_world @ v.co).x for v in o.data.vertices)
        if wx < XT - 0.3:
            o.matrix_world = Matrix.Translation(TA * ((XT - 0.08 - wx) / TA.x)) @ o.matrix_world


# ------------------------------------------------------------------ [10] coplanar overlaps, [4] hidden interior
NUDGE = {"FSW_Coulter_7_CW": (0.010, 0.0), "FSW_Base_S2_CW": (0.005, 0.004), "FSW_N_TerrBack_CW": (0.005, 0.0),
         "FCR_Atrium_WestGlass_CW": (0.005, 0.0)}


def nudges_and_hidden():
    for n, (dw, dz) in NUDGE.items():
        o = M.get(n)
        if o is None or o.get("fix_nudged"):
            continue
        out = -o.matrix_world.col[1].xyz.normalized()               # wall frames: local y = -w (inward)
        o.matrix_world = Matrix.Translation(out * dw + Vector((0, 0, dz))) @ o.matrix_world
        o["fix_nudged"] = True
    hidden = []
    for o in tepper_objects():
        if o.name.startswith(("FCR_Vault_Structure", "FCR_Atrium_Balconies")):
            o.hide_render = True                                     # behind opaque glass: not exported
            hidden.append(o.name)
    LOG.append(f"[10] nudged {list(NUDGE)}; [4] hidden from render/export {hidden}")


# ------------------------------------------------------------------ [3] box-projected UVs (1 unit = 1 m)
def box_uvs():
    done = set()
    for o in tepper_objects():
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        s = o.matrix_world.to_scale()
        if me.uv_layers:
            uvl = me.uv_layers[0]
        else:
            uvl = me.uv_layers.new(name="UVMap")
        uv = uvl.data
        for p in me.polygons:
            nx, ny, nz = p.normal
            ax = max(range(3), key=lambda k: abs(p.normal[k]))
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                x, y, z = c.x * s.x, c.y * s.y, c.z * s.z
                if ax == 2:
                    uv[li].uv = (x, y if nz > 0 else -y)
                elif ax == 0:
                    uv[li].uv = (y if nx > 0 else -y, z)
                else:
                    uv[li].uv = (-x if ny > 0 else x, z)
    return len(done)


# ------------------------------------------------------------------ run
def build():
    tep = bpy.data.collections["TEPPER"]
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        tep.children.link(coll)
    for o in list(coll.objects):
        me = o.data
        bpy.data.objects.remove(o)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    OBJS.clear()
    EDITED = ("M_NorthWing", "M_NorthWing_MechSpine")
    snapshot_restore(EDITED)
    west_substructure(coll)
    court_widening(coll)
    roof_fixes(coll)
    nudges_and_hidden()
    mark_done(EDITED)
    for o in OBJS:
        for p in o.data.polygons:
            p.use_smooth = False
    LOG.append(f"[3] UVs on {box_uvs()} mesh datablocks")
    return coll


COLL_OBJ = build()
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in COLL_OBJ.objects:
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    ev.to_mesh_clear()
RESULT = {"objects": len(COLL_OBJ.objects), "triangles": tris, "log": LOG}
