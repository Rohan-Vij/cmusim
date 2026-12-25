"""Animation clips of the campus crowd (blender/npc_people/build_people.py samples and packs them).

Every clip is a pure function phase -> pose. A pose is a rotation per bone relative to its parent, in armature axes
(Blender Z-up, the person faces -Y, +X is the person's left), plus the hips' position and two free prop bones. The
gait generator, the leg IK and the angle conventions are the player character's own: the section between its `AX = {`
and `ACTIONS = [` lines (blender/characters/src/build_student.py) is executed here with a stand-in for the Blender rig.

Conventions the renderer relies on (src/npc/people/render.ts):
- seated clips (kind 'sit'): the origin is the middle of the seat, on the ground; the seat is SEAT m high.
- overlays (kind 'over') only drive the bones of their mask, over whatever the body is doing.
- one-shots go from standing (phase 0) to the posture (phase 1); played backwards they get up again.
"""
import math
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector

SEAT = 0.45
STUDENT = Path(__file__).resolve().parents[1] / "characters" / "src" / "build_student.py"


def between(text, a, b):
    i = text.index(a)
    return text[i:text.index(b, i)]


SRC = STUDENT.read_text(encoding="utf-8")


class Bone:
    def __init__(self, name):
        self.name = name
        self.rotation_quaternion = Quaternion()
        self.location = Vector()


class Bones(dict):
    def __iter__(self):
        return iter(self.values())


# the student's rig, with a finger joint per hand and two free bones for props
ns = {"math": math, "Matrix": Matrix, "Quaternion": Quaternion, "Vector": Vector, "FPS": 30}
exec(between(SRC, "BONES = [", "BONE_NAMES = ["), ns)
exec(between(SRC, "def smooth(", "def wlerp("), ns)
STUDENT_BONES = ns["BONES"]
_b = {b[0]: b for b in STUDENT_BONES}
BONES = [_b[n] for n in ("hips", "spine", "chest", "neck", "head")]
for _s, _sx in (("L", 1), ("R", -1)):
    BONES += [_b[f"upper_arm_{_s}"], _b[f"forearm_{_s}"], _b[f"hand_{_s}"],
              (f"fingers_{_s}", (_sx * 0.257, -0.004, 0.797), (_sx * 0.258, -0.006, 0.720), f"hand_{_s}")]
for _s in ("L", "R"):
    BONES += [_b[f"{n}_{_s}"] for n in ("thigh", "shin", "foot", "toe")]
BONES += [("prop_a", (0, 0, 0), (0, 0, 0.1), None), ("prop_b", (0, 0, 0), (0, 0, 0.1), None)]
NAMES = [b[0] for b in BONES]
PARENT = {b[0]: b[3] for b in BONES}
HEAD = {b[0]: Vector(b[1]) for b in BONES}
ns["BONES"] = BONES
ns["pbones"] = pb = Bones((n, Bone(n)) for n in NAMES)
ns["REST"] = {n: Matrix.Identity(3) for n in NAMES}
exec(between(SRC, "AX = {", "ACTIONS = ["), ns)
rot, move, set_g, leg_ik, Gait, stand = (ns[k] for k in ("rot", "move", "set_g", "leg_ik", "Gait", "stand"))
smooth, frame, Rx, Ry, Rz, ankle_from, contact, breathe, upper_idle = (
    ns[k] for k in ("smooth", "frame", "Rx", "Ry", "Rz", "ankle_from", "contact", "breathe", "upper_idle"))
I3 = Matrix.Identity(3)
TAU = 2 * math.pi
sin, cos = math.sin, math.cos


def reset():
    for b in pb:
        b.rotation_quaternion = Quaternion()
        b.location = Vector()


def fk(name):
    """Armature-space rotation and head position of a posed bone."""
    chain = []
    n = name
    while n:
        chain.append(n)
        n = PARENT[n]
    g, p = I3.copy(), None
    for n in reversed(chain):
        par = PARENT[n]
        p = (HEAD[n] + pb[n].location) if par is None else p + g @ (HEAD[n] - HEAD[par])
        g = g @ pb[n].rotation_quaternion.to_matrix()
    return g, p


def prop(name, pos, g=I3):
    pb[name].location = Vector(pos)
    pb[name].rotation_quaternion = g.to_quaternion()


# ------------------------------------------------------------------------------------------------ limbs
def limb(names, target, pole, parent):
    """Two-bone IK: the end joint (names[2]'s head) reaches target, the middle joint bends toward pole."""
    a, b, c = names
    j0, k0, e0 = HEAD[a], HEAD[b], HEAD[c]
    gp, _ = fk(parent)
    _, root = fk(a)
    u1, u2 = k0 - j0, e0 - k0
    l1, l2 = u1.length, u2.length
    v = Vector(target) - root
    d = max(1e-6, v.length)
    e = v / d
    dc = max(abs(l1 - l2) + 0.01, min(d, (l1 + l2) * 0.9985))
    x = (l1 * l1 - l2 * l2 + dc * dc) / (2 * dc)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    pole = Vector(pole)
    p = (pole - e * pole.dot(e)).normalized()
    mid, end = root + e * x + p * h, root + e * dc
    n = e.cross(p)
    er = (e0 - j0).normalized()
    # the rest bend: knees forward, elbows back
    fwd = Vector((0, -1, 0)) if a.startswith("thigh") else Vector((0, 1, 0))
    pr = (fwd - er * er.dot(fwd)).normalized()
    nr = er.cross(pr)
    g1 = frame(mid - root, n) @ frame(u1, nr).transposed()
    g2 = frame(end - mid, n) @ frame(u2, nr).transposed()
    set_g(a, g1, gp)
    set_g(b, g2, g1)
    return g1, g2


def hand_g(s, fingers, palm):
    """The hand's rotation from where its fingers point and where its palm faces."""
    sx = 1 if s == "L" else -1
    f, p = Vector(fingers).normalized(), Vector(palm)
    return frame(f, p) @ frame(Vector((0, 0, -1)), Vector((-sx, 0, 0))).transposed()


def arm(s, at, fingers, palm, pole=None, curl=25.0, space="chest"):
    """Hand s at `at` (the wrist, in the rest coordinates of `space`: 'chest', 'head' or 'world')."""
    sx = 1 if s == "L" else -1
    g, o = (I3, Vector()) if space == "world" else fk(space)
    r = Vector() if space == "world" else HEAD[space]
    tgt = o + g @ (Vector(at) - r)
    gh = g @ hand_g(s, fingers, palm)
    pl = g @ Vector(pole or (sx * 0.55, 0.45, -0.75))
    g1, g2 = limb((f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"), tgt, pl, "chest")
    # the forearm carries about half of the hand's roll (radius over ulna)
    ax = (HEAD[f"hand_{s}"] - HEAD[f"forearm_{s}"]).normalized()
    q = (g2.transposed() @ gh).to_quaternion()
    t = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w)
    t = math.atan2(sin(t), cos(t))
    g2 = g2 @ Quaternion(ax, 0.55 * t).to_matrix()
    set_g(f"forearm_{s}", g2, g1)
    set_g(f"hand_{s}", gh, g2)
    fingers_curl(s, curl)


def fingers_curl(s, deg):
    rot(f"fingers_{s}", ("Y", deg if s == "L" else -deg))


def hang(s, swing=2.0, out=-1.0, elbow=12.0, twist=0.0, curl=18.0):
    ns["arms"](s, swing, out, elbow, twist)
    fingers_curl(s, curl)


def hips(at=(0, 0, 0), g=I3):
    """at: (left, forward, height of the hip joints' line over the ground)"""
    pb["hips"].location = Vector((at[0], -at[1], at[2])) - Vector((0, HEAD["hips"].y * 0, HEAD["hips"].z))
    set_g("hips", g)


def leg(s, x, fwd, up=0.0, yaw=0.0, pitch=0.0, pole=None, g=None):
    """The ball of the foot at (x, forward, up); pitch: toe down +. g: a free foot rotation (the ankle is at the point)."""
    ball = Vector((x, -fwd, up))
    if g is None:
        a = ankle_from(s, ball, "ball", pitch, yaw)
        gf = Rz(yaw) @ Rx(pitch)
    else:
        a, gf = ball, g
    pole = pole or Rz(0.6 * yaw) @ Vector((0, -1, 0.25))
    _, g2 = limb((f"thigh_{s}", f"shin_{s}", f"foot_{s}"), a, pole, "hips")
    set_g(f"foot_{s}", gf, g2)
    if g is None and pitch > 0:
        set_g(f"toe_{s}", Rz(yaw), gf)


def trunk(spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0)):
    """(flex forward, tilt left, turn left) in degrees per joint"""
    for n, (x, y, z) in (("spine", spine), ("chest", chest), ("neck", neck), ("head", head)):
        rot(n, ("Z", z), ("Y", y), ("X", x))


def keys(p, *ks):
    """Smoothed keys (phase, value | tuple) around a loop or a one-shot."""
    ks = list(ks)
    if p <= ks[0][0]:
        return ks[0][1]
    for (p0, a), (p1, b) in zip(ks, ks[1:]):
        if p <= p1:
            t = smooth(p0, p1, p)
            if isinstance(a, (int, float)):
                return a + (b - a) * t
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return ks[-1][1]


def pulse(p, a, b, c, d):
    return smooth(a, b, p) * (1 - smooth(c, d, p))


# ------------------------------------------------------------------------------------------------ gaits
def gait(speed, period, **kw):
    base = dict(stride=speed * period, stance=0.615, strike=0.0, heel=True, width=0.082, toe_out=6.0, u1=0.11, u2=0.33,
                g_strike=19.0, g_off=36.0, roll_pow=1.6, centre=0.015, y_off=0.0, k_off=0.55, k_on=0.25, clear=0.035,
                clear_pow=0.8, g_ease=0.8, g_mid=2.0, yaw_amp=4.5, list_amp=3.6, tilt=2.0, sway=0.020, z0=-0.006,
                zamp=0.013, zpeak=0.31, reach=0.996, chest_amp=5.0, lean=(1.5, 1.5, -1.0, -1.5), breath=15.0, nod=-20.0,
                arm_amp=19.0, arm_off=-1.0, el0=12.0, el1=16.0, el_lag=0.07, arm_out=1.0, arm_twist=0.0, wrist=6.0)
    base.update(kw)
    g = Gait(**base)
    g.speed, g.period = speed, period
    return g


GAITS = {
    "walk": gait(1.35, 1.06),
    "walk_easy": gait(1.15, 1.16, arm_amp=15.0, sway=0.028, list_amp=4.4, toe_out=10.0, lean=(-0.5, 1.0, 2.0, -1.0), el0=9.0,
                      chest_amp=4.0, width=0.096),
    "walk_brisk": gait(1.70, 0.96, arm_amp=27.0, el0=20.0, el1=22.0, lean=(3.5, 2.5, -2.5, -3.0), yaw_amp=6.0, chest_amp=7.0,
                       stance=0.59, g_off=40.0, clear=0.05, z0=-0.010, zamp=0.016),
    "walk_sway": gait(1.28, 1.04, width=0.058, list_amp=6.2, yaw_amp=6.5, sway=0.026, toe_out=3.0, arm_amp=17.0, arm_out=3.5,
                      lean=(-1.5, 0.5, 1.0, -0.5), chest_amp=6.0),
    "walk_stoop": gait(0.85, 1.20, width=0.092, stance=0.66, g_strike=11.0, g_off=24.0, clear=0.02, arm_amp=9.0, el0=24.0, el1=8.0,
                       lean=(9.0, 9.0, -4.0, -9.0), tilt=5.0, z0=-0.022, zamp=0.008, sway=0.030, yaw_amp=2.5, chest_amp=2.5),
    "jog": gait(2.8, 0.74, stance=0.37, strike=0.13, heel=False, width=0.066, toe_out=5.0, u1=0.07, u2=0.15, g_strike=5.0, g_off=44.0,
                roll_pow=1.4, centre=-0.05, k_off=0.35, k_on=0.24, clear=0.19, clear_pow=0.7, g_ease=0.9, g_mid=20.0, yaw_amp=7.0,
                list_amp=4.0, tilt=5.0, sway=0.013, z0=-0.040, zamp=0.030, zpeak=0.065, reach=0.99, chest_amp=10.0,
                lean=(3.0, 2.5, -3.5, -4.0), breath=25.0, nod=-28.0, arm_amp=33.0, arm_off=4.0, el0=80.0, el1=18.0, el_lag=0.06,
                arm_out=8.0, arm_twist=-10.0, wrist=6.0),
    "jog_fast": gait(3.5, 0.70, stance=0.31, strike=0.16, heel=False, width=0.062, toe_out=4.0, u1=0.06, u2=0.12, g_strike=6.0, g_off=48.0,
                     roll_pow=1.4, centre=-0.08, k_off=0.32, k_on=0.23, clear=0.27, clear_pow=0.68, g_ease=0.9, g_mid=22.0,
                     yaw_amp=8.0, list_amp=4.0, tilt=6.0, sway=0.012, z0=-0.045, zamp=0.032, zpeak=0.07, reach=0.99, chest_amp=12.0,
                     lean=(4.0, 3.0, -4.5, -5.0), breath=28.0, nod=-28.0, arm_amp=42.0, arm_off=3.0, el0=84.0, el1=22.0, el_lag=0.06,
                     arm_out=9.0, arm_twist=-9.0, wrist=7.0),
}


def pose_gait(name):
    g = GAITS[name]

    def f(p):
        g.pose(p)
        c = 78.0 if name.startswith("jog") else 24.0
        fingers_curl("L", c)
        fingers_curl("R", c)
    return f


CANE = 0.80  # the cane's handle over its tip (m)


def pose_cane(p):
    """The stooped walk; the cane (right hand) is planted while the left foot is."""
    g = GAITS["walk_stoop"]
    g.pose(p)
    st = 0.62
    u = (p - 0.02) % 1.0
    reach = g.stride * st / 2
    if u < st:
        y, z = reach - g.stride * u, 0.0
    else:
        t = (u - st) / (1 - st)
        y, z = -reach + 2 * reach * smooth(0, 1, t), 0.05 * sin(math.pi * t)
    tip = Vector((-0.30, -(y + 0.10), z))
    lean = Rx(-(y * 0.55) * 57.3 * 0.9) @ Ry(3)
    prop("prop_a", tip, lean)
    top = tip + lean @ Vector((0, 0, CANE))
    arm("R", top + Vector((0.0, 0.055, 0.055)), (0, -0.8, -0.6), (0.25, -0.35, -0.9), pole=(-0.4, 0.9, -0.2), curl=70, space="world")


# ------------------------------------------------------------------------------------------------ standing
def feet(lx=0.112, lf=0.012, ly=8.0, rx=-0.108, rf=-0.010, ry=-8.0, lp=0.0, rp=0.0):
    b = 0.10
    leg("L", lx + b * sin(math.radians(ly)), lf + b * cos(math.radians(ly)), 0, ly, lp, pole=Rz(0.4 * ly) @ Vector((0, -1, 0)))
    leg("R", rx + b * sin(math.radians(ry)), rf + b * cos(math.radians(ry)), 0, ry, rp, pole=Rz(0.4 * ry) @ Vector((0, -1, 0)))


def contra(k, breath=0.0, psi=0.0, forward=0.0):
    """Weight on the left (k = 1) or the right (k = -1) leg: the free hip drops, its knee and heel relax."""
    w = abs(k)
    hips((0.036 * k, forward, 0.95 - 0.010 - 0.009 * w - 0.002 * breath), Rz(psi - 3 * k) @ Ry(-3.6 * k))
    feet(lp=max(0.0, -k) * 11, rp=max(0.0, k) * 11, lf=0.012 + 0.05 * max(0.0, -k), rf=-0.01 + 0.05 * max(0.0, k))
    return -3.6 * k


def pose_idle_a(p):
    """8 s: breath, the weight drifting from foot to foot, small glances."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    k = keys(p, (0, 0.55), (0.10, 0.6), (0.24, -0.5), (0.55, -0.62), (0.70, 0.5), (1, 0.55))
    lam = contra(k, b)
    look = keys(p, (0, 0), (0.18, 0), (0.26, 24), (0.40, 20), (0.48, -4), (0.72, -8), (0.80, -26), (0.90, -20), (1, 0))
    trunk((1 - 0.8 * b, -0.6 * lam, 0.12 * look), (1.5 - 1.5 * b, -0.6 * lam, 0.18 * look), (0.5 * b, 0, 0.28 * look), (-1 + 1.5 * sin(TAU * p), 0, 0.42 * look))
    hang("L", 2 + k * 2, -2 + 1.3 * b, 13 + 2 * b)
    hang("R", 3 - k * 2, -2 + 1.3 * b, 11 + 2 * b)


def pose_idle_b(p):
    """9 s: right hand on the hip, looking about, a shift."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, 0.8), (0.45, 0.9), (0.6, 0.65), (1, 0.8)), b)
    look = keys(p, (0, 6), (0.2, 10), (0.3, 32), (0.48, 28), (0.6, -14), (0.8, -18), (1, 6))
    trunk((-1 - b, -0.6 * lam, 0.1 * look), (1 - 1.5 * b, -0.5 * lam, 0.15 * look), (0, 0, 0.3 * look), (-1, 2, 0.45 * look))
    hang("L", 3, -2 + b, 12)
    arm("R", (-0.205, 0.045, 1.045), (0.55, -0.62, -0.55), (0.8, 0.3, 0.1), pole=(-1, 0.55, 0.05), curl=35)


def pose_idle_fold(p):
    """8 s: arms folded, a nod, weight back and forth."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, -0.5), (0.35, -0.6), (0.5, 0.35), (0.85, 0.4), (1, -0.5)), b)
    look = keys(p, (0, -10), (0.3, -14), (0.42, 12), (0.8, 16), (1, -10))
    trunk((-1.5 - 0.5 * b, -0.6 * lam, 0), (-1.5 * b, -0.5 * lam, 0.1 * look), (1, 0, 0.3 * look), (1 + 3 * pulse(p, 0.5, 0.54, 0.56, 0.62), 2, 0.4 * look))
    z = 0.006 * b
    arm("L", (0.015, -0.158, 1.205 + z), (-1, 0.15, 0.12), (0.1, 0.9, -0.2), pole=(0.9, 0.0, -0.8), curl=25)
    arm("R", (-0.03, -0.190, 1.190 + z), (1, 0.25, 0.25), (-0.1, 0.9, 0.25), pole=(-0.9, 0.0, -0.8), curl=30)


def pocket(s, z=0.0):
    sx = 1 if s == "L" else -1
    arm(s, (sx * 0.176, -0.040, 0.965 + z), (-0.22 * sx, -0.22, -1), (-sx, 0.15, 0), pole=(sx * 0.6, 1.0, 0), curl=12)


def pose_idle_pockets(p):
    """8 s: hands in the pockets, rocking a little on the heels."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, -0.35), (0.4, -0.45), (0.55, 0.4), (0.9, 0.35), (1, -0.35)), b)
    look = keys(p, (0, 0), (0.3, 16), (0.45, 20), (0.6, -6), (0.85, -22), (1, 0))
    trunk((0.5, -0.6 * lam, 0.1 * look), (2 - 1.5 * b, -0.5 * lam, 0.1 * look), (0, 0, 0.35 * look), (-1.5, 0, 0.45 * look))
    pocket("L")
    pocket("R")


# ------------------------------------------------------------------------------------------------ talking
def pose_talk_a(p):
    """7 s: explaining, the right hand opening and beating, the left joining in."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, 0.45), (0.5, 0.6), (0.62, -0.3), (0.85, -0.35), (1, 0.45)), b)
    beat = sin(TAU * 7 * p) * pulse(p, 0.10, 0.18, 0.42, 0.5)
    nod = 3 * sin(TAU * 5 * p) * pulse(p, 0.05, 0.15, 0.5, 0.6) + 4 * pulse(p, 0.68, 0.72, 0.76, 0.84)
    look = keys(p, (0, -4), (0.3, 6), (0.5, 4), (0.62, -14), (0.78, -10), (1, -4))
    trunk((2, -0.6 * lam, 0.1 * look), (2 - b, -0.5 * lam, 0.15 * look), (0, 0, 0.3 * look), (nod, 2 * sin(TAU * p), 0.4 * look))
    r = keys(p, (0, (-0.20, -0.16, 1.04)), (0.12, (-0.25, -0.30, 1.16)), (0.30, (-0.29, -0.33, 1.20)), (0.46, (-0.22, -0.30, 1.14)),
             (0.60, (-0.19, -0.18, 1.03)), (1, (-0.20, -0.16, 1.04)))
    palm = keys(p, (0, (0.7, 0.2, -0.3)), (0.14, (0.4, 0.1, 0.9)), (0.42, (0.5, 0, 0.8)), (0.6, (0.7, 0.2, -0.3)), (1, (0.7, 0.2, -0.3)))
    arm("R", (r[0], r[1], r[2] + 0.02 * beat), (0.10, -0.95, 0.15 + 0.25 * beat), palm, curl=20)
    q = keys(p, (0, (0.20, -0.14, 1.02)), (0.2, (0.20, -0.16, 1.03)), (0.32, (0.24, -0.27, 1.13)), (0.44, (0.22, -0.24, 1.10)), (0.58, (0.20, -0.14, 1.02)), (1, (0.20, -0.14, 1.02)))
    arm("L", (q[0], q[1], q[2] - 0.015 * beat), (-0.25, -0.95, 0.0), keys(p, (0, (-0.7, 0.2, -0.3)), (0.33, (-0.4, 0, 0.9)), (0.46, (-0.4, 0, 0.9)), (0.6, (-0.7, 0.2, -0.3)), (1, (-0.7, 0.2, -0.3))), curl=24)


def pose_talk_b(p):
    """8 s: a point made, a shrug, a laugh."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, -0.5), (0.4, -0.55), (0.55, 0.4), (0.9, 0.4), (1, -0.5)), b)
    shrug = pulse(p, 0.30, 0.36, 0.44, 0.52)
    laugh = pulse(p, 0.60, 0.66, 0.82, 0.92)
    ha = sin(TAU * 22 * p) * laugh
    trunk((2 - 5 * laugh, -0.6 * lam, 0), (1 - 4 * laugh + 1.4 * ha, -0.5 * lam, 0), (-3 * laugh - 2 * shrug, 5 * shrug, 0),
          (2 * sin(TAU * 4 * p) * (1 - laugh) - 8 * laugh, 7 * shrug, 6 * sin(TAU * p)))
    r = keys(p, (0, (-0.21, -0.10, 1.00)), (0.08, (-0.22, -0.28, 1.25)), (0.22, (-0.22, -0.30, 1.22)), (0.35, (-0.33, -0.20, 1.14)), (0.45, (-0.33, -0.20, 1.14)),
             (0.64, (-0.10, -0.17, 1.12)), (0.82, (-0.10, -0.17, 1.12)), (0.95, (-0.21, -0.10, 1.00)), (1, (-0.21, -0.10, 1.00)))
    f = keys(p, (0, (0, -0.8, -0.5)), (0.08, (0.1, -0.7, 0.7)), (0.22, (0.1, -0.8, 0.5)), (0.36, (-0.5, -0.8, 0.1)), (0.45, (-0.5, -0.8, 0.1)), (0.64, (0.9, -0.1, 0.3)), (0.82, (0.9, -0.1, 0.3)), (1, (0, -0.8, -0.5)))
    pl = keys(p, (0, (0.9, 0.2, -0.1)), (0.08, (0.8, -0.3, 0)), (0.22, (0.8, -0.3, 0)), (0.36, (0.1, 0, 1)), (0.45, (0.1, 0, 1)), (0.64, (0, 1, 0)), (0.82, (0, 1, 0)), (1, (0.9, 0.2, -0.1)))
    arm("R", (r[0], r[1], r[2] + 0.01 * ha), f, pl, curl=22)
    l = keys(p, (0, (0.215, -0.05, 0.96)), (0.26, (0.215, -0.05, 0.96)), (0.36, (0.33, -0.20, 1.13)), (0.45, (0.33, -0.20, 1.13)), (0.56, (0.215, -0.05, 0.96)), (1, (0.215, -0.05, 0.96)))
    arm("L", l, keys(p, (0, (0, -0.5, -0.9)), (0.26, (0, -0.5, -0.9)), (0.36, (0.5, -0.8, 0.1)), (0.45, (0.5, -0.8, 0.1)), (0.56, (0, -0.5, -0.9)), (1, (0, -0.5, -0.9))),
        keys(p, (0, (-1, 0.1, 0)), (0.26, (-1, 0.1, 0)), (0.36, (-0.1, 0, 1)), (0.45, (-0.1, 0, 1)), (0.56, (-1, 0.1, 0)), (1, (-1, 0.1, 0))), curl=22)


def pose_listen(p):
    """8 s: listening, nods, a hand to the chin."""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    lam = contra(keys(p, (0, 0.6), (0.6, 0.7), (0.75, 0.4), (1, 0.6)), b)
    nod = 5 * (pulse(p, 0.10, 0.13, 0.14, 0.18) + pulse(p, 0.20, 0.23, 0.24, 0.28) + 0.8 * pulse(p, 0.66, 0.70, 0.71, 0.76))
    trunk((1, -0.6 * lam, 0), (1 - b, -0.5 * lam, 0), (2, 0, 0), (nod, 4 * sin(TAU * p), 4 * sin(TAU * p + 1)))
    arm("L", (0.03, -0.165, 1.130), (-1, 0.1, 0.05), (0, 0.9, 0.3), pole=(0.9, 0.1, -0.8), curl=30)
    k = pulse(p, 0.32, 0.42, 0.86, 0.97)
    a, c = Vector((-0.085, -0.195, 1.175)), Vector((-0.050, -0.150, 1.455))
    arm("R", a.lerp(c, k), Vector((0.9, 0.0, 0.3)).lerp(Vector((0.35, 0.25, 0.9)), k), Vector((0.1, 0.9, 0.2)).lerp(Vector((0.3, 0.9, -0.2)), k), pole=(-0.5, -0.2, -1), curl=30 + 40 * k)


# ------------------------------------------------------------------------------------------------ overlays
def pose_phone(p):
    """10 s: reading and thumbing a phone held in the right hand; glances up twice."""
    up = pulse(p, 0.42, 0.46, 0.52, 0.56) + 0.8 * pulse(p, 0.84, 0.87, 0.90, 0.94)
    trunk((1, 0, 0), (3, 0, 0), (9 - 7 * up, 0, 6 * up), (15 - 15 * up, 0, 14 * up))
    tap = 0.004 * sin(TAU * 23 * p) * (1 - up)
    arm("R", (-0.115, -0.265 + tap, 1.165 - 0.02 * up), (0.35, -0.62, 0.55), (0.18, 0.62, 0.72), pole=(-0.5, 0.35, -0.9), curl=48)
    hang("L", 2, -2, 14)


def pose_call(p):
    """8 s: on the phone, the right hand at the ear."""
    n = 3 * sin(TAU * 3 * p) * pulse(p, 0.1, 0.2, 0.6, 0.7)
    trunk((0, 0, 0), (1, 0, 0), (1, -4, 0), (2 + n, -7, 8 * sin(TAU * p)))
    arm("R", (-0.118, -0.045, 1.590), (0.05, 0.10, 1), (0.95, 0.25, 0.0), pole=(-0.8, -0.5, -0.8), curl=55, space="head")
    hang("L", 2, -2, 16)


def pose_cup(p):
    """12 s: a coffee carried in the right hand, a sip now and then."""
    k = pulse(p, 0.55, 0.62, 0.68, 0.76)
    a, c = Vector((-0.215, -0.235, 1.085)), Vector((-0.075, -0.180, 1.470))
    trunk((0, 0, 0), (0, 0, 0), (-2 * k, 0, 0), (-7 * k, 0, 0))
    arm("R", a.lerp(c, k) + Vector((0, 0, 0.10 * math.sin(math.pi * k) * 0.3)), Vector((0.30, -0.95, 0.05)).lerp(Vector((0.95, -0.15, 0.25)), k),
        Vector((0.95, 0.3, 0)).lerp(Vector((0.1, 1.0, 0.1)), k), pole=(-0.7, 0.3, -0.8), curl=62)


def pose_books(p):
    """books or a folder held against the chest with the left arm"""
    arm("L", (0.150, -0.170, 1.085), (-0.75, -0.25, 0.10), (0.1, 0.4, 0.9), pole=(0.8, 0.5, -0.7), curl=55)


def pose_strap(p):
    """a hand on the backpack's strap"""
    arm("L", (0.135, -0.150, 1.255 + 0.005 * sin(TAU * p)), (-0.15, 0.45, 0.8), (-0.2, 0.9, -0.3), pole=(0.8, 0.2, -1), curl=75)


def pose_pocket_l(p):
    pocket("L")


def pose_pockets(p):
    pocket("L")
    pocket("R")


def pose_umbrella(p):
    """the shaft upright over the right shoulder"""
    arm("R", (-0.150, -0.185, 1.180 + 0.006 * sin(TAU * p)), (0.35, -0.93, 0.0), (0.93, 0.35, 0.0), pole=(-0.7, 0.4, -0.9), curl=72)


def pose_leash(p):
    """6 s: the left hand ahead with the leash, tugged now and then"""
    t = pulse(p, 0.30, 0.34, 0.38, 0.5) + 0.6 * pulse(p, 0.7, 0.73, 0.76, 0.86)
    arm("L", (0.245, -0.135 - 0.09 * t, 0.985 + 0.02 * t), (0.05, -0.75 - 0.1 * t, -0.6), (-0.6, 0.1, -0.6), pole=(0.6, 0.8, -0.4), curl=78)


def pose_wave(p):
    """2.4 s: a raised hand waving"""
    w = sin(TAU * 4 * p)
    trunk((0, 0, 0), (-1, -2, 0), (-1, 2, 0), (-3, 4, 0))
    arm("R", (-0.315 - 0.03 * w, -0.150, 1.640), (-0.34 * w, -0.08, 1), (0.05, -1, -0.05), pole=(-0.9, 0.1, -0.7), curl=6)


def pose_photo(p):
    """8 s: framing a picture with the phone held up in both hands"""
    d = 0.012 * sin(TAU * p)
    t = pulse(p, 0.55, 0.57, 0.58, 0.62)
    trunk((-1, 0, 6 * sin(TAU * p)), (-1, 0, 0), (0, 3, 0), (-1, 4, 0))
    arm("R", (-0.060, -0.330, 1.500 + d), (-0.10, -0.20, 1), (0.10, 1, 0.18), pole=(-0.8, 0.1, -1), curl=35)
    arm("L", (0.075, -0.315 + 0.012 * t, 1.490 + d), (-0.30, -0.30, 1), (-0.75, 0.6, 0.2), pole=(0.8, 0.1, -1), curl=30)


def pose_eat(p):
    """9 s: a sandwich in the right hand, bites and chewing, a wipe with the left"""
    k = pulse(p, 0.10, 0.17, 0.22, 0.30) + pulse(p, 0.60, 0.67, 0.72, 0.80)
    chew = 1.2 * sin(TAU * 14 * p) * (1 - k)
    a, c = Vector((-0.115, -0.265, 1.140)), Vector((-0.055, -0.185, 1.455))
    trunk((2, 0, 0), (4, 0, 0), (3 + 2 * k, 0, 0), (5 + chew - 2 * k, 0, 7 * sin(TAU * p) * (1 - k)))
    arm("R", a.lerp(c, k), Vector((0.55, -0.75, 0.25)).lerp(Vector((0.55, 0.05, 0.85)), k), Vector((0.55, 0.5, 0.6)).lerp(Vector((0.45, 0.9, -0.05)), k), pole=(-0.6, 0.1, -0.9), curl=58)


# ------------------------------------------------------------------------------------------------ seated
HIP_SIT = SEAT + 0.105


def sit_legs(kind="flat", t=0.0):
    if kind == "flat":
        leg("L", 0.125, 0.50, 0, 9, 0, pole=(0.12, -1, 0.9))
        leg("R", -0.120, 0.44, 0, -8, 0, pole=(-0.12, -1, 0.9))
    elif kind == "tucked":  # one foot under the bench, on its toes
        leg("L", 0.110, 0.56, 0, 7, 0, pole=(0.1, -1, 0.9))
        leg("R", -0.110, 0.22, 0, -6, 30, pole=(-0.1, -1, 0.9))
    elif kind == "out":  # legs stretched, ankles crossed
        leg("L", 0.030, 0.78, 0.075, 6, -34, pole=(0.1, -0.4, 1))
        leg("R", -0.045, 0.71, 0.02, -8, -34, pole=(-0.1, -0.4, 1))
    elif kind == "crossed":  # right leg over the left knee, the foot bobbing
        leg("L", 0.075, 0.45, 0, 5, 0, pole=(0.05, -1, 0.9))
        leg("R", 0.165, 0.60 + 0.01 * t, 0.29 + 0.015 * t, 0, 0, pole=(-0.35, -0.6, 1), g=Rz(14) @ Rx(28 + 6 * t))


def on_lap(s, k=0.0):
    sx = 1 if s == "L" else -1
    arm(s, (sx * (0.135 - 0.02 * k), -0.265, 0.700 + 0.004 * k), (-0.35 * sx, -0.9, -0.12), (-0.1 * sx, 0.1, -1), pole=(sx * 0.8, 0.6, -0.3), curl=30, space="world")


def pose_sit_a(p):
    """9 s: hands on the lap, looking about"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, -0.055, HIP_SIT), Rx(-7))
    look = keys(p, (0, 0), (0.12, 0), (0.22, 30), (0.42, 26), (0.52, -6), (0.70, -30), (0.86, -24), (1, 0))
    trunk((3 - b, 0, 0.12 * look), (5 - 1.5 * b, 0, 0.16 * look), (0, 0, 0.3 * look), (1, 0, 0.42 * look))
    sit_legs("flat")
    on_lap("L", b)
    on_lap("R", -b)


def pose_sit_b(p):
    """9 s: leaning forward, elbows on the knees, hands loosely together"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, -0.06, HIP_SIT), Rx(12))
    look = keys(p, (0, -6), (0.3, -10), (0.42, 16), (0.7, 18), (0.85, -4), (1, -6))
    trunk((14 - b, 0, 0), (13 - 1.4 * b, 0, 0.1 * look), (-9, 0, 0.35 * look), (-17, 0, 0.5 * look))
    sit_legs("tucked")
    arm("L", (0.035, -0.500, 0.640), (-0.75, -0.55, -0.35), (-0.3, 0.6, 0.5), pole=(1, 0.35, -0.55), curl=45, space="world")
    arm("R", (-0.040, -0.485, 0.655), (0.75, -0.55, -0.35), (0.3, 0.7, -0.4), pole=(-1, 0.35, -0.55), curl=45, space="world")


def pose_sit_c(p):
    """9 s: leaning back, legs crossed, an arm along the bench"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, -0.02, HIP_SIT), Rx(-15))
    look = keys(p, (0, 14), (0.3, 18), (0.45, -10), (0.75, -14), (1, 14))
    trunk((2, 0, 3), (5 - 1.5 * b, 0, 5), (4, 0, 0.35 * look), (4, 0, 0.45 * look))
    sit_legs("crossed", sin(TAU * 6 * p) * pulse(p, 0.1, 0.2, 0.5, 0.6))
    arm("L", (0.400, 0.130, 1.215), (0.93, -0.1, -0.35), (0.1, -0.5, -0.9), pole=(0.5, 0.6, -0.6), curl=35)
    on_lap("R", b)


LAP = SEAT + 0.17


def pose_sit_laptop(p):
    """9 s: typing on a laptop on the lap, a pause to think"""
    think = pulse(p, 0.62, 0.68, 0.80, 0.88)
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, -0.06, HIP_SIT), Rx(-3))
    trunk((8 - b, 0, 0), (11 - b - 3 * think, 0, 0), (8 - 9 * think, 0, 0), (12 - 14 * think, 0, 14 * think))
    sit_legs("flat")
    prop("prop_a", (0, -0.285, LAP), Rx(3))
    for s, sx, f in (("L", 1, 17), ("R", -1, 19)):
        j = sin(TAU * f * p + sx) * (1 - think)
        arm(s, (sx * 0.095, -0.165, LAP + 0.060 + 0.004 * j), (-0.18 * sx, -0.95, -0.22 - 0.05 * j), (0, 0.15, -1), pole=(sx * 0.9, 0.6, -0.5), curl=30 + 5 * j, space="world")


def pose_ground_a(p):
    """9 s: cross-legged on the grass"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, -0.02, 0.115), Rx(4))
    look = keys(p, (0, -8), (0.25, -12), (0.4, 24), (0.65, 20), (0.8, -4), (1, -8))
    trunk((10 - b, 0, 0.1 * look), (12 - 1.5 * b, 0, 0.15 * look), (-3, 0, 0.3 * look), (-6, 0, 0.45 * look))
    leg("L", -0.105, 0.300, 0.075, 0, 0, pole=(1, -0.45, 0.28), g=Rz(-62) @ Ry(48) @ Rx(28))
    leg("R", 0.100, 0.385, 0.070, 0, 0, pole=(-1, -0.45, 0.28), g=Rz(62) @ Ry(-48) @ Rx(28))
    arm("L", (0.230, -0.300, 0.330), (-0.2, -0.85, -0.4), (-0.2, 0.1, -1), pole=(0.9, 0.5, -0.4), curl=30, space="world")
    arm("R", (-0.230, -0.300, 0.330), (0.2, -0.85, -0.4), (0.2, 0.1, -1), pole=(-0.9, 0.5, -0.4), curl=30, space="world")


def pose_ground_b(p):
    """9 s: leaning back on the hands, legs out, one knee up"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, 0.0, 0.115), Rx(-22))
    look = keys(p, (0, 10), (0.3, 14), (0.45, -16), (0.7, -20), (1, 10))
    trunk((-3, 0, 0), (-1 - b, 0, 0), (7, 0, 0.35 * look), (9, 0, 0.5 * look))
    leg("L", 0.14, 0.86, 0.13, 14, -58, pole=(0.25, -0.3, 1))
    leg("R", -0.13, 0.46, 0, -10, 0, pole=(-0.12, -0.5, 1))
    arm("L", (0.255, 0.335, 0.060), (0.35, 0.9, -0.15), (0, 0, -1), pole=(0.6, 0.9, 0.2), curl=5, space="world")
    arm("R", (-0.255, 0.335, 0.060), (-0.35, 0.9, -0.15), (0, 0, -1), pole=(-0.6, 0.9, 0.2), curl=5, space="world")


def pose_lie_a(p):
    """10 s: on the back, hands under the head, one knee up"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, 0, 0.115), Rx(-90))
    trunk((1 + b, 0, 0), (2 - 1.5 * b, 0, 0), (10, 0, 0), (12, 0, 10 * sin(TAU * p)))
    leg("L", 0.11, 0.50, 0, 6, 0, pole=(0.12, -0.3, 1))
    w = 5 * sin(TAU * 5 * p) * pulse(p, 0.2, 0.3, 0.6, 0.7)
    leg("R", 0.02, 0.76, 0.40, 0, 0, pole=(-0.9, -0.1, 0.6), g=Rz(20 + w) @ Rx(-38))
    arm("L", (0.085, 0.085, 1.640), (-0.85, 0.35, 0.4), (0, -1, 0.1), pole=(1, 0.05, 0.25), curl=15, space="head")
    arm("R", (-0.085, 0.105, 1.625), (0.85, 0.35, 0.4), (0, -1, 0.1), pole=(-1, 0.05, 0.25), curl=15, space="head")


def pose_lie_b(p):
    """10 s: on the front, propped on the elbows over a book, feet in the air"""
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    hips((0, 0, 0.120), Rx(90))
    turn = pulse(p, 0.55, 0.60, 0.64, 0.70)
    trunk((-22, 0, 0), (-20 - b, 0, 0), (-12, 0, 0), (-10 + 4 * sin(TAU * p), 0, 8 * sin(TAU * p + 1)))
    k = sin(TAU * 3 * p)
    leg("L", 0.09, -0.62 - 0.07 * k, 0.40, 0, 0, pole=(0.1, 0.5, -1), g=Rx(150 + 6 * k))
    leg("R", -0.09, -0.66 + 0.07 * k, 0.385, 0, 0, pole=(-0.1, 0.5, -1), g=Rx(150 - 6 * k))
    prop("prop_a", (0, -0.72, 0.015), Rx(0))
    arm("L", (0.140, -0.590, 0.070), (-0.35, -0.9, -0.1), (0, 0.1, -1), pole=(0.6, 0.8, -0.6), curl=25, space="world")
    arm("R", (-0.140 + 0.14 * turn, -0.600, 0.070 + 0.05 * turn), (0.35, -0.9, -0.1), (0, 0.1, -1), pole=(-0.6, 0.8, -0.6), curl=25, space="world")


def pose_sit_down(p):
    """1.3 s: from standing in front of the seat onto it"""
    f = 0.36  # the feet stay where they end up: standing starts this far in front of the seat's middle
    k = smooth(0.06, 0.94, p)
    down = smooth(0.12, 0.90, p)
    lean = 34 * sin(math.pi * smooth(0.0, 1.0, p) ** 0.9)
    h = 0.94 + (HIP_SIT - 0.94) * down
    hips((0, f * (1 - k) - 0.055 * k + 0.0, h), Rx(lean * 0.5 - 7 * k))
    trunk((lean * 0.30 + 3 * k, 0, 0), (lean * 0.22 + 5 * k, 0, 0), (-lean * 0.15, 0, 0), (-lean * 0.25 + k, 0, 0))
    leg("L", 0.125, f + 0.10 + 0.04 * k, 0, 9, 0, pole=(0.12, -1, 0.5))
    leg("R", -0.120, f + 0.08, 0, -8, 0, pole=(-0.12, -1, 0.5))
    lap = {}
    for s, sx in (("L", 1), ("R", -1)):
        q = {n: pb[n].rotation_quaternion.copy() for n in NAMES}
        on_lap(s)
        lap[s] = [pb[f"{n}_{s}"].rotation_quaternion.copy() for n in ("upper_arm", "forearm", "hand", "fingers")]
        hang(s, 3 - 18 * sin(math.pi * p), 0, 14 + 20 * sin(math.pi * p))
        t = smooth(0.35, 1.0, p)
        for n, b in zip(("upper_arm", "forearm", "hand", "fingers"), lap[s]):
            pb[f"{n}_{s}"].rotation_quaternion = pb[f"{n}_{s}"].rotation_quaternion.slerp(b, t)


def pose_ground_down(p):
    """1.8 s: down to the grass over one hand"""
    a, c = {}, {}
    pose_idle_a(0.0)
    a = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in pb}
    reset()
    pose_ground_a(0.0)
    c = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in pb}
    reset()
    # half way: a deep crouch, the left hand reaching for the ground
    hips((0.02, -0.16, 0.36), Rx(24))
    trunk((16, 0, 0), (12, 6, 0), (-8, 0, 0), (-12, 0, 0))
    leg("L", 0.13, 0.22, 0, 14, 12, pole=(0.3, -1, 0.5))
    leg("R", -0.13, 0.16, 0, -14, 22, pole=(-0.3, -1, 0.5))
    arm("L", (0.34, 0.12, 0.09), (0.3, 0.3, -0.9), (0.2, 0.9, -0.3), pole=(0.8, 0.7, 0.1), curl=10, space="world")
    arm("R", (-0.22, -0.34, 0.50), (0.1, -0.9, -0.3), (0.1, 0.1, -1), curl=20, space="world")
    m = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in pb}
    k1, k2 = smooth(0.0, 0.58, p), smooth(0.42, 1.0, p)
    for b in pb:
        q = a[b.name][0].slerp(m[b.name][0], k1).slerp(c[b.name][0], k2)
        b.rotation_quaternion = q
        b.location = a[b.name][1].lerp(m[b.name][1], k1).lerp(c[b.name][1], k2)


# ------------------------------------------------------------------------------------------------ wheelchair
WHEEL_R = 0.30
CHAIR = 0.50  # its seat height


def chair_body(p, lean=0.0):
    hips((0, -0.05, CHAIR + 0.105), Rx(-6 + lean * 0.4))
    leg("L", 0.095, 0.545, 0.135, 4, -6, pole=(0.05, -1, 0.9))
    leg("R", -0.095, 0.545, 0.135, -4, -6, pole=(-0.05, -1, 0.9))


def pose_chair(p):
    b = 0.5 - 0.5 * cos(TAU * 2 * p)
    chair_body(p)
    look = keys(p, (0, 0), (0.15, 0), (0.25, 24), (0.42, 20), (0.55, -6), (0.72, -26), (0.86, -18), (1, 0))
    trunk((3 - b, 0, 0.1 * look), (5 - b, 0, 0.15 * look), (0, 0, 0.3 * look), (0, 0, 0.45 * look))
    for s, sx in (("L", 1), ("R", -1)):
        arm(s, (sx * 0.120, -0.270, 0.755), (-0.4 * sx, -0.88, -0.12), (0, 0.1, -1), pole=(sx * 0.9, 0.6, -0.3), curl=32, space="world")


def pose_chair_push(p):
    """one push of the rims per loop: hands from 11 to 2 o'clock, then swinging back"""
    push = 0.45
    if p < push:
        t = p / push
        a = math.radians(-26 + 78 * smooth(0, 1, t))
        r = WHEEL_R
    else:
        t = (p - push) / (1 - push)
        a = math.radians(52 - 78 * smooth(0, 1, t))
        r = WHEEL_R + 0.10 * sin(math.pi * t)
    lean = 6 * sin(TAU * (p - 0.05))
    chair_body(p, lean)
    trunk((8 + lean, 0, 0), (8 + lean, 0, 0), (-4 - lean * 0.6, 0, 0), (-5 - lean * 0.8, 0, 0))
    for s, sx in (("L", 1), ("R", -1)):
        at = (sx * 0.300, 0.02 - (r + 0.03) * sin(a), WHEEL_R + (r + 0.07) * cos(a))
        arm(s, at, (-0.10 * sx, -cos(a) * 0.9, -0.35 - 0.6 * sin(a)), (-0.75 * sx, 0.2, -0.6), pole=(sx * 0.75, 1, 0.1), curl=58, space="world")


# ------------------------------------------------------------------------------------------------ frisbee
DISC_AT = 1.25     # the flight's height at both ends (m)
RELEASE = 0.40     # of the throw clip (1.8 s)


def disc_to(s):
    """the disc held in hand s: its centre in front of the fingers"""
    g, o = fk(f"hand_{s}")
    prop("prop_b", o + g @ Vector((0.03 * (1 if s == "L" else -1), -0.012, -0.175)), g @ Rx(90))


def pose_throw(p):
    """1.8 s, one shot: a backhand. The disc leaves at RELEASE; the runtime flies it to the catcher."""
    wind = pulse(p, 0.02, 0.24, 0.28, 0.40)
    thr = smooth(0.28, 0.46, p)
    back = smooth(0.62, 1.0, p)
    k = thr * (1 - back)
    turn = 46 * wind - 30 * k
    hips((0.05 * wind - 0.01 * k, 0.03 * wind + 0.06 * k, 0.915 - 0.03 * wind), Rz(turn * 0.55))
    feet(lx=0.13, rx=-0.13, rf=0.16 * smooth(0.10, 0.28, p) * (1 - back), ry=-10, lp=10 * k)
    trunk((3, 0, turn * 0.25), (3, 0, turn * 0.4), (0, 0, -turn * 0.45), (0, 0, -turn * 0.65))
    a = Vector((-0.17, -0.27, 1.06))
    at = a.lerp(Vector((0.20, -0.22, 1.10)), wind).lerp(Vector((-0.42, -0.42, 1.24)), k)
    f = Vector((0.45, -0.88, 0)).lerp(Vector((0.95, 0.25, 0)), wind).lerp(Vector((-0.55, -0.85, 0.05)), k)
    pm = Vector((0.88, 0.45, 0)).lerp(Vector((-0.2, 0.95, 0)), wind).lerp(Vector((0.85, -0.5, 0)), k)
    arm("R", at, f, pm, pole=(-0.6, 0.0, -0.9), curl=55 - 45 * k)
    hang("L", 6 - 12 * wind + 22 * k, 6 * k, 22)
    disc_to("R")


def pose_catch(p):
    """1.8 s, one shot: ready on the balls of the feet, both hands out, the catch, down to the waist"""
    out = pulse(p, 0.30, 0.56, 0.70, 0.95)
    b = sin(TAU * 3 * p) * (1 - smooth(0.4, 0.6, p))
    hips((0, 0.02 + 0.03 * out, 0.895 + 0.008 * b), Rx(6))
    feet(lx=0.16, rx=-0.16, lf=0.03, rf=-0.05, ly=14, ry=-14)
    trunk((7, 0, 0), (5, 0, 0), (-4, 0, 0), (-6 + 4 * smooth(0.7, 0.9, p), 0, 0))
    for s, sx in (("L", 1), ("R", -1)):
        a, c = Vector((sx * 0.190, -0.260, 1.080)), Vector((sx * 0.085, -0.400, 1.255 + 0.03 * (-sx)))
        arm(s, a.lerp(c, out), Vector((-0.15 * sx, -0.95, 0.2)), Vector((-0.45 * sx, 0, -0.9 * -sx if s == "R" else -0.9)), pole=(sx * 0.8, 0.3, -0.9), curl=12 + 40 * smooth(0.58, 0.66, p))
    c = Vector((0.0, -0.320, 1.080)).lerp(Vector((0.0, -0.500, DISC_AT)), out)
    prop("prop_b", c, Rx(4))  # drawn from the catch on


# ------------------------------------------------------------------------------------------------ dogs
# a second skeleton in the same 24 slots (body length ~0.62 m, shoulder ~0.52 m; the runtime scales it per breed)
DOG = [
    ("d_hips", (0, 0.24, 0.50), None), ("d_chest", (0, -0.02, 0.51), "d_hips"), ("d_neck", (0, -0.24, 0.56), "d_chest"),
    ("d_head", (0, -0.36, 0.70), "d_neck"), ("d_ear", (0, -0.36, 0.78), "d_head"), ("d_tail1", (0, 0.32, 0.53), "d_hips"),
    ("d_tail2", (0, 0.44, 0.56), "d_tail1"),
]
for _s, _sx in (("L", 1), ("R", -1)):
    DOG += [(f"d_fore1_{_s}", (_sx * 0.075, -0.19, 0.46), "d_chest"), (f"d_fore2_{_s}", (_sx * 0.075, -0.155, 0.26), f"d_fore1_{_s}"),
            (f"d_fore3_{_s}", (_sx * 0.075, -0.175, 0.065), f"d_fore2_{_s}")]
for _s, _sx in (("L", 1), ("R", -1)):
    DOG += [(f"d_hind1_{_s}", (_sx * 0.075, 0.24, 0.46), "d_hips"), (f"d_hind2_{_s}", (_sx * 0.075, 0.195, 0.27), f"d_hind1_{_s}"),
            (f"d_hind3_{_s}", (_sx * 0.075, 0.300, 0.145), f"d_hind2_{_s}"), (f"d_paw_{_s}", (_sx * 0.075, 0.270, 0.040), f"d_hind3_{_s}")]
while len(DOG) < len(BONES):
    DOG.append((f"d_x{len(DOG)}", (0, 0, 0), None))
DOG_NAMES = [d[0] for d in DOG]
dq = {}
dloc = Vector()


def drot(name, *rots):
    q = Quaternion()
    for ax, deg in rots:
        q = q @ Quaternion(ns["AX"][ax], math.radians(deg))
    dq[name] = q


def dog_gait(p, amp, lift, bounce, phases):
    """legs as pendulums whose paws bend on the way forward"""
    dloc.z = bounce * cos(TAU * 2 * p) - 0.012
    for leg_, ph in phases.items():
        u = (p + ph) % 1.0
        swing = amp * cos(TAU * u)            # + forward at 0, back at 0.5
        fwd = max(0.0, -sin(TAU * u)) ** 0.8  # moving forward: the paw is off the ground
        if leg_[0] == "F":
            s = leg_[1]
            drot(f"d_fore1_{s}", ("X", -swing - 10 * fwd * lift))
            drot(f"d_fore2_{s}", ("X", 46 * fwd * lift))
            drot(f"d_fore3_{s}", ("X", swing * 0.75 + 20 * fwd * lift))
        else:
            s = leg_[1]
            drot(f"d_hind1_{s}", ("X", -swing - 12 * fwd * lift))
            drot(f"d_hind2_{s}", ("X", 34 * fwd * lift))
            drot(f"d_hind3_{s}", ("X", -30 * fwd * lift))
            drot(f"d_paw_{s}", ("X", swing * 0.8 + 18 * fwd * lift))


def pose_dog_walk(p):
    dog_gait(p, 19, 0.8, 0.006, {"HL": 0.0, "FL": 0.25, "HR": 0.5, "FR": 0.75})
    drot("d_chest", ("Z", 3 * sin(TAU * p)))
    drot("d_neck", ("X", 8 + 3 * cos(TAU * 2 * p)))
    drot("d_head", ("X", -4), ("Z", 6 * sin(TAU * p)))
    drot("d_tail1", ("X", -25), ("Z", 16 * sin(TAU * 2 * p)))
    drot("d_tail2", ("X", -14), ("Z", 20 * sin(TAU * 2 * p - 0.8)))


def pose_dog_trot(p):
    dog_gait(p, 27, 1.15, 0.018, {"HL": 0.0, "FR": 0.0, "HR": 0.5, "FL": 0.5})
    drot("d_neck", ("X", 2 + 4 * cos(TAU * 2 * p)))
    drot("d_head", ("X", 2))
    drot("d_ear", ("X", 10 * cos(TAU * 2 * p)))
    drot("d_tail1", ("X", -40), ("Z", 8 * sin(TAU * p)))
    drot("d_tail2", ("X", -10), ("Z", 10 * sin(TAU * p)))


def pose_dog_stand(p):
    """9 s: sniffing the ground, then looking up, wagging"""
    dloc.z = -0.004
    sniff = pulse(p, 0.08, 0.18, 0.46, 0.56)
    look = keys(p, (0, 10), (0.1, 0), (0.55, 0), (0.65, -30), (0.8, -26), (0.92, 14), (1, 10))
    w = sin(TAU * 18 * p) * (1 - 0.7 * sniff)
    drot("d_chest", ("X", 5 * sniff), ("Z", 0.1 * look))
    drot("d_neck", ("X", 62 * sniff), ("Z", 0.4 * look + 8 * sniff * sin(TAU * 3 * p)))
    drot("d_head", ("X", 14 * sniff + 2 * sin(TAU * 25 * p) * sniff), ("Z", 0.6 * look))
    drot("d_tail1", ("X", -30 * (1 - sniff)), ("Z", 26 * w))
    drot("d_tail2", ("X", -12), ("Z", 26 * sin(TAU * 18 * p - 0.7) * (1 - 0.7 * sniff)))


def pose_dog_sit(p):
    """9 s: sitting beside the owner, panting, looking up"""
    pant = 1.2 * sin(TAU * 26 * p)
    dloc.y, dloc.z = 0.05, -0.245
    drot("d_hips", ("X", -38))
    drot("d_chest", ("X", 4))
    look = keys(p, (0, 0), (0.2, 20), (0.45, 24), (0.6, -14), (0.85, -20), (1, 0))
    drot("d_neck", ("X", 14 + pant * 0.4), ("Z", 0.4 * look))
    drot("d_head", ("X", 12 + pant), ("Z", 0.6 * look))
    for s in "LR":
        drot(f"d_fore1_{s}", ("X", 32))
        drot(f"d_fore2_{s}", ("X", 2))
        drot(f"d_hind1_{s}", ("X", -52))
        drot(f"d_hind2_{s}", ("X", 112))
        drot(f"d_hind3_{s}", ("X", -112))
        drot(f"d_paw_{s}", ("X", 90))
    drot("d_tail1", ("X", 62), ("Z", 18 * sin(TAU * 14 * p)))
    drot("d_tail2", ("X", -10), ("Z", 18 * sin(TAU * 14 * p - 0.8)))


# ------------------------------------------------------------------------------------------------ the table
# overlay masks: bit 0 left arm, 1 right arm, 2 neck and head, 3 spine and chest
L, R, H, T = 1, 2, 4, 8
# name, frames, seconds, loop, kind ('stand' | 'gait' | 'sit' | 'ground' | 'lie' | 'over' | 'chair' | 'dog'), mask, pose
CLIPS = [
    *[(n, 24, g.period, True, "gait", 0, pose_gait(n)) for n, g in GAITS.items()],
    ("walk_cane", 24, GAITS["walk_stoop"].period, True, "gait", 0, pose_cane),
    ("idle_a", 48, 8.0, True, "stand", 0, pose_idle_a),
    ("idle_b", 48, 9.0, True, "stand", 0, pose_idle_b),
    ("idle_fold", 48, 8.0, True, "stand", 0, pose_idle_fold),
    ("idle_pockets", 40, 8.0, True, "stand", 0, pose_idle_pockets),
    ("talk_a", 84, 7.0, True, "stand", 0, pose_talk_a),
    ("talk_b", 96, 8.0, True, "stand", 0, pose_talk_b),
    ("listen", 64, 8.0, True, "stand", 0, pose_listen),
    ("sit_a", 48, 9.0, True, "sit", 0, pose_sit_a),
    ("sit_b", 40, 9.0, True, "sit", 0, pose_sit_b),
    ("sit_c", 72, 9.0, True, "sit", 0, pose_sit_c),
    ("sit_laptop", 90, 9.0, True, "sit", 0, pose_sit_laptop),
    ("ground_a", 40, 9.0, True, "ground", 0, pose_ground_a),
    ("ground_b", 40, 9.0, True, "ground", 0, pose_ground_b),
    ("lie_a", 60, 10.0, True, "lie", 0, pose_lie_a),
    ("lie_b", 60, 10.0, True, "lie", 0, pose_lie_b),
    ("sit_down", 26, 1.3, False, "sit", 0, pose_sit_down),
    ("ground_down", 30, 1.8, False, "ground", 0, pose_ground_down),
    ("chair", 40, 9.0, True, "chair", 0, pose_chair),
    ("chair_push", 28, 1.3, True, "chair", 0, pose_chair_push),
    ("throw", 44, 1.8, False, "stand", 0, pose_throw),
    ("catch", 40, 1.8, False, "stand", 0, pose_catch),
    ("ov_phone", 100, 10.0, True, "over", R | H, pose_phone),
    ("ov_call", 40, 8.0, True, "over", R | H, pose_call),
    ("ov_cup", 80, 12.0, True, "over", R | H, pose_cup),
    ("ov_books", 1, 1.0, True, "over", L, pose_books),
    ("ov_strap", 8, 4.0, True, "over", L, pose_strap),
    ("ov_pocket", 1, 1.0, True, "over", L, pose_pocket_l),
    ("ov_pockets", 1, 1.0, True, "over", L | R, pose_pockets),
    ("ov_umbrella", 8, 3.0, True, "over", R, pose_umbrella),
    ("ov_leash", 40, 6.0, True, "over", L, pose_leash),
    ("ov_wave", 40, 2.4, True, "over", R | H, pose_wave),
    ("ov_photo", 48, 8.0, True, "over", L | R | H, pose_photo),
    ("ov_eat", 110, 9.0, True, "over", R | H, pose_eat),
    ("dog_walk", 20, 0.70, True, "dog", 0, pose_dog_walk),
    ("dog_trot", 20, 0.46, True, "dog", 0, pose_dog_trot),
    ("dog_stand", 150, 9.0, True, "dog", 0, pose_dog_stand),
    ("dog_sit", 150, 9.0, True, "dog", 0, pose_dog_sit),
]


# library.py's gaits: ground speeds (m/s), and foot contacts [side, from, to, ...] where they are given
SPEEDS, CONTACTS = {}, {}


def speed_of(clip):
    """The ground speed at which a gait's feet stand still."""
    name = "walk_stoop" if clip[0] == "walk_cane" and clip[0] not in SPEEDS else clip[0]
    return SPEEDS[name] if name in SPEEDS else GAITS[name].stride / clip[2]


def contacts_of(clip):
    """[side (0 left, 1 right), from, to, ...]: the phases in which a sole is on the ground (to < from: over the loop point)."""
    if clip[0] in CONTACTS:
        return CONTACTS[clip[0]]
    out, n = [], 48
    for side, s in enumerate("LR"):
        on = []
        for f in range(n):
            reset()
            clip[6](f / n)
            g, o = fk(f"foot_{s}")
            h = HEAD[f"foot_{s}"]
            on.append(min((o + g @ (Vector((h.x, y, 0)) - h)).z for y in (0.05, -0.10)) < 0.012)
        for f in range(n):
            if on[f] and not on[f - 1]:
                e = f
                while on[(e + 1) % n] and e - f < n:
                    e += 1
                out += [side, round(f / n, 3), round((e + 1) % n / n, 3)]
    return out


def sample(clip):
    """[(quaternions per slot (w, x, y, z), hips offset from rest, prop a, prop b)] per frame, in Blender axes."""
    name, frames, _, loop, kind, _, fn = clip
    out = []
    prev = None
    for f in range(frames):
        p = f / frames if loop else f / (frames - 1)
        if kind == "dog":
            dq.clear()
            dloc.xyz = 0, 0, 0
            fn(p)
            qs = [dq.get(n, Quaternion()).copy() for n in DOG_NAMES]
            row = (qs, dloc.copy(), Vector(), Vector())
        else:
            reset()
            fn(p)
            qs = [b.rotation_quaternion.copy() for b in pb]
            row = (qs, pb["hips"].location.copy(), pb["prop_a"].location.copy(), pb["prop_b"].location.copy())
        if prev:  # one hemisphere along the clip
            for q, o in zip(qs, prev):
                if q.dot(o) < 0:
                    q.negate()
        prev = qs
        out.append(row)
    return out
