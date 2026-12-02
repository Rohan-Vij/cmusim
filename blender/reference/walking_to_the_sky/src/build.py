"""Walking to the Sky (Jonathan Borofsky, 2006): build blender/walking_to_the_sky.blend from scratch.

    "<blender.exe>" -b --factory-startup --python blender/reference/walking_to_the_sky/src/build.py

Re-runnable: it starts from an empty scene and overwrites the .blend. Everything is modelled in place in the shared
local frame (X east, Y north, Z = NAVD88 - 272 m), so the glb needs no transform at runtime. Every number below is
measured; NOTES.md lists the source and confidence of each one.

What the sculpture is (2024 lidar, photos 2006-2017, see NOTES.md):
  - a tapered, polished stainless-steel tube, 30.4 m long, rising at 75.2 deg toward bearing 151.7 (SSE), ~0.64 m
    across where it enters the lawn and ~0.26 m at the rounded top; no plinth, it goes straight into the grass;
  - seven painted resin figures walking up it. They stand PERPENDICULAR to the tube (the tube is their floor),
    heads out on its upper (NNW) side, facing the top. The lidar sees each one as a tight band ~1.4-1.7 m out
    from the tube surface;
  - three figures on the lawn looking up: a teenager, and a man holding a small child's hand;
  - a flush bronze plaque in the lawn and an arc of flush in-ground uplights around the north side of the base.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
BLEND = ROOT / "blender" / "walking_to_the_sky.blend"
REF = Path(__file__).resolve().parents[1]
COLL = "WALKING_TO_THE_SKY"

# ------------------------------------------------------------------------------------------- measured
GROUND = 16.28                                   # lawn at the base (lidar class-2 median, DEM 16.286)
BASE = Vector((221.714, -95.338, GROUND))        # tube axis at the lawn (lidar surface fit, src/measure_lidar.py)
ELEV = math.radians(75.20)                       # lidar 75.20 deg (published: 75 deg)
BEAR = math.radians(151.72)                      # leans toward SSE (lidar)
TOP_Z = 45.652                                   # mean of the 4 end-cap returns (29.37 m above the lawn)
AXIS = Vector((math.sin(BEAR) * math.cos(ELEV), math.cos(BEAR) * math.cos(ELEV), math.sin(ELEV)))
LENGTH = (TOP_Z - GROUND) / AXIS.z               # 30.39 m (published: 100 ft = 30.48 m)
TOP = BASE + AXIS * LENGTH
UPN = (Vector((0, 0, 1)) - AXIS * AXIS.z).normalized()   # the tube's upper side (points NNW and up)
RIGHT = AXIS.cross(UPN).normalized()                     # a walker's right hand side
R_BASE, R_TOP = 0.32, 0.13                       # tube radius at the lawn / top (pole width vs walker length in photos, NOTES.md)
SINK = 0.6                                       # the tube continues below the lawn

GROUND_Z = {"teen": 16.257, "man": 16.169, "child": 16.175, "plaque": 16.29}   # DEM under each ground piece


def radius(s):
    return R_BASE + (R_TOP - R_BASE) * max(0.0, min(1.0, s / LENGTH))


def axis_at(s):
    return BASE + AXIS * s


# ------------------------------------------------------------------------------------------- materials
# One shared vocabulary of solid paint colours (the figures are painted resin), reused by name across the model.
PALETTE = {
    "MAT_StainlessSteel": ((0.80, 0.81, 0.83), 1.0, 0.16),
    "MAT_BronzePlaque": ((0.52, 0.38, 0.20), 0.85, 0.40),
    "MAT_BronzePatina": ((0.13, 0.13, 0.13), 0.40, 0.65),
    "MAT_FixtureLens": ((0.70, 0.72, 0.72), 0.10, 0.15),
    "MAT_PaintSkinLight": ((0.86, 0.66, 0.53), 0.0, 0.55),
    "MAT_PaintSkinTan": ((0.72, 0.52, 0.38), 0.0, 0.55),
    "MAT_PaintSkinBrown": ((0.42, 0.28, 0.19), 0.0, 0.55),
    "MAT_PaintHairBlack": ((0.05, 0.045, 0.04), 0.0, 0.6),
    "MAT_PaintHairBrown": ((0.27, 0.16, 0.09), 0.0, 0.6),
    "MAT_PaintHairAuburn": ((0.50, 0.20, 0.09), 0.0, 0.6),
    "MAT_PaintWhite": ((0.90, 0.89, 0.86), 0.0, 0.55),
    "MAT_PaintCream": ((0.88, 0.83, 0.68), 0.0, 0.55),
    "MAT_PaintPaleYellow": ((0.93, 0.87, 0.52), 0.0, 0.55),
    "MAT_PaintYellow": ((0.96, 0.76, 0.12), 0.0, 0.5),
    "MAT_PaintKhaki": ((0.60, 0.47, 0.30), 0.0, 0.6),
    "MAT_PaintRed": ((0.76, 0.10, 0.10), 0.0, 0.5),
    "MAT_PaintPink": ((0.95, 0.74, 0.76), 0.0, 0.55),
    "MAT_PaintTeal": ((0.08, 0.60, 0.58), 0.0, 0.5),
    "MAT_PaintGreen": ((0.16, 0.58, 0.46), 0.0, 0.5),
    "MAT_PaintDarkGreen": ((0.09, 0.24, 0.16), 0.0, 0.6),
    "MAT_PaintForest": ((0.05, 0.12, 0.08), 0.0, 0.6),
    "MAT_PaintRose": ((0.86, 0.36, 0.46), 0.0, 0.55),
    "MAT_PaintJeans": ((0.17, 0.33, 0.62), 0.0, 0.6),
    "MAT_PaintTurquoise": ((0.15, 0.62, 0.82), 0.0, 0.5),
    "MAT_PaintLightBlue": ((0.56, 0.74, 0.90), 0.0, 0.55),
    "MAT_PaintSlate": ((0.40, 0.46, 0.55), 0.0, 0.55),
    "MAT_PaintNavy": ((0.09, 0.11, 0.22), 0.0, 0.6),
    "MAT_PaintCharcoal": ((0.19, 0.19, 0.21), 0.0, 0.6),
    "MAT_PaintBlack": ((0.04, 0.04, 0.045), 0.0, 0.45),
    "MAT_PaintBrown": ((0.30, 0.18, 0.10), 0.0, 0.55),
}


def material(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    col, metal, rough = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*col, 1.0)
    return m


# ------------------------------------------------------------------------------------------- mesh builder
class Builder:
    """Accumulates verts / faces / per-face material names, then makes one mesh object."""

    def __init__(self, xf=None):
        self.v, self.f, self.m, self.flat = [], [], [], []
        self.xf = xf or Matrix.Identity(4)          # local -> world

    def vert(self, p):
        self.v.append(self.xf @ Vector(p))
        return len(self.v) - 1

    def face(self, idx, mat, flat=False):
        self.f.append(tuple(idx))
        self.m.append(mat)
        self.flat.append(flat)

    def ring(self, c, u, v, rx, ry, n, front=0.0, flat_bottom=None):
        """Ring of n points around c in the (u, v) plane, starting at +u, counter-clockwise toward +v.
        front: extra bulge on the +v half (chest, toes). flat_bottom: clamp -v below this (shoe soles)."""
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n
            cu, sv = math.cos(t), math.sin(t)
            ry_k = ry * (1 + front if sv > 0 else 1.0)
            vv = sv * ry_k
            if flat_bottom is not None:
                vv = max(vv, -flat_bottom)
            out.append(self.vert(Vector(c) + Vector(u) * (cu * rx) + Vector(v) * vv))
        return out

    def loft(self, rings, mats, cap0=True, cap1=True, cap_mats=None):
        """Quads between consecutive rings (mats[i] for the segment i -> i+1), optional end caps."""
        n = len(rings[0])
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(n):
                k2 = (k + 1) % n
                self.face((a[k], a[k2], b[k2], b[k]), mats[i])
        cm = cap_mats or (mats[0], mats[-1])
        if cap0:
            self.face(tuple(reversed(rings[0])), cm[0])
        if cap1:
            self.face(tuple(rings[-1]), cm[1])

    def build(self, name, coll, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        mats = sorted(set(self.m))
        for mn in mats:
            me.materials.append(material(mn))
        for p, mn, fl in zip(me.polygons, self.m, self.flat):
            p.material_index = mats.index(mn)
            p.use_smooth = smooth and not fl
        me.validate()
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def frame_for(d, ref):
    """(u, v) with u x v = d (unit), u as close to `ref` as possible."""
    d = Vector(d).normalized()
    u = Vector(ref) - d * Vector(ref).dot(d)
    if u.length < 1e-6:
        u = Vector((1, 0, 0)) - d * d.x
    u.normalize()
    v = d.cross(u)
    return u, v


def two_bone(root, target, l1, l2, bend):
    """Joint of a two-bone chain root -> joint -> target that bends toward `bend`."""
    d = target - root
    dist = min(d.length, l1 + l2 - 1e-4)
    u = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    b = (bend - u * bend.dot(u)).normalized()
    return root + u * a + b * h


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, Vector(axis))


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
BOX = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))   # corners (-,-,-) (+,-,-) (+,+,-) (-,+,-), then z+

# ------------------------------------------------------------------------------------------- body proportions
# Fractions of standing height. Adult from standard figure-drawing canons (7.5 heads); child ~5 heads. A figure's
# `age` blends the two (0 = small child, 1 = adult), so a ~11-year-old sits in between.
ADULT = dict(ankle=.049, knee=.284, hip=.517, waist=.611, chest=.728, sh_z=.818, sh_x=.106, neck=.853, head_c=.934,
             head_h=.066, head_rx=.046, head_ry=.056, hip_x=.054, uarm=.172, farm=.150, hand=.104, foot=.150,
             pel_x=.097, pel_y=.064, wst_x=.083, wst_y=.056, chs_x=.098, chs_y=.064, neck_r=.031,
             thigh_r=.051, knee_r=.033, calf_r=.036, ankle_r=.023, uarm_r=.030, elbow_r=.023, wrist_r=.018)
CHILD = dict(ankle=.056, knee=.272, hip=.492, waist=.592, chest=.700, sh_z=.796, sh_x=.112, neck=.826, head_c=.906,
             head_h=.094, head_rx=.070, head_ry=.082, hip_x=.062, uarm=.158, farm=.138, hand=.094, foot=.150,
             pel_x=.100, pel_y=.072, wst_x=.096, wst_y=.070, chs_x=.102, chs_y=.072, neck_r=.036,
             thigh_r=.056, knee_r=.040, calf_r=.040, ankle_r=.028, uarm_r=.033, elbow_r=.027, wrist_r=.022)
FEMALE = dict(sh_x=.096, pel_x=.104, pel_y=.068, wst_x=.074, wst_y=.054, chs_x=.090, chs_y=.064, neck_r=.028,
              thigh_r=.054, uarm_r=.026, elbow_r=.020, wrist_r=.016, hip_x=.057)


def proportions(height, age=1.0, female=False):
    p = {k: CHILD[k] + (ADULT[k] - CHILD[k]) * age for k in ADULT}
    if female:
        for k, v in FEMALE.items():
            p[k] = p[k] + (v - ADULT[k]) * age
    return {k: v * height for k, v in p.items()}


# ------------------------------------------------------------------------------------------- one figure
# A figure is generated in its own frame (x right, y forward, z up, origin on the floor between the feet) and
# placed with a 4x4 matrix: on the lawn the floor is the ground, on the pole it is the tube's upper surface line.
#
# spec keys:
#   height, age, female, look (head pitch up, deg), yaw (head turn, deg), lean (torso pitch, + forward),
#   stride (half step, m; 0 = standing), lead ('R' or 'L': which foot is in front), stance (feet apart, m),
#   arms: {'R': (flex, abduct, elbow), 'L': (...)} in degrees (flex + swings forward / up, abduct + outward),
#   arm_ik: {'R': Vector target in figure frame} (overrides the angles), colours (see FIGURES), extras
SEG = 10      # limb ring sides
TSEG = 14     # torso ring sides
HLAT, HLON = 9, 14   # head grid
DETAIL = {"pole": (10, 14, 9, 14), "lawn": (12, 18, 11, 16)}   # walkers are >= 5 m away; the onlookers are at arm's length. Total stays < 16k so the far shell (src/heroes/proxies.ts SHELL_BUDGET) keeps the figures


def set_detail(kind):
    global SEG, TSEG, HLAT, HLON
    SEG, TSEG, HLAT, HLON = DETAIL[kind]


def figure(spec, xf, b, mb=None, ground_xf=None):
    """Adds one figure to Builder b (detailed) and to mb (coarse stand-in inside it, for shadow/collision)."""
    H = spec["height"]
    P = proportions(H, spec.get("age", 1.0), spec.get("female", False))
    col = spec["colours"]
    skin, hair, top, bottom, shoe = col["skin"], col["hair"], col["top"], col["bottom"], col["shoes"]
    sleeve = spec.get("sleeves", "short")
    skirt = col.get("skirt")
    stride = spec.get("stride", 0.0)
    lead = 1 if spec.get("lead", "R") == "R" else -1
    stance = spec.get("stance", P["hip_x"] * 1.7)
    thigh = P["hip"] - P["knee"]
    shin = P["knee"] - P["ankle"]

    # ---- feet / legs (IK onto the floor)
    feet = {}
    for side in (1, -1):
        fwd = stride if side == lead else -stride
        heel_up = 22.0 if (stride > 0 and side != lead) else 0.0
        toe_out = spec.get("toe_out", 6.0) * side
        feet[side] = (Vector((side * stance / 2, fwd, 0.0)), heel_up, toe_out)
    # back foot rolls onto its toes: its ankle rises; the pelvis drops until both legs reach
    reach = (thigh + shin) * 0.985
    ankles = {}
    for side, (pt, heel_up, toe_out) in feet.items():
        pitch = math.radians(heel_up)
        bf, ah = 0.54 * P["foot"], P["ankle"]
        # the foot pivots about its ball, which stays on the floor
        ank = pt + Vector((0, bf, 0)) + Vector((0, -bf * math.cos(pitch) + ah * math.sin(pitch),
                                                bf * math.sin(pitch) + ah * math.cos(pitch)))
        ankles[side] = ank
    hip_z = P["hip"]
    for side, ank in ankles.items():
        hj = Vector((side * P["hip_x"], 0, 0))
        dxy = (Vector((hj.x, hj.y, 0)) - Vector((ank.x, ank.y, 0))).length
        hip_z = min(hip_z, ank.z + math.sqrt(max(reach * reach - dxy * dxy, 0.01)))
    lean = spec.get("lean", 0.0)
    pelvis = Vector((0, 0.01 * H * math.sin(math.radians(lean)), hip_z))
    twist = 4.0 * lead if stride > 0 else 0.0               # pelvis turns with the leading leg
    Rp = rot(Z, twist)
    for side in (1, -1):
        hj = pelvis + Rp @ Vector((side * P["hip_x"], 0, 0))
        ank = ankles[side]
        knee = two_bone(hj, ank, thigh, shin, Y + Z * 0.15)
        pt, heel_up, toe_out = feet[side]
        trouser = not skirt and not spec.get("shorts")
        lmat = bottom if trouser else skin
        r_th = P["thigh_r"] * (1.12 if trouser else 1.0)
        r_kn = P["knee_r"] * (1.25 if trouser else 1.0)
        r_ca = P["calf_r"] * (1.15 if trouser else 1.0)
        r_an = P["ankle_r"] * (1.45 if trouser else 1.0)
        th_d, sh_d = (knee - hj).normalized(), (ank - knee).normalized()
        kn_d = (th_d + sh_d).normalized()
        rings = []
        for c, d, r, ry in ((hj + Z * 0.02 * H, th_d, r_th, r_th * 1.05), (hj.lerp(knee, 0.45), th_d, r_th * 0.86, r_th * 0.9),
                            (knee, kn_d, r_kn, r_kn), (knee.lerp(ank, 0.35), sh_d, r_ca, r_ca * 1.08),
                            (ank + Z * 0.012 * H, sh_d, r_an, r_an)):
            u, v = frame_for(d, X)
            rings.append(b.ring(c, u, v, r, ry, SEG))
        if trouser:
            b.loft(rings, [lmat] * 4)
        else:   # bare legs under a skirt
            b.loft(rings, [skin] * 4)
        # shoe: lofted along the foot from heel to toe, flat sole
        pitch = math.radians(heel_up)
        fdir = rot(Z, -toe_out) @ Vector((0, math.cos(pitch), -math.sin(pitch)))
        fup = rot(Z, -toe_out) @ Vector((0, math.sin(pitch), math.cos(pitch)))
        fside = fdir.cross(fup).normalized() * -1
        heel = ank - fup * P["ankle"] - fdir * 0.26 * P["foot"]
        L = P["foot"] * 1.08
        rings = []
        for t, w, h in ((0.0, .13, .15), (0.12, .17, .20), (0.45, .19, .17), (0.75, .19, .12), (0.93, .15, .08), (1.0, .08, .05)):
            hh = h * P["foot"]
            c = heel + fdir * (t * L) + fup * hh
            rings.append(b.ring(c, fside, fup, w * P["foot"], hh, 8, flat_bottom=hh))
        b.loft(rings, [shoe] * 5)
        if mb is not None:
            for a0, a1, r in ((hj, knee, r_th * 0.75), (knee, ank, r_ca * 0.75)):
                u, v = frame_for(a1 - a0, X)
                mb.loft([mb.ring(a0, u, v, r, r, 4), mb.ring(a1, u, v, r * 0.8, r * 0.8, 4)], [lmat])
            u, v = frame_for(fdir, fup)
            mb.loft([mb.ring(heel + fup * 0.03 * H + fdir * 0.03, fside, fup, 0.025 * H, 0.02 * H, 4),
                     mb.ring(heel + fup * 0.02 * H + fdir * L * 0.85, fside, fup, 0.025 * H, 0.015 * H, 4)], [shoe])

    # ---- torso: rings up a leaning spine
    Rt = rot(X, -lean) @ rot(Z, -twist * 1.5)                # shoulders counter-rotate against the pelvis
    base_c = pelvis

    def tpt(p):   # torso-frame point (relative to the hip joints' level) -> figure frame
        return base_c + Rt @ Vector(p)

    tu, tv = Rt @ X, Rt @ Y
    hz = hip_z
    lv = lambda z: z - P["hip"]                            # level relative to the nominal hip height
    torso_levels = [
        (lv(P["hip"]) - 0.025 * H, P["pel_x"] * 0.82, P["pel_y"] * 0.86, 0.0, bottom if not skirt else skirt),
        (lv(P["hip"]) + 0.03 * H, P["pel_x"], P["pel_y"], 0.0, bottom if not skirt else skirt),
        (lv(P["waist"]) - 0.015 * H, P["wst_x"], P["wst_y"], 0.0, top),
        (lv(P["chest"]), P["chs_x"], P["chs_y"], 0.18 if spec.get("female") and spec.get("age", 1) > 0.8 else 0.05, top),
        (lv(P["sh_z"]) - 0.02 * H, max(P["chs_x"] * 1.04, P["sh_x"] * 1.02), P["chs_y"] * 0.92, 0.04, top),
        (lv(P["sh_z"]) + 0.006 * H, P["sh_x"] * 0.97, P["chs_y"] * 0.78, 0.0, top),
        (lv(P["sh_z"]) + 0.024 * H, P["sh_x"] * 0.66, P["chs_y"] * 0.62, 0.0, top),
        (lv(P["neck"]), P["neck_r"] * 1.15, P["neck_r"] * 1.1, 0.0, skin),
        (lv(P["neck"]) + 0.035 * H, P["neck_r"], P["neck_r"], 0.0, skin),
    ]
    rings = [b.ring(tpt((0, 0, z)), tu, tv, rx, ry, TSEG, front=fr) for z, rx, ry, fr, _ in torso_levels]
    low = skirt or bottom
    seg_mats = [low, low, top, top, top, top, top, skin]   # trousers up to the waist, shirt to the neckline, neck
    b.loft(rings, seg_mats, cap_mats=(low, skin))
    if mb is not None:
        mb.loft([mb.ring(tpt((0, 0, lv(P["hip"]))), tu, tv, P["pel_x"] * 0.8, P["pel_y"] * 0.75, 6),
                 mb.ring(tpt((0, 0, lv(P["chest"]))), tu, tv, P["chs_x"] * 0.8, P["chs_y"] * 0.75, 6),
                 mb.ring(tpt((0, 0, lv(P["sh_z"]) + 0.01 * H)), tu, tv, P["sh_x"] * 0.6, P["chs_y"] * 0.55, 6)],
                [top, top])
    if skirt:
        knees_y = stride * 0.25
        hem_z = lv(P["knee"]) + spec.get("hem", 0.06) * H
        b.loft([b.ring(tpt((0, knees_y, hem_z)), tu, tv, P["pel_x"] * 1.45 + stride * 0.15, P["pel_y"] * 1.55 + stride * 0.35, TSEG),
                b.ring(tpt((0, 0, lv(P["hip"]) + 0.03 * H)), tu, tv, P["pel_x"] * 1.1, P["pel_y"] * 1.12, TSEG),
                b.ring(tpt((0, 0, lv(P["waist"]) - 0.012 * H)), tu, tv, P["wst_x"] * 1.06, P["wst_y"] * 1.07, TSEG)],
               [skirt, skirt], cap1=False)

    # ---- head: tilted back to look up, hair by face region, small nose
    neck_top = tpt((0, 0, lv(P["neck"]) + 0.035 * H))
    Rh = Rt @ rot(X, spec.get("look", 0.0)) @ rot(Z, spec.get("yaw", 0.0))
    hu, hv, hw = Rh @ X, Rh @ Y, Rh @ Z
    hc = neck_top + hw * (P["head_h"] * 0.78) + hv * (P["head_ry"] * 0.10)
    rx, ry, rz = P["head_rx"], P["head_ry"], P["head_h"]
    nlat, nlon = HLAT, HLON
    grid = []
    for i in range(1, nlat):
        phi = -math.pi / 2 + math.pi * i / nlat
        zz, rr = math.sin(phi), math.cos(phi)
        jaw = 0.82 + 0.18 * min(1.0, (zz + 1.0) * 1.2)          # narrower jaw
        row = []
        for k in range(nlon):
            th = 2 * math.pi * k / nlon
            cx, cy = math.cos(th), math.sin(th)
            fwd = 1.08 if (cy > 0 and zz < 0.2) else 1.0          # face sits slightly forward
            row.append(b.vert(hc + hu * (rx * rr * cx * jaw) + hv * (ry * rr * cy * fwd) + hw * (rz * zz)))
        grid.append(row)
    bot = b.vert(hc - hw * rz * 0.97 + hv * ry * 0.25)
    topv = b.vert(hc + hw * rz)
    long_hair = spec.get("hair_style") == "long"
    cap = col.get("cap")

    def head_mat(cx, cy, zz):
        if cap and zz > 0.38 - 0.05 * cy:
            return cap
        line = 0.18 + 0.38 * cy if not long_hair else 0.30 * cy - 0.05
        if spec.get("bald"):
            return skin
        return hair if zz > line else skin

    for i in range(nlat - 2):
        phi = -math.pi / 2 + math.pi * (i + 1.5) / nlat
        zz = math.sin(phi)
        for k in range(nlon):
            th = 2 * math.pi * (k + 0.5) / nlon
            k2 = (k + 1) % nlon
            b.face((grid[i][k], grid[i][k2], grid[i + 1][k2], grid[i + 1][k]), head_mat(math.cos(th), math.sin(th), zz))
    for k in range(nlon):
        k2 = (k + 1) % nlon
        th = 2 * math.pi * (k + 0.5) / nlon
        b.face((bot, grid[0][k2], grid[0][k]), head_mat(math.cos(th), math.sin(th), -1.0))
        b.face((grid[-1][k], grid[-1][k2], topv), head_mat(math.cos(th), math.sin(th), 1.0))
    # nose
    nb = hc + hv * (ry * 1.0) - hw * (rz * 0.12)
    n0 = b.vert(nb + hu * rx * 0.16 - hw * rz * 0.10)
    n1 = b.vert(nb - hu * rx * 0.16 - hw * rz * 0.10)
    n2 = b.vert(nb + hw * rz * 0.22 - hv * ry * 0.05)
    n3 = b.vert(nb + hv * ry * 0.13 - hw * rz * 0.06)
    for f in ((n0, n3, n2), (n2, n3, n1), (n0, n1, n3)):
        b.face(f, skin, flat=True)
    if long_hair:   # hair falling to the shoulders behind the head
        b.loft([b.ring(hc - hv * ry * 0.75 - hw * rz * 1.75, hu, hv, rx * 1.15, ry * 0.30, 10),
                b.ring(hc - hv * ry * 0.55 - hw * rz * 0.85, hu, hv, rx * 1.20, ry * 0.45, 10),
                b.ring(hc - hv * ry * 0.35 + hw * rz * 0.10, hu, hv, rx * 1.08, ry * 0.70, 10)], [hair, hair])
    if spec.get("hair_style") == "pigtails":
        for side in (1, -1):
            c0 = hc + hu * (rx * 1.02 * side) - hv * ry * 0.25 + hw * rz * 0.05
            d = (hu * side * 0.45 - hw).normalized()
            u, v = frame_for(d, hv)
            b.loft([b.ring(c0, u, v, rx * 0.22, rx * 0.22, 6), b.ring(c0 + d * rz * 0.6, u, v, rx * 0.30, rx * 0.28, 6),
                    b.ring(c0 + d * rz * 1.15, u, v, rx * 0.12, rx * 0.12, 6)], [hair, hair])
    if spec.get("hair_style") == "bob":
        b.loft([b.ring(hc - hw * rz * 0.60 - hv * ry * 0.15, hu, hv, rx * 1.18, ry * 1.00, 12),
                b.ring(hc - hw * rz * 0.25 - hv * ry * 0.1, hu, hv, rx * 1.22, ry * 1.08, 12),
                b.ring(hc + hw * rz * 0.35, hu, hv, rx * 1.12, ry * 1.06, 12)], [hair, hair], cap0=False, cap1=False)
    if cap:   # baseball cap brim
        c0 = hc + hw * rz * 0.36 + hv * ry * 0.80
        bu = hu * rx * 0.72
        bv = hv * ry * 0.75 - hw * rz * 0.12
        q = [b.vert(c0 - bu), b.vert(c0 + bu), b.vert(c0 + bu * 0.75 + bv), b.vert(c0 - bu * 0.75 + bv),
             b.vert(c0 - bu + hw * 0.012), b.vert(c0 + bu + hw * 0.012), b.vert(c0 + bu * 0.75 + bv + hw * 0.012),
             b.vert(c0 - bu * 0.75 + bv + hw * 0.012)]
        for f in BOX:
            b.face(tuple(q[i] for i in f), cap, flat=True)
    if mb is not None:
        u, v = frame_for(hw, hu)
        mb.loft([mb.ring(hc - hw * rz * 0.8, u, v, rx * 0.8, ry * 0.8, 5), mb.ring(hc + hw * rz * 0.8, u, v, rx * 0.8, ry * 0.8, 5)],
                [skin])

    # ---- arms
    hands = {}
    for side in (1, -1):
        key = "R" if side == 1 else "L"
        shj = tpt((side * P["sh_x"], -0.005 * H, lv(P["sh_z"]) - 0.01 * H))
        ik = spec.get("arm_ik", {}).get(key)
        if ik is not None:
            wrist = Vector(ik) - (Vector(ik) - shj).normalized() * 0.5 * P["hand"]
            elbow = two_bone(shj, wrist, P["uarm"], P["farm"], -Y * 0.3 + X * side * 0.2 - Z)
            if (wrist - shj).length > P["uarm"] + P["farm"]:
                wrist = elbow + (wrist - elbow).normalized() * P["farm"]
            hdir = (wrist - elbow).normalized()
        else:
            flex, abd, elb = spec["arms"][key]
            f, a = math.radians(flex), math.radians(abd)
            dua = Vector((side * math.sin(a), math.sin(f) * math.cos(a), -math.cos(f) * math.cos(a))).normalized()
            dua = Rt @ dua
            hinge = (Rt @ X) - dua * (Rt @ X).dot(dua)
            hinge = hinge.normalized() if hinge.length > 1e-4 else Rt @ Y
            dfa = Matrix.Rotation(math.radians(elb), 3, hinge) @ dua
            elbow = shj + dua * P["uarm"]
            wrist = elbow + dfa * P["farm"]
            hdir = dfa
        ua_d, fa_d = (elbow - shj).normalized(), (wrist - elbow).normalized()
        el_d = (ua_d + fa_d).normalized()
        u0, v0 = frame_for(ua_d, Rt @ Y)
        ue, ve = frame_for(el_d, Rt @ Y)
        uf, vf = frame_for(fa_d, Rt @ Y)
        ra, re, rw = P["uarm_r"], P["elbow_r"], P["wrist_r"]
        cloth = 1.18
        slv = col.get("sleeve", top)
        if sleeve == "long":
            rings = [b.ring(shj + ua_d * 0.04 * H, u0, v0, ra * 1.02, ra * 1.02, SEG), b.ring(shj.lerp(elbow, 0.5), u0, v0, ra * cloth, ra * cloth, SEG),
                     b.ring(elbow, ue, ve, re * 1.35, re * 1.35, SEG), b.ring(elbow.lerp(wrist, 0.9), uf, vf, rw * 1.6, rw * 1.6, SEG),
                     b.ring(elbow.lerp(wrist, 0.92), uf, vf, rw * 1.05, rw * 1.05, SEG), b.ring(wrist, uf, vf, rw, rw * 0.85, SEG)]
            b.loft(rings, [slv, slv, slv, slv, skin], cap0=False, cap_mats=(slv, skin))
        else:
            hem = shj.lerp(elbow, 0.55 if sleeve == "short" else 0.30)
            rings = [b.ring(shj + ua_d * 0.04 * H, u0, v0, ra * 1.0, ra * 1.0, SEG), b.ring(hem, u0, v0, ra * 1.12, ra * 1.12, SEG),
                     b.ring(hem + ua_d * 0.004, u0, v0, ra * 0.98, ra * 0.98, SEG), b.ring(elbow, ue, ve, re, re, SEG),
                     b.ring(elbow.lerp(wrist, 0.4), uf, vf, re * 1.1, re * 1.0, SEG), b.ring(wrist, uf, vf, rw, rw * 0.85, SEG)]
            b.loft(rings, [slv, slv, skin, skin, skin], cap0=False)
        # hand: a mitten lofted from the wrist to the fingertips, palm facing the body
        hu_, hv_ = frame_for(hdir, Rt @ X * side)
        hl = P["hand"]
        hr = [b.ring(wrist, hu_, hv_, rw * 1.0, rw * 0.75, 8),
              b.ring(wrist + hdir * hl * 0.35, hu_, hv_, rw * 1.55, rw * 0.70, 8),
              b.ring(wrist + hdir * hl * 0.65, hu_, hv_, rw * 1.45, rw * 0.62, 8),
              b.ring(wrist + hdir * hl * 0.95, hu_, hv_, rw * 0.80, rw * 0.45, 8)]
        b.loft(hr, [skin] * 3)
        hands[key] = wrist + hdir * hl * 0.5
        if mb is not None:
            for a0, a1, r in ((shj, elbow, ra * 0.7), (elbow, wrist, rw * 0.7)):
                u, v = frame_for(a1 - a0, X)
                mb.loft([mb.ring(a0, u, v, r, r, 4), mb.ring(a1, u, v, r * 0.85, r * 0.85, 4)], [top])
        if spec.get("briefcase") == key:   # hangs from the hand, in the figure's own "down"
            hb = hands[key]
            w, t_, h = 0.44 * H / 1.76, 0.10 * H / 1.76, 0.33 * H / 1.76
            c = hb - Rt @ Z * (h / 2 + 0.03)
            cu, cv, cw = Rt @ X, Rt @ Y, Rt @ Z
            q = [b.vert(c + cu * sx * t_ / 2 + cv * sy * w / 2 + cw * sz * h / 2)
                 for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
            for f in BOX:
                b.face(tuple(q[i] for i in f), col["briefcase"], flat=True)
            if mb is not None:
                mb.loft([mb.ring(c - cw * h * 0.45, cv, cu, w * 0.45, t_ * 0.4, 4), mb.ring(c + cw * h * 0.45, cv, cu, w * 0.45, t_ * 0.4, 4)],
                        [col["briefcase"]])
    head_top = hc + hw * rz
    return {"head_top": xf @ head_top, "hands": {k: xf @ v for k, v in hands.items()},
            "reach": (head_top.z if ground_xf is None else None)}


# ------------------------------------------------------------------------------------------- the figures
def C(skin, hair, top, bottom, shoes, **kw):
    d = dict(skin=skin, hair=hair, top=top, bottom=bottom, shoes=shoes)
    d.update(kw)
    return d


# On the tube, bottom to top. s = arc length of the feet from the lawn (lidar band centres, measure_lidar.py);
# height from the lidar reach (band reach above the tube surface + ~0.06 m the scan misses on the crown);
# clothes and poses from photos 2008 (Wikimedia), ~2010 (CMU, via My Modern Met), 2014 night (Wikimedia),
# 2017 (Flickr). Leads alternate as in the photos.
WALKERS = [
    dict(name="WhiteTee", s=5.93, height=1.68, lean=3, stride=0.33, lead="L",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairBlack", "MAT_PaintWhite", "MAT_PaintJeans", "MAT_PaintBlack"),
         arms={"R": (150, 12, 12), "L": (-32, 6, 18)}, look=8),
    dict(name="Businessman", s=10.19, height=1.74, lean=-3, stride=0.36, lead="R",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairBlack", "MAT_PaintSlate", "MAT_PaintSlate", "MAT_PaintBlack",
                   briefcase="MAT_PaintBlack"), sleeves="long",
         arms={"R": (-8, 8, 8), "L": (70, 10, 55)}, briefcase="R"),
    dict(name="Girl", s=14.29, height=1.43, age=0.55, female=True, lean=-4, stride=0.26, lead="L",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairAuburn", "MAT_PaintPink", "MAT_PaintRed", "MAT_PaintLightBlue",
                   skirt="MAT_PaintRed"), hair_style="pigtails", hem=0.03,
         arms={"R": (-25, 10, 20), "L": (135, 28, 35)}),
    dict(name="KhakiMan", s=17.73, height=1.72, lean=-1, stride=0.36, lead="R",
         colours=C("MAT_PaintSkinTan", "MAT_PaintHairBrown", "MAT_PaintCream", "MAT_PaintKhaki", "MAT_PaintBrown"),
         arms={"R": (-28, 8, 25), "L": (38, 10, 50)}),
    dict(name="TealTee", s=21.06, height=1.73, lean=2, stride=0.35, lead="L",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairBlack", "MAT_PaintTeal", "MAT_PaintJeans", "MAT_PaintWhite"),
         arms={"R": (58, 12, 18), "L": (-62, 10, 16)}, look=6),
    dict(name="YellowSkirt", s=24.04, height=1.60, female=True, lean=1, stride=0.30, lead="R",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairAuburn", "MAT_PaintWhite", "MAT_PaintYellow", "MAT_PaintRed",
                   skirt="MAT_PaintYellow", sleeve="MAT_PaintRose"), hair_style="bob", sleeves="long",
         arms={"R": (-58, 22, 14), "L": (14, 30, 18)}),
    dict(name="DarkGreen", s=27.72, height=1.50, age=0.85, lean=4, stride=0.30, lead="L",
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairBlack", "MAT_PaintDarkGreen", "MAT_PaintForest", "MAT_PaintBlack"),
         sleeves="long", arms={"R": (24, 8, 16), "L": (-22, 8, 12)}),
]

# On the lawn, looking up at the tube: positions from the lidar (teen: 3 returns on both flight days, man: 4) and
# Street View bearings; clothes and arms from photos 2006 (father + child from behind), 2008, 2014 night and the
# 2015+ Flickr view, 2023 HMdb photos (the teen: teal-green tee, turquoise jeans, grey cap, left hand at the chest).
TUBE_MID = BASE + AXIS * 14.0


def facing_to(x, y, target):
    d = Vector((target.x - x, target.y - y, 0)).normalized()
    return d


GROUND_FIGS = [
    dict(name="Teen", at=(219.13, -94.89), z="teen", height=1.58, age=0.85, look=42, lean=-5, stance=0.24,
         colours=C("MAT_PaintSkinLight", "MAT_PaintHairAuburn", "MAT_PaintGreen", "MAT_PaintTurquoise", "MAT_PaintWhite",
                   cap="MAT_PaintSlate"),
         arms={"R": (4, 9, 12), "L": (30, -14, 108)}),
    dict(name="Father", at=(222.25, -91.85), z="man", height=1.74, look=38, lean=-4, stance=0.26,
         colours=C("MAT_PaintSkinBrown", "MAT_PaintHairBlack", "MAT_PaintPaleYellow", "MAT_PaintCharcoal", "MAT_PaintBlack"),
         sleeves="long", arms={"R": (12, 26, 12), "L": (4, 8, 12)}),
    dict(name="Child", at=None, z="child", height=1.06, age=0.0, look=40, lean=-3, stance=0.16,
         colours=C("MAT_PaintSkinBrown", "MAT_PaintHairBlack", "MAT_PaintRed", "MAT_PaintLightBlue", "MAT_PaintWhite"),
         sleeves="long", arms={"R": (6, 8, 10), "L": (60, 18, 20)}),
]


def pole_xf(s, lean=0.0):
    """Figure frame on the tube: floor = the tube's top line at arc length s, z = surface normal (UPN), y = up the
    tube. The feet sit 1 cm into the curved surface."""
    origin = axis_at(s) + UPN * (radius(s) - 0.01)
    yv, zv = AXIS, UPN
    xv = yv.cross(zv)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = xv[i], yv[i], zv[i], origin[i]
    return m


def ground_xf(x, y, z, facing):
    yv = facing.normalized()
    zv = Vector((0, 0, 1))
    xv = yv.cross(zv)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = xv[i], yv[i], zv[i], (x, y, z - 0.015)[i]
    return m


# ------------------------------------------------------------------------------------------- build
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    top = bpy.data.collections.new(COLL)
    sc.collection.children.link(top)
    colls = {}
    for suffix in ("MASSING", "GROUND_FIGURES", "FIGURES_DETAIL", "BASE_DETAIL"):
        c = bpy.data.collections.new(f"{COLL}_{suffix}")
        top.children.link(c)
        colls[suffix] = c

    # ---- the tube: 32 sides, straight taper, sunk below the lawn, domed top
    pb = Builder()
    seg = 32
    rings = []
    for s in (-SINK, 0.0, LENGTH * 0.5, LENGTH - 0.10):
        rings.append(pb.ring(axis_at(s), UPN, RIGHT, radius(max(s, 0)), radius(max(s, 0)), seg))
    for k, (ds, fr) in enumerate(((0.05, 0.86), (0.085, 0.55))):
        rings.append(pb.ring(axis_at(LENGTH - 0.10 + ds), UPN, RIGHT, R_TOP * fr, R_TOP * fr, seg))
    pb.loft(rings, ["MAT_StainlessSteel"] * (len(rings) - 1), cap1=False)
    tip = pb.vert(axis_at(LENGTH))
    for k in range(seg):
        pb.face((rings[-1][k], rings[-1][(k + 1) % seg], tip), "MAT_StainlessSteel")
    # The tube is part of the massing: it is the shadow caster and the collider as it is (~450 triangles), so no
    # hidden duplicate tube is needed. The kit exports every visible object, massing included.
    pb.build("WTTS_Pole", colls["MASSING"])

    # ---- massing: coarse stand-ins kept inside each figure (shadow proxy source; the lawn figures' also collide)
    mwalk = Builder()
    report = []
    set_detail("pole")
    for i, w in enumerate(WALKERS, start=1):
        xf = pole_xf(w["s"])
        fb = Builder(xf)
        mb_local = Builder(xf)
        out = figure(w, xf, fb, mb_local)
        ob = fb.build(f"WTTS_Walker_{i}_{w['name']}", colls["FIGURES_DETAIL"])
        ob["cm_collide"] = 0
        base_i = len(mwalk.v)
        mwalk.v.extend(mb_local.v)
        for f, m, fl in zip(mb_local.f, mb_local.m, mb_local.flat):
            mwalk.face(tuple(base_i + j for j in f), m, fl)
        ht = out["head_top"]
        rel = ht - BASE
        s_ax = rel.dot(AXIS)
        reach = (rel - AXIS * s_ax).length
        report.append({"kind": "walker", "n": i, "name": w["name"], "s": w["s"], "height": w["height"],
                       "headTop": [round(v, 2) for v in ht], "reachFromAxis": round(reach, 2),
                       "headS": round(s_ax, 2)})
    mw = mwalk.build("WTTS_Massing_Walkers", colls["MASSING"], smooth=False)
    mw["cm_collide"] = 0            # out of reach: shadow only

    mground = Builder()
    hands = {}
    father_face = None
    set_detail("lawn")
    for g in GROUND_FIGS:
        if g["name"] == "Child":   # at the father's right hand, half a step ahead of him
            fx, fy = GROUND_FIGS[1]["at"]
            rgt = Vector((father_face.y, -father_face.x, 0))
            x, y = fx + rgt.x * 0.62 + father_face.x * 0.12, fy + rgt.y * 0.62 + father_face.y * 0.12
            face = facing_to(x, y, TUBE_MID)
        else:
            x, y = g["at"]
            face = facing_to(x, y, TUBE_MID)
        if g["name"] == "Father":
            father_face = face
        xf = ground_xf(x, y, GROUND_Z[g["z"]], face)
        spec = dict(g)
        if g["name"] == "Child" and "Father_R" in hands:
            spec["arm_ik"] = {"L": xf.inverted() @ hands["Father_R"]}
        fb = Builder(xf)
        mb_local = Builder(xf)
        out = figure(spec, xf, fb, mb_local)
        for k, v in out["hands"].items():
            hands[f"{g['name']}_{k}"] = v
        ob = fb.build(f"WTTS_Onlooker_{g['name']}", colls["GROUND_FIGURES"])
        ob["cm_collide"] = 0        # the coarse stand-in collides
        base_i = len(mground.v)
        mground.v.extend(mb_local.v)
        for f, m, fl in zip(mb_local.f, mb_local.m, mb_local.flat):
            mground.face(tuple(base_i + j for j in f), m, fl)
        report.append({"kind": "onlooker", "name": g["name"], "x": x, "y": y, "height": g["height"],
                       "facingDeg": round(math.degrees(math.atan2(face.x, face.y)) % 360, 1),
                       "headTop": [round(v, 2) for v in out["head_top"]]})
    mground.build("WTTS_Massing_Onlookers", colls["MASSING"], smooth=False)

    # ---- plaque (flush bronze, HMdb photo 2023) and the in-ground uplights (2014 night photo, 2017 Street View)
    px, py = 220.45, -95.15
    pz = GROUND_Z["plaque"]
    pr = Vector((0, 1, 0))           # long side north-south (orientation not documented; see NOTES.md)
    pu = Z.cross(pr)
    sign = Builder()
    c = Vector((px, py, pz + 0.004))
    w, h, t = 0.44, 0.28, 0.02
    q = [sign.vert(c + pr * (sx * w / 2) + pu * (sy * h / 2) + Z * (sz * t / 2))
         for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    for f in BOX:
        sign.face(tuple(q[i] for i in f), "MAT_BronzePatina", flat=True)
    so = sign.build("SIGN_1", colls["BASE_DETAIL"], smooth=False)
    so["text"] = ("(flush ground plaque in the lawn, bronze frame, dark face, gold letters; HMdb photo Nov 2023) WALKING TO THE SKY\n2006\nARTIST\nJONATHAN BOROFSKY (A 1964)\n"
                  "DONATED BY\nJILL (A 1974) & PETER KRAUS")
    so["cm_collide"] = 0
    fr = Builder()
    W, Hh, b_ = 0.50, 0.34, 0.03
    for (cx, cy, hw, hh) in ((0, Hh / 2 - b_ / 2, W / 2, b_ / 2), (0, -Hh / 2 + b_ / 2, W / 2, b_ / 2),
                             (W / 2 - b_ / 2, 0, b_ / 2, Hh / 2), (-W / 2 + b_ / 2, 0, b_ / 2, Hh / 2)):
        cc = Vector((px, py, pz)) + pr * cx + pu * cy
        qq = [fr.vert(cc + pr * (sx * hw) + pu * (sy * hh) + Z * (0.012 if sz > 0 else -0.03))
              for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            fr.face(tuple(qq[i] for i in f), "MAT_BronzePlaque", flat=True)
    # uplights: flush round wells on an arc around the north side of the tube, under the figures (2014 night photo:
    # a curved row passing on both sides of the base, ~1.5-2 m out; 2015+ day photo: white discs in the grass)
    for k in range(9):
        a = math.radians(math.degrees(BEAR) + 180 - 72 + 18 * k)
        cc = Vector((BASE.x + 1.9 * math.sin(a), BASE.y + 1.9 * math.cos(a), GROUND + 0.006))
        ring_o = fr.ring(cc, X, Y, 0.11, 0.11, 10)
        ring_i = fr.ring(cc + Z * 0.002, X, Y, 0.085, 0.085, 10)
        for j in range(10):
            j2 = (j + 1) % 10
            fr.face((ring_o[j], ring_o[j2], ring_i[j2], ring_i[j]), "MAT_StainlessSteel", flat=True)
        fr.face(tuple(ring_i), "MAT_FixtureLens", flat=True)
        skirt_ = fr.ring(cc - Z * 0.04, X, Y, 0.11, 0.11, 10)
        for j in range(10):
            j2 = (j + 1) % 10
            fr.face((skirt_[j], skirt_[j2], ring_o[j2], ring_o[j]), "MAT_StainlessSteel", flat=True)
    fo = fr.build("WTTS_Plaque_Uplights", colls["BASE_DETAIL"], smooth=False)
    fo["cm_collide"] = 0

    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    out = REF / "hero" / "figures.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "base": [round(v, 3) for v in BASE], "top": [round(v, 3) for v in TOP], "length": round(LENGTH, 2),
        "elevationDeg": round(math.degrees(ELEV), 2), "bearingDeg": round(math.degrees(BEAR), 2),
        "radiusBase": R_BASE, "radiusTop": R_TOP, "figures": report}, indent=1))
    print(f"saved {BLEND}; tube {LENGTH:.2f} m at {math.degrees(ELEV):.2f} deg toward {math.degrees(BEAR):.1f}; "
          f"top {TOP.x:.2f}, {TOP.y:.2f}, {TOP.z:.2f}")


main()
