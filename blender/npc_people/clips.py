"""The crowd's skeleton and clip table (blender/npc_people/build_people.py samples and packs the clips).

The motion is Microsoft Rocketbox's (MIT), retargeted by retarget.py; library.py takes more from a .blend file. A clip is a
function phase -> pose: a rotation per bone relative to its parent, in armature axes (Blender Z-up, the person faces -Y, +X
is the person's left), plus the hips' position and two free prop bones. The skeleton is the player character's
(blender/characters/src/build_student.py) with a finger joint per hand.

Conventions the renderer relies on (src/npc/people/render.ts):
- seated clips (kind 'sit'): the origin is the middle of the seat, on the ground; the seat is SEAT m high.
- a clip can play on the whole body or, by a mask, on the arms and head over whatever the legs do.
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
set_g, frame = ns["set_g"], ns["frame"]
I3 = Matrix.Identity(3)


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


WHEEL_R = 0.30  # the wheelchair's
CHAIR = 0.50    # its seat height

# name, frames, seconds, loop, kind ('stand' | 'gait' | 'sit'), mask, pose: filled by retarget.py and library.py
CLIPS = []

# gaits: ground speeds (m/s), and foot contacts [side, from, to, ...] where they are given
SPEEDS, CONTACTS = {}, {}


def sample(clip):
    """[(quaternions per slot (w, x, y, z), hips offset from rest, prop a, prop b)] per frame, in Blender axes."""
    _, frames, _, loop, _, _, fn = clip
    out = []
    prev = None
    for f in range(frames):
        p = f / frames if loop else f / (frames - 1)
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
