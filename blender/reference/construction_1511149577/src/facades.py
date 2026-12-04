# Richard King Mellon Hall of Sciences (CMU, 4644 Forbes Ave; OSM way/1511149577): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/construction_1511149577.blend \
#       --python blender/reference/construction_1511149577/src/facades.py
# 1. re-execs massing.py (rebuilds CONSTRUCTION_1511149577_MASSING; no verify / save), maps its materials onto the
#    8 shared names below and splits the loop volume so the ground floor sits 3 m back under the cantilevered upper
#    floors on the Forbes and plaza faces (podium to FFE 3.0 under it, so no pit shows);
# 2. rebuilds every other child collection of CONSTRUCTION_1511149577; 3. box UVs; 4. lidar check, save.
#
# Method: each massing face gets a skin OFF proud of it with recessed openings (glass at GW), so the massing stays the
# shadow / collider source and the roof fit is unchanged. Skins end square at each face end and are closed back to the
# massing there (a 0.2 m corner reveal), so no two skins ever share a plane.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): no photo of the finished building exists yet
# (steel topped out 2026-06-08; newest Street View Nov 2024 shows the pit). Everything comes from the published
# ZGF / Atchain renderings (CMU news Nov 2023, Archinect, cmu.edu/hall-of-sciences): brick "tartan" tower with paired /
# single tall windows and copper jambs, light grey core at the S end with a glass stair, Fibonacci UHPC panels on the
# loop with copper trim fins and copper fin fields at the corners and on the SW / S faces, two-storey copper-framed
# gallery windows, a 3 m ground-floor recess with round columns on Forbes and the plaza, glazed setback storey with a
# green roof and a triangular atrium skylight, dark louvre screen on the hollow side. No lettering in the renderings,
# so no SIGN_ panel.
#
# Fixes after the review (REVIEW.md, pass 4): FFE 3.8 with steps / planter tiers to the lower grade; plaza face = copper
# fins over opaque UHPC with the big window at s 17-31 from D; Forbes face = plain panels with copper joints, gallery
# window 18-38 m from D, main entrance (revolving door) on Forbes 3-9 m from D; SW / S = fins over UHPC above L2;
# hollow face = 15 m louvre band (-6.0..9.0) over an open drive-level undercroft with the dock on its back wall; glass
# stair on the E face at the S end; tower NE end mostly a copper-framed curtain wall; W face under the core in light
# grey panel; two brick tones (piers / string courses in MAT_MullionDark); setback storey pulled back from the plaza /
# SW / S sides over a planted terrace with a stair; glass / louvre / door-leaf / copper-frame offsets against z-fight.
#
# Verification pass (2026-12-03, NOTES.md "Verification against the real building"): the OxBlue construction cameras
# (cladding largely up) and the Planning Commission minutes (2024-04-02) correct the renderings-only model: loop =
# ground floor + 2 panel storeys with its parapet at the Scaife wing's (17.4), setback storey 16.6-20.8, tower = ground
# floor + 6 lab floors (roof 37.1) over 4 lower storeys down to S Neville St (-15.3 .. -17.0, the finished grade of
# data/terrain_patches.json rkm_neville_drive); brick from the ground floor up and the dark louvre band only on the
# lower storeys; plaza face = staggered UHPC panels with thin copper joints and one big window at L3 near the middle,
# the ICA entrance under it (main ICA entrance off Craig St); restaurant doors on Forbes; tower NE end = blind tartan on
# the hollow side, a loop-panel box over the academic entry (from the Forbes Ave bridge) under a glass curtain wall from
# the setback roof to the parapet. Grades are read from the sim terrain (public/data/terrain.bin), not the 2024 DEM.
#
# Frames: T = tower grid (massing.py): +u along AB (NNE, Junction Hollow face), +n WNW.
# Wall frame: s along p0->p1, w outward (right of p0->p1 for a CCW ring), z = world Z.
import json
import math
import os

import bpy
import bmesh
from mathutils import Vector

# repo root = the folder above blender/ that holds this .blend (works in any checkout or worktree)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath))).replace("\\", "/")
SLUG, TOP = "construction_1511149577", "CONSTRUCTION_1511149577"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
T, Tinv, prism, inset = MS["T"], MS["Tinv"], MS["prism"], MS["inset"]
UX, UY, NX, NY = MS["UX"], MS["UY"], MS["NX"], MS["NY"]
U_LEN, N_TOWER, U_CORE = MS["U_LEN"], MS["N_TOWER"], MS["U_CORE"]
Z_BASE, Z_FFE, Z_L2, Z_L3 = MS["Z_BASE"], MS["Z_FFE"], MS["Z_L2"], MS["Z_L3"]
Z_LOOP, Z_SETB, Z_TOWER, Z_CORE = MS["Z_LOOP_ROOF"], MS["Z_SETBACK_ROOF"], MS["Z_TOWER_ROOF"], MS["Z_CORE_TOP"]
H_FLOOR, H_LOOP, PARAPET, PAR_T = MS["H_FLOOR"], MS["H_LOOP"], MS["PARAPET"], MS["PAR_T"]
LOOP_PARAPET = MS["LOOP_PARAPET"]
LOOP, SETB = MS["loop"], MS["setback"]
assert abs(LOOP[0][0]) < 1e-6 and abs(LOOP[0][1] - N_TOWER) < 1e-6, LOOP   # loop ring starts at the tower W face

OFF, GW = 0.20, 0.08            # skin plane / glass plane, w outward of the massing face (0.12 reveal)
REC = 3.0                       # ground-floor recess under the cantilever (Forbes and plaza faces)

# ------------------------------------------------------------------ materials: 8 in all (pack budget: one mesh each)
BRICK, CONC, WHITE, GREEN = "MAT_DarkBrick", "MAT_Concrete", "MAT_WhitePanel", "MAT_GreenRoof"
COPPER, DARK, GLASS_D, GLASS_L = "MAT_CopperTrim", "MAT_MullionDark", "MAT_GlassDark", "MAT_GlassLight"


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


# renderings: charcoal tartan brick; light grey UHPC (also the gravel roofs and plaza paving); light grey metal panel
# (S core, penthouse, rooftop plant, setback fascia); sedum; copper-coloured aluminium trim and fins; dark grey
# mullions, louvres, garage screens; dark tinted lab glazing (tower); light clear glazing (loop, setback, stair).
mat(BRICK, (0.29, 0.29, 0.30), 0.9)        # mid-grey speckled field; piers / bands are MAT_MullionDark (tartan)
mat(CONC, (0.75, 0.71, 0.66), 0.85)        # UHPC "in a warm white with a bit of speckled aggregate" (Planning Commission)
mat(WHITE, (0.80, 0.80, 0.79), 0.6, 0.1)
mat(GREEN, (0.24, 0.34, 0.15), 0.95)
mat(COPPER, (0.62, 0.36, 0.22), 0.45, 0.6)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)
mat(GLASS_D, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)
mat(GLASS_L, (0.38, 0.50, 0.52), 0.06, 0.3, cull=False)
REMAP = {"MAT_RoofMembrane": CONC, "MAT_MetalGrey": WHITE}

top = bpy.data.collections[TOP]
MCOLL = bpy.data.collections[TOP + "_MASSING"]
for c in list(top.children):
    if c.name != MCOLL.name:
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)


def drop(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ massing: ground-floor recess on Forbes + plaza
# loop edges (CCW): 0 tower face, 1 NE (P2->C), 2 Forbes (C->D), 3 W plaza (D->E), 4 SW (E->F), 5 S (F->P1)
E_NE, E_CD, E_DE, E_EF, E_S = 1, 2, 3, 4, 5
L1RING = inset(LOOP, [REC if k in (E_CD, E_DE) else 0.0 for k in range(len(LOOP))])
drop("M_Loop")
prism("M_LoopBase", LOOP, Z_BASE, Z_FFE, [CONC])                  # podium: its top is the paving under the overhang
prism("M_LoopL1", L1RING, Z_FFE, Z_L2, [CONC])                     # recessed ground floor
prism("M_LoopUpper", LOOP, Z_L2, Z_LOOP, [CONC, CONC], top_mat=1)  # L2-L3, soffit at 8.6, gravel roof ledge

# ------------------------------------------------------------------ massing: drive-level undercroft on the hollow face
# rkm-hos-2000-05 + Planning Commission 2024-04-02 ("the four lower stories of parking, loading dock, and mechanical
# level are treated with a dark shadowy tone"; trucks come in from S Neville St): under the brick (from the ground floor
# up) a ~14 m dark louvre band floats over an open undercroft with columns and the loading dock at S Neville St level;
# solid concrete only at the S end under the glass stair.
Z_UC = -10.6                    # louvre-band bottom = undercroft soffit
U_UC0, N_UC = 6.0, 4.0          # undercroft from u 6 to the NE end, 4 m deep (back wall at n = 4)


def drive_z(u):
    """undercroft floor at frame-T u: 0.12 over the rkm_neville_drive plane (S Neville St's grade, -15.3 .. -17.0)"""
    return -12.4246 + 0.0294 * (MS["AY"] + u * UY) + 0.12


Z_DRIVE = drive_z(U_UC0)        # lowest drive level (S end of the undercroft)
drop("M_Tower")
_t = prism("M_TowerUpper", MS["tower"], Z_UC, Z_TOWER, [BRICK, CONC], top_mat=1)
for p in _t.data.polygons:
    if p.normal.z < -0.5:
        p.material_index = 1    # soffit over the undercroft: concrete
prism("M_TowerPodium", MS["ccw"]([(0.0, 0.0), (U_UC0, 0.0), (U_UC0, N_UC), (U_LEN, N_UC), (U_LEN, N_TOWER),
                                   (0.0, N_TOWER)]), Z_BASE, Z_UC, [CONC])
for o in MCOLL.objects:
    me = o.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name in REMAP:
            me.materials[i] = bpy.data.materials[REMAP[m.name]]

gz = MS["dem_at"]              # sim terrain (finished grade), bilinear


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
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
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def tvec(tu, tn):
    """frame-T direction -> world xy direction"""
    return (tu * UX + tn * NX, tu * UY + tn * NY)


class Wall:
    """straight wall p0->p1 (frame T); s along, w outward (right of travel), z world"""

    def __init__(s, name, p0, p1):
        s.name, s.p0, s.p1 = name, p0, p1
        du, dn = p1[0] - p0[0], p1[1] - p0[1]
        s.L = math.hypot(du, dn)
        s.d = (du / s.L, dn / s.L)
        s.o = (s.d[1], -s.d[0])

    def tp(s, sc, w):
        return (s.p0[0] + s.d[0] * sc + s.o[0] * w, s.p0[1] + s.d[1] * sc + s.o[1] * w)

    def P(s, sc, w, z):
        return Vector((*T(*s.tp(sc, w)), z))

    def N(s, a_s, a_w, a_z):
        tu, tn = s.d[0] * a_s + s.o[0] * a_w, s.d[1] * a_s + s.o[1] * a_w
        return Vector((*tvec(tu, tn), a_z))

    def grade(s, sc, out=2.0):
        return gz(*T(*s.tp(sc, out)))

    # --- primitives in wall-local coordinates
    def rw(s, mb, s0, s1, z0, z1, w, m, sign=1):           # plane at w, facing +w (sign 1) or -w
        if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(s0, w, z0), s.P(s1, w, z0), s.P(s1, w, z1), s.P(s0, w, z1)], s.N(0, sign, 0), m)

    def rs(s, mb, sc, w0, w1, z0, z1, m, sign):           # plane at s, facing +s / -s
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(sc, w0, z0), s.P(sc, w1, z0), s.P(sc, w1, z1), s.P(sc, w0, z1)], s.N(sign, 0, 0), m)

    def rz(s, mb, s0, s1, w0, w1, z, m, sign):            # plane at z, facing +z / -z
        if s1 - s0 > 1e-4 and w1 - w0 > 1e-4:
            mb.face([s.P(s0, w0, z), s.P(s1, w0, z), s.P(s1, w1, z), s.P(s0, w1, z)], s.N(0, 0, sign), m)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, sides="FLRTD"):
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rw(mb, s0, s1, z0, z1, w1, m, 1)
        if "B" in sides: s.rw(mb, s0, s1, z0, z1, w0, m, -1)
        if "L" in sides: s.rs(mb, s0, w0, w1, z0, z1, m, -1)
        if "R" in sides: s.rs(mb, s1, w0, w1, z0, z1, m, 1)
        if "T" in sides: s.rz(mb, s0, s1, w0, w1, z1, m, 1)
        if "D" in sides: s.rz(mb, s0, s1, w0, w1, z0, m, -1)


def skin(wl, mb, s0, s1, z0, z1, holes, m, w=OFF, close_ends=True, cap=False):
    """solid plane at w over [s0,s1]x[z0,z1] minus the holes (a, b, hz0, hz1, ...); closed back to the massing at the
    ends (corner reveal) and optionally capped on top."""
    hs = [h for h in holes if h[1] > s0 + 1e-6 and h[0] < s1 - 1e-6 and h[3] > z0 + 1e-6 and h[2] < z1 - 1e-6]
    bps = sorted({s0, s1} | {min(max(h[0], s0), s1) for h in hs} | {min(max(h[1], s0), s1) for h in hs})
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-4:
            continue
        mid = 0.5 * (a + b)
        cov = sorted((max(h[2], z0), min(h[3], z1)) for h in hs if h[0] <= mid <= h[1])
        z = z0
        for hz0, hz1 in cov:
            if hz0 > z:
                wl.rw(mb, a, b, z, hz0, w, m)
            z = max(z, hz1)
        if z < z1:
            wl.rw(mb, a, b, z, z1, w, m)
    if close_ends:
        wl.rs(mb, s0, 0.0, w, z0, z1, m, -1)
        wl.rs(mb, s1, 0.0, w, z0, z1, m, 1)
    if cap:
        wl.rz(mb, s0, s1, 0.0, w, z1, m, 1)


def openings(wl, mb, holes, fill, jamb, head, w=OFF, gw=GW):
    """reveals + infill for holes (a, b, hz0, hz1[, flags]); flags 'o' = open top (stacked hole above), 'u' = open
    bottom, 'n' = no infill"""
    for h in holes:
        a, b, z0, z1 = h[:4]
        fl = h[4] if len(h) > 4 else ""
        wl.rs(mb, a, gw, w, z0, z1, jamb, 1)
        wl.rs(mb, b, gw, w, z0, z1, jamb, -1)
        if "u" not in fl:
            wl.rz(mb, a, b, gw, w, z0, head, 1)
        if "o" not in fl:
            wl.rz(mb, a, b, gw, w, z1, head, -1)
        if "n" not in fl:
            wl.rw(mb, a, b, z0, z1, gw, fill)


def mullions(wl, mb, a, b, z0, z1, pitch, m=DARK, wid=0.06, dep=0.10, gw=GW, transoms=()):
    n = max(1, round((b - a) / pitch))
    for i in range(1, n):
        sc = a + (b - a) * i / n
        wl.box(mb, sc - wid / 2, sc + wid / 2, gw, gw + dep, z0, z1, m, "FLR")
    for zt in transoms:
        wl.box(mb, a, b, gw, gw + dep, zt - wid / 2, zt + wid / 2, m, "FTD")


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


def put(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


def floors(k0, k1):
    """tower lab floors k0..k1-1 (k = 0 is L2 at 8.6) as (k, z0, z1)"""
    return [(k, Z_L2 + k * H_FLOOR, Z_L2 + (k + 1) * H_FLOOR) for k in range(k0, k1)]


TFLOORS = [(-1, Z_FFE, Z_L2)] + floors(0, 6)     # tower L1..L7 (k = -1 is the ground floor), 3.8..37.1

# ------------------------------------------------------------------ below-plaza levels (hollow, S, NE sides)
# FFE 3.8 is the Forbes / plaza level; the site falls ~20 m to S Neville St (-15.3 .. -17.0) over four lower storeys
# (about 4.95 m each): garage P1 (-1.15..3.8), P2 (-6.1..-1.15), P3 / plant (-11.05..-6.1), loading at the drive.
# Garage levels get screened openings where they stand clear of the outside grade.
GARAGE = [(-0.8, 2.6), (-5.7, -2.5), (-10.6, -7.4)]


def garage_holes(wl, s0, s1, levels=GARAGE, width=3.2, pitch=4.2, skip=()):
    out = []
    nb = int((s1 - s0 - 1.2 + (pitch - width)) // pitch)
    if nb <= 0:
        return out
    st = s0 + 0.5 * ((s1 - s0) - (nb * pitch - (pitch - width)))
    for zb, zt in levels:
        for i in range(nb):
            a = st + i * pitch
            if any(a < k1 and a + width > k0 for k0, k1 in skip):
                continue
            g = max(wl.grade(a), wl.grade(a + width), wl.grade(a + width / 2))
            b0 = max(zb, g + 0.3)
            if zt - b0 >= 1.0:
                out.append((a, a + width, b0, zt))
    return out


def garage_fill(wl, mb, det, holes):
    """dark screen recessed in each garage opening + three horizontal louvre slats (detail)"""
    openings(wl, mb, holes, DARK, CONC, CONC, gw=0.06)
    for a, b, z0, z1 in holes:
        for t in (0.25, 0.5, 0.75):
            zc = z0 + (z1 - z0) * t
            wl.box(det, a, b, 0.09, 0.17, zc - 0.04, zc + 0.04, DARK, "FTD")


def louvre_screen(wl, mb, det, s0, s1, z0, z1, pitch=0.30):
    """dark grey horizontal louvre screen (hollow-side ground floor): back panel + slats"""
    wl.rw(mb, s0, s1, z0, z1, OFF - 0.10, DARK)
    wl.rs(mb, s0, 0.0, OFF + 0.05, z0, z1, DARK, -1)
    wl.rs(mb, s1, 0.0, OFF + 0.05, z0, z1, DARK, 1)
    n = int((z1 - z0) / pitch)
    for i in range(n):
        zc = z0 + (i + 0.5) * (z1 - z0) / n
        wl.box(det, s0, s1, OFF - 0.10, OFF + 0.05, zc - 0.03, zc + 0.03, DARK, "FTD")


# ------------------------------------------------------------------ tower: brick tartan
# per floor, per structural bay (~6.4 m): a pair and a single of tall narrow windows; the pattern flips bay by bay and
# floor by floor, so pairs and singles alternate like a plaid (renderings). Windows 1.05 m x 3.0 m, sill 0.9 above the
# floor; copper jambs; dark piers at the bay lines and a dark band at each floor line over the mid-grey brick field give
# the plaid (two tones, rkm-hos-2000-05). Slot windows about 0.7 m x 3.4 m.
PAT_A = ((0.125, 0.235), (0.31, 0.42), (0.685, 0.795))
PAT_B = ((0.195, 0.305), (0.58, 0.69), (0.765, 0.875))
SILL, WIN_H = 0.6, 3.4


def tartan_holes(s0, s1, nbays, fl):
    bay = (s1 - s0) / nbays
    out = []
    for k, z0, z1 in fl:
        for b in range(nbays):
            pat = PAT_A if (k + b) % 2 == 0 else PAT_B
            for f0, f1 in pat:
                out.append((s0 + (b + f0) * bay, s0 + (b + f1) * bay, z0 + SILL, z0 + SILL + WIN_H))
    return out


def tartan(wl, mb, det, s0, s1, nbays, fl, z_top, cap=False):
    holes = tartan_holes(s0, s1, nbays, fl)
    z0 = fl[0][1]
    skin(wl, mb, s0, s1, z0, z_top, holes, BRICK, cap=cap)
    openings(wl, mb, holes, GLASS_D, COPPER, BRICK)
    for a, b, h0, h1 in holes:                         # one transom per window (vent sash over vision glass)
        wl.box(det, a, b, GW, GW + 0.06, h1 - 0.75, h1 - 0.70, DARK, "FTD")
        wl.box(det, a - 0.02, b + 0.02, OFF, OFF + 0.05, h0 - 0.06, h0, DARK, "FTL" + "R")   # metal sill
    bay = (s1 - s0) / nbays
    zt = fl[-1][2]
    for b in range(1, nbays):                           # piers at the bay lines
        sc = s0 + b * bay
        wl.box(det, sc - 0.25, sc + 0.25, OFF, OFF + 0.10, z0, zt, DARK, "FLR")
    for k, f0, f1 in fl:                                # string course at each floor line
        wl.box(det, s0, s1, OFF, OFF + 0.06, f0 - 0.15, f0 + 0.25, DARK, "FTD")


tw = {"E": Wall("T_E", (0.0, 0.0), (U_LEN, 0.0)),               # Junction Hollow face (ESE)
      "NE": Wall("T_NE", (U_LEN, 0.0), (U_LEN, N_TOWER)),       # N end, toward the Forbes Ave bridge
      "W": Wall("T_W", (U_LEN, N_TOWER), (0.0, N_TOWER)),       # over the loop / green roof (WNW)
      "S": Wall("T_S", (0.0, N_TOWER), (0.0, 0.0))}             # S end on the museum drive (SSW)
LAB = TFLOORS                                                    # L1..L7, 3.8..37.1 (brick from the ground floor up)
Z_PAR = Z_TOWER + PARAPET                                        # 38.1

# --- E (hollow) face: glass stair at the S end, tartan L1-L7, ~14 m louvre band (-10.6..3.8) over the open drive-level
# undercroft at S Neville St grade (columns on the ~6.5 m bays, loading dock on the back wall 4 m in); solid concrete at
# the S end (u 0-6). OxBlue PTZ #3 (2026-12-03): the glass stair column stands on a concrete pier at about the plaza
# level and runs to the top; the window grid starts just above it.
w = tw["E"]
mb, det = MB(), MB()
STAIR = (0.5, 5.5)                                                # u 0.5..5.5 (rkm-hos-2000-05)
st_h = [(STAIR[0], STAIR[1], Z_FFE + 0.3, Z_TOWER - 0.3)]
skin(w, mb, 0.0, 5.5, Z_FFE, Z_TOWER, st_h, WHITE, cap=True)     # light-grey frame round the stair
openings(w, mb, st_h, GLASS_L, COPPER, COPPER)
mullions(w, det, STAIR[0], STAIR[1], st_h[0][2], st_h[0][3], 1.25,
         transoms=[z for _, z0, z1 in LAB for z in (z0, 0.5 * (z0 + z1)) if z0 > Z_FFE + 0.5])
for sc in STAIR:                                                  # copper edge fins of the stair
    w.box(det, sc - 0.08, sc + 0.08, OFF, OFF + 0.45, Z_FFE, Z_TOWER + 0.6, COPPER)
tartan(w, mb, det, 5.5, U_CORE, 2, LAB, Z_TOWER, cap=True)        # under the core box (the core face rises behind)
tartan(w, mb, det, U_CORE, w.L, 8, LAB, Z_PAR)                    # N of the core: up to the parapet
skin(w, mb, 0.0, U_UC0, Z_BASE, Z_FFE, [], CONC)                  # S end: concrete to the ground
louvre_screen(w, mb, det, U_UC0, w.L, Z_UC, Z_FFE)
w.box(mb, U_UC0, w.L, -0.7, OFF + 0.05, Z_UC - 0.9, Z_UC, CONC, "FDR")      # transfer beam / fascia over the bays
NB = 9
for i in range(1, NB + 1):                                        # undercroft columns, 0.8 m square
    c = U_UC0 + (w.L - U_UC0) * i / NB
    a, b = (c - 0.4, c + 0.4) if i < NB else (w.L - 0.8, w.L)
    w.box(mb, a, b, -0.7, 0.1, drive_z(a) - 0.05, Z_UC - 0.9, CONC, "FBLR")
# drive-level slab / dock apron: top follows S Neville St's grade along u (0.12 over the finished-grade plane)
P0, P1 = w.P(U_UC0, -N_UC, drive_z(U_UC0)), w.P(w.L, -N_UC, drive_z(w.L))
Q0, Q1 = w.P(U_UC0, 0.3, drive_z(U_UC0)), w.P(w.L, 0.3, drive_z(w.L))
mb.face([P0, P1, Q1, Q0], (0, 0, 1), CONC)
mb.face([Q0, Q1, w.P(w.L, 0.3, Z_BASE), w.P(U_UC0, 0.3, Z_BASE)], w.N(0, 1, 0), CONC)
mb.face([P1, Q1, w.P(w.L, 0.3, Z_BASE), w.P(w.L, -N_UC, Z_BASE)], w.N(1, 0, 0), CONC)
wb = Wall("T_UC", (U_UC0, N_UC), (U_LEN, N_UC))                   # undercroft back wall (s = u - 6)
DOCK = [(38.0, 42.0), (43.5, 47.5)]                               # two truck bays (Planning Commission: "two loading
CMP = (49.5, 52.5)                                                # bays and a trash compactor next to Bay 2")
dock_h = [(a, b, drive_z(a + U_UC0) + 0.05, drive_z(a + U_UC0) + 4.3) for a, b in DOCK + [CMP]]
svc_h = [(a, a + 1.8, drive_z(a + U_UC0) + 0.05, drive_z(a + U_UC0) + 2.4) for a in (6.0, 20.0)]   # service doors
skin(wb, mb, 0.0, wb.L, Z_DRIVE - 0.2, Z_UC, dock_h + svc_h, CONC, close_ends=False)
openings(wb, mb, dock_h + svc_h, DARK, CONC, CONC, gw=0.10)
for a, b, z0, z1 in dock_h:                                       # roll-up door ribs + bumpers
    for i in range(1, 7):
        zc = z0 + (z1 - z0) * i / 7
        wb.box(det, a, b, 0.10, 0.14, zc - 0.03, zc + 0.03, DARK, "FTD")
    for sc in (a + 0.3, b - 0.6):
        wb.box(det, sc, sc + 0.3, OFF, OFF + 0.15, z0 + 0.85, z0 + 1.25, DARK)
put(mb, "F_TowerE", "FACADE_E")
put(det, "D_TowerE", "FACADE_E_DETAIL", collide=False)

# --- NE end (toward the Forbes Ave bridge; rkm-forbes-street-view + OxBlue PTZ #1 2026-12-03 from TCS Hall): n 0-13 blind
# tartan to the parapet (dark piers and bands, one copper strip); n 13-24 the loop runs across the tower's end: the academic
# entry (glazed, at the terrace level off the bridge) under a UHPC box with copper fins (L2-L3), the setback storey's
# glazing (16.6-20.8), and from the setback roof a copper-framed glass curtain wall to the parapet. Louvre band below the
# ground floor, concrete under the undercroft end.
w = tw["NE"]
mb, det = MB(), MB()
CW = (13.0, 23.6)
Z_ACAD = round(max(gz(*T(U_LEN + 2.0, 18.5)), Z_FFE - 1.9), 2)   # academic terrace grade at the entry (~2.0)
cw_h = [(CW[0], CW[1], Z_SETB, Z_PAR - 0.5, "u")]
skin(w, mb, 0.0, CW[0], Z_FFE, Z_PAR, [], BRICK)
skin(w, mb, CW[0], w.L, Z_SETB, Z_PAR, cw_h, BRICK, close_ends=False)
openings(w, mb, cw_h, GLASS_L, COPPER, COPPER)
mullions(w, det, CW[0], CW[1], Z_SETB, Z_PAR - 0.5, 1.5,
         transoms=[z0 for _, z0, _ in LAB if z0 > Z_SETB + 0.5])
w.box(mb, CW[0] - 0.4, CW[0] + 0.03, OFF, OFF + 0.3, Z_ACAD, Z_PAR - 0.2, COPPER, "FLRT")     # copper side frames
w.box(mb, CW[1] - 0.03, CW[1] + 0.37, OFF, OFF + 0.3, Z_ACAD, Z_PAR - 0.2, COPPER, "FLRT")
# loop box across the tower end (L2-L3): UHPC with copper fins and a window strip, parapet at the loop's
nb_h = [(CW[0] + 1.0, CW[1] - 1.0, Z_L3 + 0.6, Z_LOOP - 0.6)]
skin(w, mb, CW[0], w.L, Z_L2, Z_LOOP + LOOP_PARAPET, nb_h, CONC, close_ends=False)
openings(w, mb, nb_h, GLASS_L, COPPER, CONC)
fin_n = 12
for i in range(fin_n + 1):
    sc = CW[0] + 0.4 + (CW[1] - CW[0] - 0.8) * i / fin_n
    w.box(det, sc - 0.04, sc + 0.04, OFF, OFF + 0.38, Z_L2 + 0.3, Z_LOOP + LOOP_PARAPET - 0.1, COPPER)
w.box(mb, CW[0], w.L, 0.0, OFF + 0.25, Z_L2, Z_L2 + 0.8, CONC, "FTDLR")                      # soffit band
# setback storey across the tower end (16.6..20.8): glazing, white fascia
sb_h = [(CW[0] + 0.3, CW[1] - 0.3, Z_LOOP + LOOP_PARAPET + 0.1, Z_SETB - 0.6)]
skin(w, mb, CW[0], w.L, Z_LOOP + LOOP_PARAPET, Z_SETB, sb_h, WHITE, close_ends=False)
openings(w, mb, sb_h, GLASS_L, DARK, DARK)
mullions(w, det, sb_h[0][0], sb_h[0][1], sb_h[0][2], sb_h[0][3], 1.5)
# academic entry (ground floor) at the terrace level: glazed, doors
ae_h = [(CW[0] + 0.5, CW[1] - 0.5, Z_ACAD, Z_L2 - 0.5, "u")]
skin(w, mb, CW[0], w.L, Z_ACAD, Z_L2, ae_h, CONC, close_ends=False)
openings(w, mb, ae_h, GLASS_L, DARK, DARK)
mullions(w, det, ae_h[0][0], ae_h[0][1], Z_ACAD, Z_L2 - 0.5, 1.5, transoms=[Z_ACAD + 3.0])
for sc in (CW[0] + 4.0, CW[0] + 6.2):                            # door pair
    w.box(mb, sc, sc + 2.0, GW, GW + 0.12, Z_ACAD, Z_ACAD + 2.6, DARK, "FLRT")
    w.rw(mb, sc + 0.08, sc + 1.92, Z_ACAD, Z_ACAD + 2.52, GW + 0.16, GLASS_D)
skin(w, mb, CW[0], w.L, Z_BASE, Z_ACAD, [], CONC, close_ends=False)
for sc in (3.3, 6.7, 10.0):                                       # blind tartan: piers
    w.box(det, sc - 0.25, sc + 0.25, OFF, OFF + 0.10, Z_FFE, Z_PAR, DARK, "FLR")
for k, f0, f1 in LAB:                                             # ... and floor bands
    w.box(det, 0.0, CW[0] - 0.4, OFF, OFF + 0.06, f0 - 0.15, f0 + 0.25, DARK, "FTD")
w.box(det, 4.8, 5.2, OFF, OFF + 0.12, Z_FFE, Z_PAR, COPPER, "FLR")  # one copper strip
louvre_screen(w, mb, det, 0.0, CW[0], Z_UC, Z_FFE)
w.box(mb, 0.0, N_UC + 0.7, -0.7, OFF + 0.05, Z_UC - 0.9, Z_UC, CONC, "FDR")   # fascia over the undercroft end
skin(w, mb, N_UC, CW[0], Z_BASE, Z_UC, [], CONC)
put(mb, "F_TowerNE", "FACADE_NE")
put(det, "D_TowerNE", "FACADE_NE_DETAIL", collide=False)

# --- W face over the loop: plain brick from the loop roof to L5, tartan on L5-L7 (above the setback storey's green
# roof, 20.8) N of the core; under the core (u 0-16) the light-grey core volume runs from the loop roof to the penthouse
# top (aerial rendering), with a copper-framed glass strip at the SW corner (u 0.5-4.5)
w = tw["W"]
mb, det = MB(), MB()
S_CORE = w.L - U_CORE                                             # s where the core box starts (u = 16)
TW_UP = [f for f in LAB if f[1] >= Z_SETB]                        # L5..L7
skin(w, mb, 0.0, S_CORE, Z_LOOP, TW_UP[0][1], [], BRICK)
tartan(w, mb, det, 0.0, S_CORE, 8, TW_UP, Z_PAR)
GS = (w.L - 4.5, w.L - 0.5)
gs_h = [(GS[0], GS[1], Z_LOOP + 0.6, Z_TOWER)]
skin(w, mb, S_CORE, w.L, Z_LOOP, Z_CORE, gs_h, WHITE, cap=True)
openings(w, mb, gs_h, GLASS_L, COPPER, COPPER)
mullions(w, det, GS[0], GS[1], gs_h[0][2], Z_TOWER, 1.0, transoms=[z0 for _, z0, _ in LAB if z0 > Z_LOOP + 1.0])
w.box(mb, GS[0] - 0.3, GS[0] + 0.03, OFF, OFF + 0.25, gs_h[0][2], Z_TOWER + 0.3, COPPER, "FLRT")
w.box(mb, GS[1] - 0.03, GS[1] + 0.3, OFF, OFF + 0.25, gs_h[0][2], Z_TOWER + 0.3, COPPER, "FLRT")
for z0 in [f[1] for f in LAB if f[1] > Z_LOOP + 0.5] + [Z_TOWER]:  # panel joints
    w.box(det, S_CORE + 0.3, GS[0] - 0.4, OFF, OFF + 0.05, z0 - 0.08, z0 + 0.08, WHITE, "FTD")
put(mb, "F_TowerW", "FACADE_TOWER_W")
put(det, "D_TowerW", "FACADE_TOWER_W_DETAIL", collide=False)

# --- S end: light grey metal-panel field across the full width (to the penthouse top), board-formed concrete below the
# ground floor with garage screens toward the museum drive (secondary garage entry off the lower Museum Access Drive)
w = tw["S"]
mb, det = MB(), MB()
skin(w, mb, 0.0, w.L, Z_FFE, Z_CORE, [], WHITE, cap=True)
gh = garage_holes(w, 0.0, w.L - 0.5)
skin(w, mb, 0.0, w.L, Z_BASE, Z_FFE, gh, CONC)
garage_fill(w, mb, det, gh)
for z0 in [f[1] for f in LAB[1:]] + [Z_TOWER]:                    # panel joints: floor-line reveal bands
    w.box(det, 0.3, w.L - 0.3, OFF, OFF + 0.05, z0 - 0.08, z0 + 0.08, WHITE, "FTD")
for i in range(1, 12):                                            # vertical panel joints, 2 m
    sc = i * 2.0
    w.box(det, sc - 0.03, sc + 0.03, OFF, OFF + 0.05, Z_L2, Z_CORE - 0.4, WHITE, "FLR")
put(mb, "F_TowerS", "FACADE_S")
put(det, "D_TowerS", "FACADE_S_DETAIL", collide=False)

# --- penthouse (core box above the roof) on the E, NE-facing and W sides: louvred plant-room bands + coping
mb, det = MB(), MB()
pen_E = Wall("P_E", (0.0, 0.0), (U_CORE, 0.0))
pen_N = Wall("P_N", (U_CORE, 0.0), (U_CORE, N_TOWER))
pen_W = Wall("P_W", (U_CORE, N_TOWER), (0.0, N_TOWER))
for pw, s_corner, sign in ((pen_E, U_CORE, 1),):                  # flush with the brick skin below (W: F_TowerW)
    pw.rw(mb, 0.0, pw.L, Z_TOWER, Z_CORE, OFF, WHITE)
    pw.rs(mb, s_corner, 0.0, OFF, Z_TOWER, Z_CORE, WHITE, sign)
    pw.rz(mb, 0.0, pw.L, 0.0, OFF, Z_CORE, WHITE, 1)
for pw, wv in ((pen_E, OFF + 0.08), (pen_N, 0.08), (pen_W, OFF + 0.08)):
    a, b = 1.5, pw.L - 1.5
    pw.rw(mb, a, b, Z_CORE - 4.2, Z_CORE - 1.2, wv, DARK)
    for i in range(10):
        zc = Z_CORE - 4.2 + (i + 0.5) * 0.3
        pw.box(det, a, b, wv, wv + 0.08, zc - 0.02, zc + 0.02, DARK, "FTD")
put(mb, "F_Penthouse", "ROOFS")
put(det, "D_Penthouse", "ROOFS_DETAIL", collide=False)

# --- tower parapet coping (where the brick runs to the parapet)
mb = MB()
tw["E"].box(mb, U_CORE, tw["E"].L, -PAR_T, OFF + 0.05, Z_PAR, Z_PAR + 0.10, DARK, "FTDR")
tw["NE"].box(mb, -(OFF + 0.05), tw["NE"].L + OFF + 0.05, -PAR_T, OFF + 0.05, Z_PAR, Z_PAR + 0.10, DARK, "FTDLR")
tw["W"].box(mb, 0.0, S_CORE, -PAR_T, OFF + 0.05, Z_PAR, Z_PAR + 0.10, DARK, "FTDL")

# --- rooftop plant: dark louvre faces on the air-handler block, caps on the exhaust stacks
u0, u1, n0, n1, zt = MS["MECH"]
for p0, p1 in (((u0, n0), (u1, n0)), ((u1, n0), (u1, n1)), ((u1, n1), (u0, n1)), ((u0, n1), (u0, n0))):
    mw = Wall("mech", p0, p1)
    for i in range(int(mw.L // 3.4)):
        a = 0.4 + i * 3.4
        mw.rw(mb, a, a + 3.0, Z_TOWER + 0.5, zt - 0.5, 0.08, DARK)
for uc, nc in MS["STACKS"]:
    sw = Wall("stack", (uc - 1.0, nc - 1.0), (uc + 1.0, nc - 1.0))
    sw.box(mb, 0.0, 2.0, -2.0, 0.0, MS["Z_STACK_TOP"], MS["Z_STACK_TOP"] + 0.25, DARK, "FBLRTD")
put(mb, "R_TowerRoof", "ROOFS")


# ------------------------------------------------------------------ loop: Fibonacci UHPC panels, copper trim + fins
def loop_wall(k, ring=LOOP, nm=None):
    return Wall(nm or f"L_{k}", ring[k], ring[(k + 1) % len(ring)])


lw = {k: loop_wall(k) for k in (E_NE, E_CD, E_DE, E_EF, E_S)}
UP = [(0, Z_L2, Z_L3), (1, Z_L3, Z_LOOP)]                       # loop L2..L3, 8.6..16.6
Z_LPAR = Z_LOOP + LOOP_PARAPET                                  # 17.4 (Scaife wing parapet)
PW = (1.0, 1.6, 2.6, 1.0, 1.6, 4.2, 1.0, 2.6, 1.6, 1.0)         # panel widths (Fibonacci-like)
SW_ = (0.55, 0.9, 0.55, 1.2, 0.55, 0.9)                         # slot-window widths
CORNER = 3.6                                                    # copper fin field wrapping each corner


def slot_holes(s0, s1, fl, shift):
    out = []
    for k, z0, z1 in fl:
        i, sc = (3 * k + shift) % len(PW), s0 + 0.4 + (k * 0.85) % 1.7
        j = (2 * k + shift) % len(SW_)
        while True:
            sc += PW[i]
            wdt = SW_[j]
            if sc + wdt > s1 - 0.4:
                break
            out.append((sc, sc + wdt, z0 + 0.35, z1 - 0.35))
            sc += wdt
            i, j = (i + 1) % len(PW), (j + 1) % len(SW_)
    return out


def fin_field(wl, det, s0, s1, z0, z1, pitch=0.6):
    n = max(1, round((s1 - s0) / pitch))
    for i in range(n + 1):
        sc = s0 + (s1 - s0) * i / n
        wl.box(det, sc - 0.035, sc + 0.035, OFF, OFF + 0.38, z0, z1, COPPER)


def loop_upper(k, mb, det, zones=(), big=None, shift=0, slots_in=(), fins=None, joints=(), big3=None):
    """L2-L3 + parapet of loop face k. zones: s ranges that are copper fin fields over glass; big: (s0, s1) of a
    two-storey copper-framed gallery window (L2-L3); big3: (s0, s1) of a one-storey window over L3 with a spandrel band
    at the L3 floor line, running up to the coping (plaza face, OxBlue PTZ #2); slots_in: s ranges with staggered slot
    windows; fins: pitch of copper fins over the opaque UHPC across the face (SW / S); joints: s ranges of plain panels
    with thin copper joints at Fibonacci widths (Forbes, plaza)."""
    w = lw[k]
    holes = []
    for k_, z0, z1 in UP:
        for a, b in zones:
            holes.append((a, b, z0 + 0.5 if k_ else Z_L2 + 1.0, z1))
    if big:
        a, b = big
        holes += [(a, b, Z_L2 + 1.0, Z_L3, "o"), (a, b, Z_L3, Z_LOOP - 0.2, "u")]
    if big3:
        a, b = big3
        holes += [(a, b, Z_L3 - 0.6, Z_L3 + 0.2, "o"), (a, b, Z_L3 + 0.2, Z_LPAR - 0.35, "u")]
    slots = [h for a, b in slots_in for h in slot_holes(a, b, UP, shift)]
    skin(w, mb, 0.0, w.L, Z_L2, Z_LPAR, holes + slots, CONC)
    openings(w, mb, holes, GLASS_L, CONC, CONC)
    openings(w, mb, slots, GLASS_L, COPPER, CONC)
    for a, b in zones:
        fin_field(w, det, a + 0.15, b - 0.15, Z_L2 + 1.0, Z_LOOP)
    for a, b, z0, z1 in slots:                                   # copper trim fin on one jamb of each slot
        w.box(det, a - 0.06, a, OFF, OFF + 0.30, z0 - 0.2, z1 + 0.2, COPPER, "FLRTD")
    if fins:                                                     # copper fins over opaque UHPC
        n = max(1, round((w.L - 1.2) / fins))
        for i in range(n + 1):
            sc = 0.6 + (w.L - 1.2) * i / n
            if any(r and r[0] - 0.7 < sc < r[1] + 0.7 for r in (big, big3)):
                continue
            w.box(det, sc - 0.04, sc + 0.04, OFF, OFF + 0.38, Z_L2 + 1.0, Z_LOOP, COPPER)
    big_s = [r for r in (big, big3) if r]
    for a, b in joints:                                          # thin copper joints between tall UHPC panels
        sc, i = a, shift % len(PW)
        while sc + PW[i] < b:
            sc += PW[i]
            if not any(r[0] - 0.6 < sc < r[1] + 0.6 for r in big_s):
                w.box(det, sc - 0.025, sc + 0.025, OFF, OFF + 0.03, Z_L2 + 1.0, Z_LPAR - 0.05, COPPER, "FLR")
            i = (i + 1) % len(PW)
    for rng, z0, z1, tr in ((big, Z_L2 + 1.0, Z_LOOP - 0.2, [Z_L3, Z_L3 + 2.3]),
                            (big3, Z_L3 - 0.6, Z_LPAR - 0.35, [Z_L3 + 0.2])):
        if not rng:
            continue
        a, b = rng
        zt = min(z1 + 0.45, Z_LPAR - 0.02)
        # copper frame, 0.03 into the opening so its faces never share a plane with the UHPC reveals
        w.box(mb, a - 0.45, a + 0.03, 0.0, OFF + 0.45, z0, zt, COPPER, "FLRD")
        w.box(mb, b - 0.03, b + 0.45, 0.0, OFF + 0.45, z0, zt, COPPER, "FLRD")
        w.box(mb, a + 0.03, b - 0.03, 0.0, OFF + 0.45, z1 - 0.03, zt, COPPER, "FTD")
        mullions(w, det, a, b, z0, z1, 1.6, transoms=tr)
    # deep L2 floor-line band (short panels), continuous; parapet coping
    w.box(mb, 0.0, w.L, 0.0, OFF + 0.25, Z_L2, Z_L2 + 1.0, CONC, "FTDLR")
    w.box(mb, 0.0, w.L, -PAR_T, OFF + 0.05, Z_LPAR, Z_LPAR + 0.10, CONC, "FTDLR")
    for k_, z0, z1 in UP[1:]:                                    # floor-line joints in the panels
        segs = [(0.0, w.L)]
        for r in big_s:                                          # not across a window
            segs = [p for s0_, s1_ in segs for p in ((s0_, min(s1_, r[0] - 0.45)), (max(s0_, r[1] + 0.45), s1_))
                    if p[1] - p[0] > 0.05]
        for s0_, s1_ in segs:
            w.box(det, s0_, s1_, OFF, OFF + 0.04, z0 - 0.05, z0 + 0.05, CONC, "FTD")


mb, det = MB(), MB()
# NE face (toward the Forbes Ave bridge): panels, the copper corner at C
w = lw[E_NE]
loop_upper(E_NE, mb, det, [(w.L - CORNER, w.L)], slots_in=[(0.0, w.L - CORNER)], shift=1)
put(mb, "F_LoopNE", "FACADE_NE")
put(det, "D_LoopNE", "FACADE_NE_DETAIL", collide=False)

mb, det = MB(), MB()
w = lw[E_CD]            # Forbes face (C -> D): copper corner at C, slot-window stretch toward C, gallery window
FBIG = (w.L - 38.0, w.L - 18.0)                                  # 18-38 m from D, L2-L3 (corner aerial, r03)
loop_upper(E_CD, mb, det, [(0.0, CORNER)], big=FBIG, slots_in=[(CORNER, FBIG[0] - 1.0)],
           joints=[(FBIG[1] + 0.45, w.L - 0.3)], shift=4)
put(mb, "F_LoopForbes", "FACADE_FORBES")
put(det, "D_LoopForbes", "FACADE_FORBES_DETAIL", collide=False)

mb, det = MB(), MB()
# W plaza face (D -> E), as built (OxBlue PTZ #2 from the Carnegie Museum roof, 2026-12-03): staggered warm-white UHPC
# panels in Fibonacci columns with thin copper joints, no fins; one big copper-framed window over L3 (spandrel band at the
# L3 floor line, up to the coping) about 9.5-21 m from D; copper edges at both corners
w = lw[E_DE]
loop_upper(E_DE, mb, det, big3=(9.5, 21.0), joints=[(0.4, w.L - 0.4)], shift=2)
for a, b in ((-0.03, 0.45), (w.L - 0.45, w.L + 0.03)):          # proud of every plane round it (no z-fight)
    w.box(mb, a, b, 0.0, OFF + 0.30, Z_L2 - 0.04, Z_LPAR + 0.14, COPPER, "FLRTD")
put(mb, "F_LoopW", "FACADE_W")
put(det, "D_LoopW", "FACADE_W_DETAIL", collide=False)

mb, det = MB(), MB()
w = lw[E_EF]                                                     # SW face: copper fins over UHPC
loop_upper(E_EF, mb, det, fins=1.35)
put(mb, "F_LoopSW", "FACADE_SW")
put(det, "D_LoopSW", "FACADE_SW_DETAIL", collide=False)

mb, det = MB(), MB()
w = lw[E_S]                                                      # S face on the museum drive: fins over UHPC
loop_upper(E_S, mb, det, fins=1.35)
put(mb, "F_LoopS", "FACADE_S")
put(det, "D_LoopS", "FACADE_S_DETAIL", collide=False)


# ------------------------------------------------------------------ loop ground floor (3.0..9.0) and base
def storefront(wl, mb, det, s0, s1, z0=Z_FFE, z1=Z_L2, head=0.6, pitch=1.5, transom=Z_FFE + 3.2, glass=GLASS_L):
    h = [(s0, s1, z0, z1 - head, "u")]
    skin(wl, mb, s0, s1, z0, z1, h, CONC)
    openings(wl, mb, h, glass, DARK, DARK)
    mullions(wl, det, s0, s1, z0, z1 - head, pitch, transoms=[transom])
    return h


# NE (P2 -> C'): storefront with louvre-screen panels in front of alternate bays; base with garage screens
w_l1 = Wall("L1_NE", LOOP[E_NE], L1RING[E_CD])
mb, det = MB(), MB()
storefront(w_l1, mb, det, 0.0, w_l1.L)
for a in (2.0, 14.0):
    for i in range(14):
        zc = Z_FFE + 0.5 + i * 0.36
        w_l1.box(det, a, a + 6.0, OFF + 0.05, OFF + 0.17, zc - 0.03, zc + 0.03, DARK, "FTD")
w = lw[E_NE]
gh = garage_holes(w, 0.0, w.L - 1.0)
skin(w, mb, 0.0, w.L, Z_BASE, Z_FFE, gh, CONC)
garage_fill(w, mb, det, gh)
put(mb, "F_LoopNE_L1", "FACADE_NE")
put(det, "D_LoopNE_L1", "FACADE_NE_DETAIL", collide=False)

def door(wl, mb, a, wd, h):
    """door frame box with the glass leaf 0.04 in front of it (no shared plane)"""
    wl.box(mb, a, a + wd, GW, GW + 0.12, Z_FFE, Z_FFE + h, DARK, "FLRT")
    wl.rw(mb, a + 0.08, a + wd - 0.08, Z_FFE, Z_FFE + h - 0.08, GW + 0.16, GLASS_D)


def revolving(wl, mb, RC, RR=1.4, seg=16):
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p0 = wl.P(RC + RR * math.cos(a0), GW + RR * math.sin(a0), Z_FFE)
        p1 = wl.P(RC + RR * math.cos(a1), GW + RR * math.sin(a1), Z_FFE)
        if math.sin(0.5 * (a0 + a1)) > -0.2:
            nrm = wl.N(math.cos(0.5 * (a0 + a1)), math.sin(0.5 * (a0 + a1)), 0)
            mb.face([p0, p1, p1 + Vector((0, 0, 2.6)), p0 + Vector((0, 0, 2.6))], nrm, GLASS_D)
    cap = [wl.P(RC + (RR + 0.1) * math.cos(2 * math.pi * i / seg), GW + (RR + 0.1) * math.sin(2 * math.pi * i / seg),
                Z_FFE + 2.6) for i in range(seg)]
    mb.face(cap, (0, 0, -1), DARK)
    for i in range(seg):
        p0, p1 = cap[i], cap[(i + 1) % seg]
        mb.face([p0, p1, p1 + Vector((0, 0, 0.4)), p0 + Vector((0, 0, 0.4))],
                wl.N(math.cos(2 * math.pi * (i + 0.5) / seg), math.sin(2 * math.pi * (i + 0.5) / seg), 0), DARK)
    mb.face([c + Vector((0, 0, 0.4)) for c in cap], (0, 0, 1), DARK)
    for a in (RC - 3.4, RC + 1.6):                               # flanking swing doors
        door(wl, mb, a, 1.8, 2.6)


# Forbes (C' -> D'): restaurant / gallery storefront behind the colonnade, louvre panels in two stretches, restaurant
# doors (Planning Commission 2024-04-02: the full-service restaurant on Forbes, where the building comes closest to it;
# the ICA's main entrance is off Craig St, on the plaza face)
w = Wall("L1_Forbes", L1RING[E_CD], L1RING[E_DE])
mb, det = MB(), MB()
storefront(w, mb, det, 0.0, w.L)
for a, b in ((8.0, 16.0), (24.0, 30.0)):
    for i in range(12):
        zc = Z_FFE + 0.5 + i * 0.33
        w.box(det, a, b, OFF + 0.05, OFF + 0.17, zc - 0.03, zc + 0.03, DARK, "FTD")
for a in (33.0, 40.0):                                           # restaurant doors (pairs)
    door(w, mb, a, 2.0, 2.5)
put(mb, "F_L1Forbes", "FACADE_FORBES")
put(det, "D_L1Forbes", "FACADE_FORBES_DETAIL", collide=False)

# W plaza (D' -> E'), as built (OxBlue PTZ #2, 2026-12-03): glazing at the Craig St end, the ICA entrance (revolving door
# between swing doors, boarded on the camera) under the big L3 window, then an opaque stretch of dark horizontal louvres
# over grey ribbed panels ("slightly glazed terracotta ribbed-shaped detailing", Planning Commission), a second entrance
# toward the S end and glazing round corner E
w = Wall("L1_W", L1RING[E_DE], L1RING[E_EF])
mb, det = MB(), MB()
storefront(w, mb, det, 0.0, 13.0, glass=GLASS_L)
revolving(w, mb, 9.0)
skin(w, mb, 13.0, 25.0, Z_FFE, Z_L2, [], CONC)
for i in range(13):                                              # louvre slats over the ribbed panels
    zc = Z_FFE + 0.35 + i * 0.33
    w.box(det, 13.3, 24.7, OFF + 0.05, OFF + 0.17, zc - 0.03, zc + 0.03, DARK, "FTD")
for i in range(1, 12):                                           # panel ribs
    sc = 13.0 + i * 1.0
    w.box(det, sc - 0.04, sc + 0.04, OFF, OFF + 0.04, Z_FFE + 0.1, Z_L2 - 0.3, CONC, "FLR")
storefront(w, mb, det, 25.0, w.L, glass=GLASS_L)
door(w, mb, 27.0, 2.0, 2.5)
put(mb, "F_L1W", "FACADE_W")
put(det, "D_L1W", "FACADE_W_DETAIL", collide=False)

# SW (E' -> F) and S (F -> P1): glazing with copper fins (as the floors above), concrete base with garage screens
for k, nm, side in ((E_EF, "SW", "FACADE_SW"), (E_S, "S", "FACADE_S")):
    w0 = lw[k]
    s_start = 0.0
    if k == E_EF:
        # the L1 face starts at E' (the recess corner), which lies on this edge's line
        u_, n_ = L1RING[E_EF]
        s_start = (u_ - w0.p0[0]) * w0.d[0] + (n_ - w0.p0[1]) * w0.d[1]
    mb, det = MB(), MB()
    h = [(s_start + 0.3, w0.L - 0.3, Z_FFE + 0.3, Z_L2 - 0.4)]
    skin(w0, mb, s_start, w0.L, Z_FFE, Z_L2, h, CONC)
    openings(w0, mb, h, GLASS_L, CONC, CONC)
    fin_field(w0, det, s_start + 0.45, w0.L - 0.45, Z_FFE + 0.3, Z_L2)
    gh = garage_holes(w0, 0.0, w0.L) if k == E_S else []          # no garage screens toward the plaza (SW)
    skin(w0, mb, 0.0, w0.L, Z_BASE, Z_FFE, gh, CONC)
    garage_fill(w0, mb, det, gh)
    put(mb, f"F_Loop{nm}_L1", side)
    put(det, f"D_Loop{nm}_L1", side + "_DETAIL", collide=False)


# grade apron on the low sides (review defect 1): the ground floor is at the S Craig corner sidewalk grade (3.8); where
# the 2024 grade (= sim terrain) falls away along Forbes toward C, the S half of the plaza face and the SW face, the
# paving steps down to it: stairs (risers <= 0.17, walkable) up to a 1.7 m drop, planted concrete tiers below that.
def apron(wl, mb, s0, s1, w0=0.0, seg=2.0, max_stair=1.7):
    nseg = max(1, round((s1 - s0) / seg))
    runs = []
    for i in range(nseg):
        a, b = s0 + (s1 - s0) * i / nseg, s0 + (s1 - s0) * (i + 1) / nseg
        g = min(wl.grade(sc, o) for sc in (a + 0.2, 0.5 * (a + b), b - 0.2) for o in (w0 + 0.5, w0 + 1.5))
        drop = Z_FFE - g
        if drop < 0.12:
            kind = None
        elif drop <= max_stair:
            kind = ("stair", math.ceil(drop / 0.17))
        else:
            kind = ("tier", min(5, math.ceil(drop / 0.9)))
        if runs and runs[-1][2] == kind:
            runs[-1][1], runs[-1][3] = b, min(runs[-1][3], g)
        else:
            runs.append([a, b, kind, g])
    count = 0
    for a, b, kind, g in runs:
        if kind is None:
            continue
        typ, n = kind
        rise, run = (Z_FFE - g) / n, (0.35 if typ == "stair" else 1.2)
        zlow = min(wl.grade(sc, o) for sc in (a, 0.5 * (a + b), b) for o in (w0 + 0.3, w0 + n * run * 0.5,
                                                                            w0 + n * run)) - 0.5
        for kk in range(1, n):
            top = Z_FFE - kk * rise
            wa, wz = w0 + (kk - 1) * run, w0 + kk * run
            zf = zlow if kk == n - 1 else top - rise - 0.02
            wl.rw(mb, a, b, zf, top, wz, CONC)
            wl.rs(mb, a, wa, wz, zlow, top, CONC, -1)
            wl.rs(mb, b, wa, wz, zlow, top, CONC, 1)
            wl.rz(mb, a, b, wa, wz, top, GREEN if typ == "tier" else CONC, 1)
            count += 1
    return count


mb = MB()
napr = apron(lw[E_CD], mb, 0.3, lw[E_CD].L - 0.3)
napr += apron(lw[E_DE], mb, 0.3, lw[E_DE].L - 0.3)
napr += apron(lw[E_EF], mb, 0.3, lw[E_EF].L - 0.3, w0=OFF)
napr += apron(lw[E_NE], mb, 0.3, lw[E_NE].L - 0.3, w0=OFF, max_stair=2.1)   # academic terrace (~2.0) up to 3.8
put(mb, "F_GradeApron", "FACADE_W")
print("APRON treads", napr)

# colonnade under the cantilever (Forbes and plaza): round columns 0.7 m, 1.4 m in from the outer face
mb = MB()
COL_R, COL_IN, seg = 0.35, 1.4, 12


def column(u, n):
    x, y = T(u, n)
    ring = [(x + COL_R * math.cos(2 * math.pi * i / seg), y + COL_R * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    for i in range(seg):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % seg]
        a = 2 * math.pi * (i + 0.5) / seg
        mb.face([Vector((x0, y0, Z_FFE)), Vector((x1, y1, Z_FFE)), Vector((x1, y1, Z_L2)), Vector((x0, y0, Z_L2))],
                (math.cos(a), math.sin(a), 0), CONC)


colpts = []
for k in (E_CD, E_DE):
    w = lw[k]
    n_ = max(2, round((w.L - 2 * COL_IN) / 8.0))
    for i in range(n_ + 1):
        if k == E_DE and i == 0:
            continue                                             # corner D column comes from the Forbes run
        sc = COL_IN + (w.L - 2 * COL_IN) * i / n_
        if k == E_CD and i == 0:
            sc = COL_IN + 2.0                                    # clear of the NE face line
        colpts.append(w.tp(sc, -COL_IN))
for u, n in colpts:
    column(u, n)
put(mb, "F_Colonnade", "FACADE_FORBES")

# ------------------------------------------------------------------ setback storey (22.8..27.4) + green roof
mb, det = MB(), MB()
Z_SPAR = Z_SETB + 0.6
for k in range(1, len(SETB)):
    w = Wall(f"S_{k}", SETB[k], SETB[(k + 1) % len(SETB)])
    h = [(0.15, w.L - 0.15, Z_LOOP + 0.15, Z_SETB - 0.9)]
    skin(w, mb, 0.0, w.L, Z_LOOP, Z_SPAR, h, WHITE)
    openings(w, mb, h, GLASS_L, DARK, DARK)
    mullions(w, det, 0.15, w.L - 0.15, Z_LOOP + 0.15, Z_SETB - 0.9, 1.5, transoms=[Z_LOOP + 2.6])
    w.box(mb, 0.0, w.L, 0.0, OFF + 0.9, Z_SETB - 0.9, Z_SETB - 0.75, WHITE, "FTDLR")            # sunshade
    w.box(mb, 0.0, w.L, -PAR_T, OFF + 0.05, Z_SPAR, Z_SPAR + 0.08, DARK, "FTDLR")               # coping
put(mb, "F_Setback", "FACADE_SETBACK")
put(det, "D_Setback", "FACADE_SETBACK_DETAIL", collide=False)

# planted terrace on the loop roof along the plaza, SW and S sides (the green roof steps down to it, aerial rendering):
# 0.3 m of planting inside the parapet between the parapet and the setback storey, and a stair up to the upper green roof
# beside the SW wall of the setback storey (low confidence: renderings only)
mb = MB()
Z_SOIL = Z_LOOP + 0.3
INNER = inset(LOOP, [0.0 if k == 0 else PAR_T for k in range(len(LOOP))])
for k in (E_DE, E_EF, E_S):
    j = (k + 1) % len(LOOP)
    quad = [INNER[k], INNER[j], SETB[j], SETB[k]]
    mb.face([Vector((*T(u, n), Z_SOIL)) for u, n in quad], (0, 0, 1), GREEN)
p, q = INNER[E_DE], SETB[E_DE]                                   # soil edge toward the gravel ledge at corner D
mb.face([Vector((*T(*p), Z_LOOP)), Vector((*T(*q), Z_LOOP)), Vector((*T(*q), Z_SOIL)), Vector((*T(*p), Z_SOIL))],
        Vector((*tvec(-(q[1] - p[1]), q[0] - p[0]), 0)), CONC)
ws = Wall("S_stair", SETB[E_EF], SETB[(E_EF + 1) % len(SETB)])
Z_LAND = Z_SETB + 0.6 + 0.12
NST = math.ceil((Z_LAND - Z_SOIL) / 0.175)
RISE, RUN = (Z_LAND - Z_SOIL) / NST, 0.28
sa = max(0.5, 0.5 * (ws.L - NST * RUN - 1.4))
for kk in range(1, NST + 1):
    a, b = sa + (kk - 1) * RUN, sa + kk * RUN
    ws.box(mb, a, b, 1.3, 2.8, Z_SOIL, Z_SOIL + kk * RISE, CONC, "FBTL" + ("R" if kk == NST else ""))
sb = sa + NST * RUN
ws.box(mb, sb, sb + 1.4, -0.45, 2.8, Z_LAND - 0.25, Z_LAND, CONC, "FTDLR")   # landing over the parapet
print("TERRACE STAIR", NST, "risers", round(RISE, 3), "edge", round(ws.L, 2), "start", round(sa, 2))
put(mb, "R_Terrace", "ROOFS")

# triangular atrium skylight in the green roof against the tower W face (u 25-40; "academic entry" atrium rendering)
mb = MB()
tri = [(25.0, N_TOWER + 0.2), (40.0, N_TOWER + 0.2), (32.5, N_TOWER + 8.5)]
zc0, zc1, zap = Z_SETB, Z_SETB + 0.45, Z_SETB + 1.9
P = [Vector((*T(u, n), zc1)) for u, n in tri]
cu, cn = sum(u for u, _ in tri) / 3, sum(n for _, n in tri) / 3
apex = Vector((*T(cu, cn), zap))
for i in range(3):
    a, b = tri[i], tri[(i + 1) % 3]
    pa0, pb0 = Vector((*T(*a), zc0)), Vector((*T(*b), zc0))
    pa1, pb1 = P[i], P[(i + 1) % 3]
    em = Vector((*T(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])), 0)) - Vector((*T(cu, cn), 0))
    mb.face([pa0, pb0, pb1, pa1], em, CONC)                                       # curb
    mb.face([pa1, pb1, apex], em + Vector((0, 0, em.length)), GLASS_L)           # sloped glazing
put(mb, "R_Skylight", "ROOFS")

# ------------------------------------------------------------------ UVs, report, verify, save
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
            n_ = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n_[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n_.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n_.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n_.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials if m}))
print("COLUMNS", len(colpts), "L1RING", [(round(u, 2), round(n, 2)) for u, n in L1RING])
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
