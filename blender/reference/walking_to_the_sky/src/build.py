"""Walking to the Sky (Jonathan Borofsky, 2006): build blender/walking_to_the_sky.blend from scratch.

    "<blender.exe>" -b --factory-startup --python blender/reference/walking_to_the_sky/src/build.py

Re-runnable: it starts from an empty scene and overwrites the .blend. Everything is placed in the shared
local frame (X east, Y north, Z = NAVD88 - 272 m), so the glb needs no transform at runtime.

Measured (2024 USGS lidar, points_above.npz; see NOTES.md and measure_lidar.py):
  base   (221.6, -95.5), ground z 16.29   (OSM node 1704446281 sits on it; a 2 m return 0.4 m off the axis)
  tip    (225.52, -102.33, 45.65)         (4 returns within 0.1-0.3 m of the axis at 29.3 m above ground)
  -> 30.4 m long (published: 100 ft), 75.0 deg above horizontal (published: 75 deg), leaning to bearing 150
  figure returns along the pole top out at 6.0, 12.3, 14.9, 18.3, 20.9, 23.7, 27.2 m above ground: 7 walkers
Published: 10 figures in all, 7 on the pole and 3 on the ground looking up (CMU Piper, 2015; Tribune-Review, 2006).
Clothing colours follow Street View (2013, 2017); faces and hands are stylized.
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
BLEND = ROOT / "blender" / "walking_to_the_sky.blend"
COLL = "WALKING_TO_THE_SKY"

# ------------------------------------------------------------------------------------------- measured
BASE = Vector((221.6, -95.5, 16.29))
TIP = Vector((225.52, -102.33, 45.65))
AXIS = (TIP - BASE).normalized()
LENGTH = (TIP - BASE).length                       # 30.40 m
HDIR = Vector((AXIS.x, AXIS.y, 0)).normalized()    # bearing ~150
ELEV = math.asin(AXIS.z)                           # ~75 deg
# "up" side of the pole: perpendicular to the axis, in the vertical plane through it
UPN = (Vector((0, 0, 1)) - AXIS * AXIS.z).normalized()
R_BASE, R_TIP = 0.30, 0.11                         # stainless tube, tapering (Street View proportions)
SINK = 0.8                                          # the tube continues below the lawn (sloped ground)


def radius(s):
    return R_BASE + (R_TIP - R_BASE) * max(0.0, min(1.0, s / LENGTH))


def axis_at(s):
    return BASE + AXIS * s


def surface_at(s, lateral=0.0):
    """Point on the top of the tube at arc length s, `lateral` m to the right of the walking direction."""
    right = AXIS.cross(UPN).normalized()
    r = radius(s)
    a = max(-0.9, min(0.9, lateral / max(r, 1e-3)))
    return axis_at(s) + UPN * (r * math.cos(a)) + right * (r * math.sin(a))


# ------------------------------------------------------------------------------------------- materials
PALETTE = {
    "MAT_StainlessSteel": ((0.70, 0.71, 0.73), 1.0, 0.26),
    "MAT_FigSkinLight": ((0.80, 0.62, 0.50), 0.0, 0.6),
    "MAT_FigSkinTan": ((0.66, 0.47, 0.34), 0.0, 0.6),
    "MAT_FigSkinBrown": ((0.42, 0.28, 0.20), 0.0, 0.6),
    "MAT_FigHairDark": ((0.07, 0.05, 0.04), 0.0, 0.7),
    "MAT_FigHairBrown": ((0.28, 0.17, 0.10), 0.0, 0.7),
    "MAT_FigHairBlond": ((0.66, 0.52, 0.30), 0.0, 0.7),
    "MAT_FigShoe": ((0.08, 0.07, 0.07), 0.0, 0.5),
    "MAT_FigSuitDark": ((0.07, 0.08, 0.11), 0.0, 0.6),
    "MAT_FigWhite": ((0.86, 0.85, 0.82), 0.0, 0.7),
    "MAT_FigTan": ((0.70, 0.60, 0.44), 0.0, 0.8),
    "MAT_FigKhaki": ((0.55, 0.49, 0.35), 0.0, 0.8),
    "MAT_FigBlue": ((0.16, 0.33, 0.62), 0.0, 0.7),
    "MAT_FigDenim": ((0.15, 0.22, 0.38), 0.0, 0.8),
    "MAT_FigRed": ((0.70, 0.10, 0.09), 0.0, 0.7),
    "MAT_FigGreen": ((0.22, 0.48, 0.24), 0.0, 0.7),
    "MAT_FigOlive": ((0.27, 0.30, 0.18), 0.0, 0.8),
    "MAT_FigGrey": ((0.42, 0.43, 0.44), 0.0, 0.8),
    "MAT_FigCharcoal": ((0.16, 0.16, 0.17), 0.0, 0.8),
    "MAT_FigYellow": ((0.86, 0.72, 0.30), 0.0, 0.7),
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

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def face(self, idx, mat):
        self.f.append(idx)
        self.m.append(mat)

    def tube(self, a, b, ra, rb, mat, seg=8, side=None, flat=1.0, caps=True):
        """Tapered tube from a to b; elliptical section (flat = depth/width) oriented by `side`."""
        a, b = Vector(a), Vector(b)
        ax = (b - a)
        if ax.length < 1e-6:
            return
        ax.normalize()
        s = Vector(side) if side is not None else (Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0)))
        s = (s - ax * s.dot(ax)).normalized()
        t = ax.cross(s)
        base = len(self.v)
        for c, r in ((a, ra), (b, rb)):
            for k in range(seg):
                ang = 2 * math.pi * k / seg
                self.v.append(c + s * (math.cos(ang) * r) + t * (math.sin(ang) * r * flat))
        for k in range(seg):
            k2 = (k + 1) % seg
            self.face((base + k, base + k2, base + seg + k2, base + seg + k), mat)
        if caps:
            self.face(tuple(base + k for k in reversed(range(seg))), mat)
            self.face(tuple(base + seg + k for k in range(seg)), mat)

    def ellipsoid(self, c, rx, ry, rz, mat, axes=None, seg=8, rings=5):
        """Ellipsoid at c with radii along `axes` (x, y, z unit vectors; default world axes)."""
        c = Vector(c)
        ex, ey, ez = axes or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        base = len(self.v)
        self.v.append(c - ez * rz)
        for i in range(1, rings):
            phi = math.pi * i / rings - math.pi / 2
            for k in range(seg):
                th = 2 * math.pi * k / seg
                self.v.append(c + ex * (rx * math.cos(phi) * math.cos(th)) + ey * (ry * math.cos(phi) * math.sin(th))
                              + ez * (rz * math.sin(phi)))
        top = len(self.v)
        self.v.append(c + ez * rz)
        for k in range(seg):
            k2 = (k + 1) % seg
            self.face((base, base + 1 + k2, base + 1 + k), mat)
        for i in range(rings - 2):
            r0, r1 = base + 1 + i * seg, base + 1 + (i + 1) * seg
            for k in range(seg):
                k2 = (k + 1) % seg
                self.face((r0 + k, r0 + k2, r1 + k2, r1 + k), mat)
        last = base + 1 + (rings - 2) * seg
        for k in range(seg):
            k2 = (k + 1) % seg
            self.face((last + k, last + k2, top), mat)

    def box(self, c, ex, ey, ez, hx, hy, hz, mat):
        c = Vector(c)
        base = len(self.v)
        for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            self.v.append(c + ex * (sx * hx) + ey * (sy * hy) + ez * (sz * hz))
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.face(tuple(base + i for i in q), mat)

    def build(self, name, coll, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        mats = sorted(set(self.m))
        for mn in mats:
            me.materials.append(material(mn))
        for p, mn in zip(me.polygons, self.m):
            p.material_index = mats.index(mn)
            p.use_smooth = smooth and len(p.vertices) == 4
        me.validate()
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ------------------------------------------------------------------------------------------- figures
Z = Vector((0, 0, 1))


def two_bone(root, target, l1, l2, bend):
    """Joint position of a two-bone chain root -> joint -> target, bending toward `bend`."""
    d = target - root
    dist = min(d.length, l1 + l2 - 1e-4)
    u = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    b = (bend - u * bend.dot(u)).normalized()
    return root + u * a + b * h


def figure(b, spec, mb=None):
    """One stylized person. spec: feet (back, front) or stand point, facing, scale, lean, colours, arms.

    mb (optional): a second Builder that gets a coarse stand-in (4-sided tubes, inside the detailed body) for
    <SLUG>_MASSING, which the kit turns into the <= 3k-triangle shadow proxy and the far LOD1 shell."""
    sc = spec.get("scale", 1.0)
    F = spec["facing"]
    R = Vector((F.y, -F.x, 0))
    col = spec["colours"]
    skin, hair, top, legs = col["skin"], col["hair"], col["top"], col["legs"]
    sleeve = col.get("sleeve", top)
    shoe = "MAT_FigShoe"
    L_th, L_sh, L_ua, L_fa = 0.44 * sc, 0.44 * sc, 0.30 * sc, 0.27 * sc
    hip_w = 0.095 * sc
    if "feet" in spec:  # walking up the pole
        back, front = spec["feet"]
        hip = (back + front) / 2 + F * (0.10 * sc) + Z * (0.80 * sc) - (front - back) * 0.12
        legs_pairs = ((back - R * 0.06 * sc, -1), (front + R * 0.06 * sc, 1))
    else:               # standing on the ground
        g = spec["stand"]
        hip = g + Z * (0.90 * sc)
        legs_pairs = ((g - R * 0.11 * sc - F * 0.04 * sc, -1), (g + R * 0.11 * sc + F * 0.04 * sc, 1))
    lean = math.radians(spec.get("lean", 0))
    up = (Z * math.cos(lean) + F * math.sin(lean)).normalized()
    # legs (right leg = +R side)
    for foot, side in legs_pairs:
        h = hip + R * (hip_w * side)
        ankle = foot + Z * (0.07 * sc)
        knee = two_bone(h, ankle, L_th, L_sh, F + Z * 0.2)
        b.tube(h, knee, 0.075 * sc, 0.058 * sc, legs, seg=7)
        b.tube(knee, ankle, 0.058 * sc, 0.042 * sc, legs, seg=7)
        if mb is not None:
            mb.tube(h, knee, 0.06 * sc, 0.045 * sc, legs, seg=4, side=R)
            mb.tube(knee, ankle - Z * (0.03 * sc), 0.045 * sc, 0.035 * sc, legs, seg=4, side=R)
        sole = spec.get("sole", F)  # shoes rest on the tube's slope (walkers) or flat on the lawn
        sz = sole.cross(R).normalized() * -1
        b.box(foot + sz * (0.045 * sc) + sole * (0.05 * sc), sole, R, sz, 0.13 * sc, 0.05 * sc, 0.045 * sc, shoe)
    # pelvis + torso
    b.ellipsoid(hip + up * (0.04 * sc), 0.165 * sc, 0.115 * sc, 0.12 * sc, legs, axes=(R, F, up), seg=8, rings=4)
    chest = hip + up * (0.50 * sc)
    b.tube(hip + up * (0.04 * sc), chest, 0.15 * sc, 0.19 * sc, top, seg=8, side=R, flat=0.62)
    if col.get("skirt"):
        b.tube(hip + up * (0.08 * sc), hip - up * (0.30 * sc), 0.15 * sc, 0.25 * sc, col["skirt"], seg=8, side=R, flat=0.8)
    b.ellipsoid(chest, 0.20 * sc, 0.12 * sc, 0.07 * sc, top, axes=(R, F, up), seg=8, rings=4)
    # neck + head (tilted back for ground figures looking up)
    tilt = math.radians(spec.get("look", 0))
    hup = (up * math.cos(tilt) - F * math.sin(tilt)).normalized()
    hF = (F * math.cos(tilt) + up * math.sin(tilt)).normalized()
    neck = chest + up * (0.05 * sc)
    head = neck + hup * (0.15 * sc) + hF * (0.015 * sc)
    b.tube(neck - up * (0.03 * sc), head - hup * (0.06 * sc), 0.05 * sc, 0.05 * sc, skin, seg=6)
    b.ellipsoid(head, 0.085 * sc, 0.10 * sc, 0.115 * sc, skin, axes=(R, hF, hup), seg=8, rings=5)
    b.ellipsoid(head + hup * (0.03 * sc) - hF * (0.025 * sc), 0.092 * sc, 0.097 * sc, 0.10 * sc, hair, axes=(R, hF, hup), seg=8, rings=4)
    if mb is not None:
        mb.tube(hip + up * (0.02 * sc), chest + up * (0.04 * sc), 0.13 * sc, 0.16 * sc, top, seg=4, side=R, flat=0.55)
        mb.tube(head - hup * (0.09 * sc), head + hup * (0.09 * sc), 0.075 * sc, 0.07 * sc, skin, seg=4, side=R)
    if col.get("ponytail"):
        b.ellipsoid(head - hF * (0.11 * sc) - hup * (0.04 * sc), 0.04 * sc, 0.05 * sc, 0.09 * sc, hair, axes=(R, hF, hup), seg=6, rings=3)
    # arms: (side, upper-arm direction, forearm direction) in (F, R-side, Z) terms
    for side, ua, fa in spec["arms"]:
        sh = chest + R * (0.19 * sc * side) - up * (0.02 * sc)
        dua = (F * ua[0] + R * (ua[1] * side) + Z * ua[2]).normalized()
        dfa = (F * fa[0] + R * (fa[1] * side) + Z * fa[2]).normalized()
        el = sh + dua * L_ua
        wr = el + dfa * L_fa
        b.tube(sh, el, 0.052 * sc, 0.042 * sc, sleeve, seg=6)
        b.tube(el, wr, 0.04 * sc, 0.032 * sc, col.get("forearm", sleeve), seg=6)
        if mb is not None:
            mb.tube(sh, el, 0.04 * sc, 0.033 * sc, sleeve, seg=3)
            mb.tube(el, wr, 0.03 * sc, 0.025 * sc, sleeve, seg=3)
        b.ellipsoid(wr + dfa * (0.05 * sc), 0.035 * sc, 0.03 * sc, 0.06 * sc, skin, axes=(R, F, dfa), seg=6, rings=3)
    return head + hup * (0.115 * sc)


# walking arm swing (forward arm, back arm): upper / forearm directions as (F, side, Z)
SWING = [(-1, (0.55, 0.05, -0.8), (0.9, 0.0, 0.35)), (1, (-0.45, 0.05, -0.9), (-0.2, 0.0, -1.0))]
SWING_R = [(1, (0.55, 0.05, -0.8), (0.9, 0.0, 0.35)), (-1, (-0.45, 0.05, -0.9), (-0.2, 0.0, -1.0))]
REACH = [(-1, (0.5, 0.1, 0.85), (0.4, 0.0, 0.9)), (1, (-0.3, 0.1, -0.95), (0.1, 0.0, -1.0))]
BALANCE = [(-1, (0.2, 0.9, -0.3), (0.3, 0.8, 0.0)), (1, (0.2, 0.9, -0.3), (0.3, 0.8, 0.0))]

# walkers, bottom to top: (mid-feet arc length s along the tube, half step, scale, lean, colours, arms)
WALKERS = [
    (4.6, 0.25, 1.00, 22, {"skin": "MAT_FigSkinLight", "hair": "MAT_FigHairDark", "top": "MAT_FigWhite", "legs": "MAT_FigGreen",
                           "forearm": "MAT_FigSkinLight"}, REACH),
    (11.2, 0.22, 0.98, 30, {"skin": "MAT_FigSkinBrown", "hair": "MAT_FigHairDark", "top": "MAT_FigGrey", "legs": "MAT_FigCharcoal"}, SWING),
    (14.15, 0.17, 0.74, 18, {"skin": "MAT_FigSkinLight", "hair": "MAT_FigHairBrown", "top": "MAT_FigRed", "legs": "MAT_FigDenim",
                            "ponytail": True, "forearm": "MAT_FigSkinLight"}, SWING_R),
    (17.35, 0.25, 1.00, 20, {"skin": "MAT_FigSkinTan", "hair": "MAT_FigHairDark", "top": "MAT_FigKhaki", "legs": "MAT_FigOlive"}, SWING),
    (20.05, 0.25, 0.98, 20, {"skin": "MAT_FigSkinLight", "hair": "MAT_FigHairBlond", "top": "MAT_FigBlue", "legs": "MAT_FigCharcoal",
                            "forearm": "MAT_FigSkinLight"}, SWING_R),
    (22.95, 0.24, 0.97, 18, {"skin": "MAT_FigSkinTan", "hair": "MAT_FigHairBrown", "top": "MAT_FigWhite", "legs": "MAT_FigSuitDark",
                            "skirt": "MAT_FigSuitDark", "ponytail": True}, BALANCE),
    (26.5, 0.25, 1.02, 16, {"skin": "MAT_FigSkinLight", "hair": "MAT_FigHairDark", "top": "MAT_FigSuitDark", "legs": "MAT_FigSuitDark"}, REACH),
]

# ground figures looking up the tube: (x, y, scale, look-up tilt deg, colours, arms)
SHADE = [(-1, (0.1, 0.3, -0.95), (0.1, 0.1, -1.0)), (1, (0.55, -0.35, 0.5), (0.1, -0.85, 0.5))]
POINT = [(-1, (0.1, 0.3, -0.95), (0.1, 0.1, -1.0)), (1, (0.55, 0.2, 0.8), (0.5, 0.1, 0.85))]
HANG = [(-1, (0.05, 0.25, -0.97), (0.15, 0.1, -0.98)), (1, (0.05, 0.25, -0.97), (0.15, 0.1, -0.98))]
GROUNDED = [
    (220.0, -96.3, 1.00, 38, {"skin": "MAT_FigSkinLight", "hair": "MAT_FigHairBrown", "top": "MAT_FigGreen", "legs": "MAT_FigDenim"}, HANG),
    (218.2, -93.9, 0.98, 34, {"skin": "MAT_FigSkinTan", "hair": "MAT_FigHairDark", "top": "MAT_FigYellow", "legs": "MAT_FigDenim"}, SHADE),
    (222.9, -93.4, 0.96, 42, {"skin": "MAT_FigSkinBrown", "hair": "MAT_FigHairDark", "top": "MAT_FigCharcoal", "legs": "MAT_FigGrey",
                              "skirt": "MAT_FigCharcoal"}, POINT),
]


def ground_z(x, y):
    """Lawn height around the base: the lidar DEM is 16.26-16.31 here (flat to a few cm)."""
    return 16.29


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    top = bpy.data.collections.new(COLL)
    sc.collection.children.link(top)
    colls = {}
    for suffix in ("MASSING", "POLE", "FIGURES_DETAIL", "GROUND_FIGURES"):
        c = bpy.data.collections.new(f"{COLL}_{suffix}")
        top.children.link(c)
        colls[suffix] = c

    # the tube: 24 sides, rings every ~5 m, sunk below the lawn, rounded tip
    pb = Builder()
    seg = 24
    right = AXIS.cross(UPN).normalized()
    ss = [-SINK, 0.0, 5, 10, 15, 20, 25, LENGTH - 0.08]
    for s in ss:
        r = radius(max(s, 0))
        c = axis_at(s)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            pb.v.append(c + UPN * (math.cos(a) * r) + right * (math.sin(a) * r))
    for i in range(len(ss) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            a0, a1 = i * seg, (i + 1) * seg
            pb.face((a0 + k, a0 + k2, a1 + k2, a1 + k), "MAT_StainlessSteel")
    pb.face(tuple(reversed(range(seg))), "MAT_StainlessSteel")
    cap = len(pb.v)
    pb.v.append(axis_at(LENGTH))
    last = (len(ss) - 1) * seg
    for k in range(seg):
        pb.face((last + k, last + (k + 1) % seg, cap), "MAT_StainlessSteel")
    pole = pb.build("WTTS_Pole", colls["POLE"], smooth=False)
    for p in pole.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    # massing: a 10-sided tube just inside the visual one, plus each figure's coarse stand-in (shadow proxy source)
    mb = Builder()
    mb.tube(axis_at(-SINK), axis_at(LENGTH - 0.05), R_BASE * 0.95, R_TIP * 0.9, "MAT_StainlessSteel", seg=10, side=UPN)

    heads = []
    for i, (s, step, scl, lean, col, arms) in enumerate(WALKERS, start=1):
        fb = Builder()
        back = surface_at(s - step, -0.0)
        front = surface_at(s + step, 0.0)
        head = figure(fb, {"feet": (back, front), "facing": HDIR, "sole": (HDIR * 0.7 + AXIS * 0.3).normalized(), "scale": scl, "lean": lean, "colours": col, "arms": arms}, mb)
        ob = fb.build(f"WTTS_Walker_{i}", colls["FIGURES_DETAIL"])
        ob["cm_collide"] = 0
        heads.append({"figure": i, "s": s, "headTop": round(head.z, 2), "headTopAboveGround": round(head.z - BASE.z, 2),
                      "x": round(head.x, 2), "y": round(head.y, 2)})
    for j, (x, y, scl, look, col, arms) in enumerate(GROUNDED, start=1):
        fb = Builder()
        tipH = Vector((TIP.x, TIP.y, 0))
        f = (tipH - Vector((x, y, 0))).normalized()
        head = figure(fb, {"stand": Vector((x, y, ground_z(x, y))), "facing": f, "scale": scl, "lean": -6, "look": look,
                           "colours": col, "arms": arms}, mb)
        fb.build(f"WTTS_Onlooker_{j}", colls["GROUND_FIGURES"])
        heads.append({"onlooker": j, "x": x, "y": y, "headTop": round(head.z, 2)})

    mo = mb.build("WTTS_Massing", colls["MASSING"], smooth=False)
    mo["cm_collide"] = 0
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    import json
    out = Path(__file__).resolve().parents[1] / "hero" / "figures.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"length": round(LENGTH, 2), "elevationDeg": round(math.degrees(ELEV), 2),
                               "bearingDeg": round(math.degrees(math.atan2(HDIR.x, HDIR.y)) % 360, 1),
                               "figures": heads}, indent=1))
    print(f"saved {BLEND}; pole {LENGTH:.2f} m at {math.degrees(ELEV):.1f} deg, bearing "
          f"{math.degrees(math.atan2(HDIR.x, HDIR.y)) % 360:.1f}")


main()
