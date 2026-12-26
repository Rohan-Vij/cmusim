"""Microsoft Rocketbox motion (MIT, public/licenses/rocketbox.txt) on the crowd's skeleton: the clips of clips.py.

    python scripts/fetch_rocketbox.py          # once: data/raw/rocketbox (not in the repo)
    build_people.py calls table() here; CLIPS below says which file gives which clip.

To add or replace a clip: put its .fbx into animations/, add a line to CLIPS (its name must begin with f_ or m_, the
sex of the Rocketbox rig it was made for), rebuild, and use the name in src/npc/people/motion.ts.

How. The importer gives metres, Z up, facing -Y, the way walked in the pelvis. An animation file's own rest pose is its
first frame, so rotations are measured against the avatar's rest pose, which all files of a sex share: a Biped bone's
axes are anatomical (x along the bone, for a limb z the hinge), and AXES says where the same axes lie in our rest pose.
- trunk, neck, head, arms: the source's orientations; the spine's middle joint is dropped, clavicles go into the arms.
- a hand near the head keeps its place on the head (a phone at the ear, a cup at the mouth), the arm follows by IK.
- legs: ankles scaled by leg length, reached by IK with the source's knee direction. While a sole is on the ground its
  lowest point is held to the ground's motion exactly, so nothing slides at the clip's speed.
- gaits: the mean speed is taken out of the pelvis, the loop starts at the left foot's landing.
- things held: a phone at the ear and an umbrella are moved, by one constant turn or shift for the whole clip, to where
  our head and hands need them; hands on the lap stay clear of our thighs.
- seats: the pelvis is brought to our seat's height and place (clips.py), the feet stay where they stand.
"""
import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

import clips
from clips import HEAD, NAMES, PARENT, fk, frame, limb, pb, reset, set_g

RAW = Path(os.environ.get("ROCKETBOX", Path(__file__).resolve().parents[2] / "data" / "raw" / "rocketbox"))
FPS = 30
SIT_FRONT = 0.36   # standing before a seat: this far ahead of its middle (render.ts, sim.ts)
SEATED_Y = 0.055   # the hips of a seated person behind the seat's middle
HIP_SIT = clips.SEAT + 0.105

# clip: file, kind, options. keep: samples a second. cut: first and last source frame (seconds: played over so long).
# hold: the ranges in which to look for the best loop points (a clip that begins and ends with the arms down).
CLIPS = {}
for _s in "fm":
    for _n, _f in (("walk", "walk_neutral_01"), ("walk_b", "walk_neutral_02"), ("walk_stroll", "walk_stroll_01"), ("walk_slow", "walk_slow_01"),
                   ("walk_cool", "walk_cool_01"), ("walk_fast", "walk_fast_01"), ("jog", "run_slow_01"), ("run", "run_neutral_01")):
        CLIPS[f"{_s}_{_n}"] = (f"{_s}_{_f}", "gait", {})
    for _n, _f, _k in (("idle", "idle_breathe_02", 6), ("look", "idle_look_around_01", 10), ("talk", "gestic_talk_neutral_01", 10), ("listen", "gestic_listen_neutral_02", 8),
                       ("drink", "drink_drinking", 8), ("umbrella", "umbrella_idle_01", 6)):
        CLIPS[f"{_s}_{_n}"] = (f"{_s}_{_f}", "stand", dict(keep=_k))
    CLIPS[f"{_s}_umbrella"][2]["upright"] = True
    CLIPS[f"{_s}_sit"] = (f"{_s}_sit_chair_breathe_01", "sit", dict(keep=6))
CLIPS["f_laugh"] = ("f_gestic_laugh_low", "stand", dict(keep=10))
CLIPS["f_text"] = ("f_cell_phone_textmessage", "stand", dict(keep=8, hold=((60, 200), (430, 540))))
CLIPS["m_text"] = ("m_cell_phone_textmessage", "stand", dict(keep=8, hold=((170, 330), (740, 930))))
CLIPS["m_call"] = ("m_cell_phone_talk_02", "stand", dict(keep=8, hold=((60, 330), (520, 800)), ear=True))
CLIPS["f_wave"] = ("f_wave_01", "stand", dict(keep=15, cut=(18, 88), seconds=2.3))
CLIPS["m_wave"] = ("m_wave_01", "stand", dict(keep=15, cut=(8, 72), seconds=2.3))
CLIPS["f_sit_down"] = ("f_sit_down_chair_01", "sit", dict(keep=15, cut=(40, 94), seconds=1.3))
CLIPS["m_sit_down"] = ("m_sit_down_chair_01", "sit", dict(keep=15, cut=(5, 52), seconds=1.3))
CLIPS["f_get_up"] = ("f_sit_stand_up_chair_01", "sit", dict(keep=15, cut=(38, 80), seconds=1.3))
CLIPS["m_get_up"] = ("m_sit_stand_up_chair_01", "sit", dict(keep=15, cut=(18, 62), seconds=1.3))

BONE = {"hips": "Pelvis", "spine": "Spine1", "chest": "Spine2", "neck": "Neck", "head": "Head"}
for _s in "LR":
    BONE.update({f"upper_arm_{_s}": f"{_s} UpperArm", f"forearm_{_s}": f"{_s} Forearm", f"hand_{_s}": f"{_s} Hand", f"fingers_{_s}": f"{_s} Finger21",
                 f"thigh_{_s}": f"{_s} Thigh", f"shin_{_s}": f"{_s} Calf", f"foot_{_s}": f"{_s} Foot", f"toe_{_s}": f"{_s} Toe0"})
AVATAR = {"f": "Female_Adult_01", "m": "Male_Adult_01"}
UP, FRONT = Vector((0, 0, 1)), Vector((0, -1, 0))


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    return rig, rig.matrix_world.copy()


def triad(x, y):
    """axes: x along x, y nearest to y"""
    x = x.normalized()
    y = (y - x * x.dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def rest_axes(sex):
    """{bone: the axes of the Biped bone, laid into our rest pose}, and joint heights of the avatar"""
    rig, w = load(RAW / "avatars" / AVATAR[sex] / f"{AVATAR[sex]}.fbx")
    m = {n: (w @ rig.data.bones[f"Bip01 {b}"].matrix_local) for n, b in BONE.items()}
    out = {}
    for n in BONE:
        r = m[n].to_3x3().normalized()
        x, y = r.col[0].copy(), r.col[1].copy()
        s = n[-2:]
        sx = 1 if s == "_L" else -1
        kid = {"upper_arm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot"}.get(n[:-2])
        if s not in ("_L", "_R"):
            out[n] = r                                      # the trunk's rest curves are the same person's
        elif n.startswith(("hand", "fingers")):
            along = (HEAD[f"fingers_{n[-1]}"] - HEAD[f"hand_{n[-1]}"]) if n.startswith("hand") else Vector((0, 0, -1))
            palm = 1 if y.dot(Vector((-sx, 0, -0.6))) > 0 else -1
            out[n] = triad(along, Vector((-sx * palm, 0, 0)))
        elif n.startswith(("upper", "fore")):
            along = (HEAD[f"{kid}{s}"] - HEAD[n]).normalized()
            out[n] = x.rotation_difference(along).to_matrix() @ r   # the arm lowered from the A pose to hang
        elif n.startswith(("thigh", "shin")):
            out[n] = triad(HEAD[f"{kid}{s}"] - HEAD[n], FRONT)
        elif n.startswith("foot"):
            out[n] = triad(-UP, FRONT)
        else:
            out[n] = triad(FRONT, UP)
    size = dict(leg=(m["thigh_L"].translation - m["shin_L"].translation).length + (m["shin_L"].translation - m["foot_L"].translation).length,
                ankle=m["foot_L"].translation.z, head=m["head"].translation.z)
    return out, size


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def read(path, axes):
    """[{bone: (rotation from our rest pose, joint position)}] for every source frame"""
    rig, _ = load(path)   # (the way walked moves the armature object itself)
    a, b = (int(round(x)) for x in rig.animation_data.action.frame_range)
    out = []
    for f in range(a, b + 1):
        bpy.context.scene.frame_set(f)
        fr = {}
        for n, s in BONE.items():
            m = rig.matrix_world @ rig.pose.bones[f"Bip01 {s}"].matrix
            fr[n] = (m.to_3x3().normalized() @ axes[n].transposed(), m.translation.copy())
        out.append(fr)
    return out


def mix(a, b, t):
    """between two source frames"""
    out = {}
    for n in a:
        q = a[n][0].to_quaternion().slerp(b[n][0].to_quaternion(), t)
        out[n] = (q.to_matrix(), a[n][1].lerp(b[n][1], t))
    return out


def moved(fr, d):
    return {n: (g, p + d) for n, (g, p) in fr.items()}


def difference(a, b):
    return sum(2 * math.acos(min(1.0, abs(a[n][0].to_quaternion().dot(b[n][0].to_quaternion())))) for n in a if n != "hips")


def loop_points(src, hold):
    """The pair of frames in the two ranges that are most alike in pose and movement; the seam is cross-faded over it."""
    (a0, a1), (b0, b1) = hold
    best = None
    for i in range(a0, a1, 4):
        for j in range(b0, min(b1, len(src) - 8), 4):
            d = difference(src[i], src[j]) + difference(src[i + 6], src[j + 6])
            if best is None or d < best[0]:
                best = (d, i, j)
    _, i, j = best
    n, fade = j - i, 18
    out = []
    for k in range(n):
        fr = src[i + k]
        if k >= n - fade:   # run into what comes before the first frame
            t = smooth(0, 1, (k - (n - fade) + 1) / (fade + 1))
            fr = mix(fr, src[max(0, i + k - n)], t)
        out.append(fr)
    return out, (i, j, best[0])


HEEL, BALL, TIP = Vector((0, 0.055, 0)), Vector((0, -0.112, 0)), Vector((0, -0.185, 0))  # under the sole, from the ankle


def soles(gf, gt, ankle):
    """the sole's points for an ankle place: heel, ball, tip of the toes"""
    down = Vector((0, 0, -0.085))
    ball = ankle + gf @ (down + BALL)
    joint = ankle + gf @ Vector((0, -0.112, -0.055))
    return [ankle + gf @ (down + HEEL), ball, joint + gt @ Vector((0, -0.073, -0.030))]


EAR = Vector((-0.094, 0.012, 1.632))           # the middle of a phone at the right ear, in our rest pose
PHONE = Vector((-0.2255, -0.010, 0.752))       # and in the resting right hand (build_people.py)


def clear_thighs(wrist, hand, s, thighs):
    """the wrist, moved so that wrist, palm and fingers stay outside the thighs"""
    ha = HEAD[f"hand_{s}"]
    tip = (HEAD[f"fingers_{s}"] - ha) * 2.0
    for _ in range(3):
        for t in (0.0, 0.5, 1.0):
            p = wrist + hand @ (tip * t)
            for a, b in thighs:
                d = b - a
                u = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
                off = p - (a + d * u)
                need = 0.104 - 0.022 * u + (0.012 if t == 0 else 0)
                if off.length < need:
                    out = (off.normalized() + UP * 1.2).normalized()   # up rather than aside
                    wrist = wrist + out * (need - off.length)
    return wrist


def solve(src, size, loop, speed, seat=None, ear=False, upright=False):
    """Source frames -> [{bone: rotation}, hips offset] on our skeleton. speed: m/s of the ground (after scaling)."""
    k = ((HEAD["thigh_L"] - HEAD["shin_L"]).length + (HEAD["shin_L"] - HEAD["foot_L"]).length) / size["leg"]
    n, dt = len(src), 1 / FPS
    feet, hipmid = {"L": [], "R": []}, []
    for i, fr in enumerate(src):
        g, p = fr["hips"]
        mid = p * k
        if seat:
            mid = Vector((mid.x, seat[0](p.y), 0)) + UP * seat[1](p.z * k)
        hipmid.append(mid)
        for s in "LR":
            gf, a = fr[f"foot_{s}"]
            heel = (a - gf @ Vector((0, 0, size["ankle"]))) * k
            if seat:
                heel.y = seat[2](a.y, k) - (gf @ Vector((0, 0, size["ankle"]))).y * k
            feet[s].append((gf, fr[f"toe_{s}"][0], heel + gf @ Vector((0, 0, 0.085))))
    planted = {}
    for s in "LR":
        f = feet[s]
        pts = [soles(*x) for x in f]
        low = [min(range(3), key=lambda j, q=q: q[j].z) for q in pts]
        z = [q[j].z for q, j in zip(pts, low)]
        on = []
        for i in range(n):
            j = low[i]
            a, b = ((i - 1) % n, (i + 1) % n) if loop else (max(0, i - 1), min(n - 1, i + 1))
            v = (pts[b][j] - pts[a][j]) / (((2 if loop else b - a) or 1) * dt)
            slip = math.hypot(v.x, v.y - speed)
            on.append(z[i] < (0.040 if speed else 0.035) and slip < (0.9 if speed > 2 else 0.55 if speed else 0.16))
        if speed and loop:   # one stance a cycle: fill one-frame holes, drop specks
            for i in range(n):
                if not on[i] and on[i - 1] and on[(i + 1) % n]:
                    on[i] = True
            for i in range(n):
                if on[i] and not on[i - 1] and not on[(i + 1) % n]:
                    on[i] = False
        # hold the contact point to the ground's motion; the correction fades out in the air
        fix = [Vector() for _ in range(n)]
        first = next((i for i in range(n) if on[i] and not on[i - 1]), 0) if loop else 0
        d = Vector()
        for m in range(n):
            i = (first + m) % n
            prev = (i - 1) % n
            if m and on[i] and on[prev]:
                j = low[prev]
                step = pts[i][j] - pts[prev][j]
                d = d - Vector((step.x, step.y - speed * dt, 0))
            elif not on[i]:
                d = d * 0.72
            fix[i] = Vector((d.x, d.y, 0))
        out = []
        for i in range(n):
            gf, gt, a = f[i]
            up = -z[i] if on[i] or z[i] < 0 else 0.0
            if not on[i]:   # ease from the last contact's height
                near = max((on[(i + e) % n] if loop or 0 <= i + e < n else False) * (-z[(i + e) % n]) * (1 - abs(e) / 4) for e in range(-3, 4)) if any(on) else 0
                up = max(up, min(near, 0.03)) if near > 0 else up
            out.append((gf, gt, a + fix[i] + UP * up))
        if loop and n > 60:   # a standing loop: what the hold has gathered by the end is given back over the clip
            gap = fix[(first - 1) % n]
            out = [(gf, gt, a - gap * (((i - first) % n) / n)) for i, (gf, gt, a) in enumerate(out)]
        planted[s] = (out, on)
    # legs a little short for their stride: the hips come down, smoothly, by what the feet on the ground lack
    drop = [0.0] * n
    reach = 0.997 * ((HEAD["thigh_L"] - HEAD["shin_L"]).length + (HEAD["shin_L"] - HEAD["foot_L"]).length)
    centre = (HEAD["thigh_L"] + HEAD["thigh_R"]) / 2
    for i, fr in enumerate(src):
        for s in "LR":
            v = planted[s][0][i][2] - (hipmid[i] + fr["hips"][0] @ (HEAD[f"thigh_{s}"] - centre))
            flat = v.x * v.x + v.y * v.y
            if planted[s][1][i] and flat < reach * reach:
                drop[i] = max(drop[i], -v.z - math.sqrt(reach * reach - flat))
    at = (lambda i: i % n) if loop else (lambda i: max(0, min(n - 1, i)))
    wide = [max(drop[at(i + e)] for e in range(-3, 4)) for i in range(n)]
    hipmid = [h - UP * (sum(wide[at(i + e)] for e in range(-3, 4)) / 7) for i, h in enumerate(hipmid)]
    hold = clips.I3
    if upright:   # the shaft runs along -Y of the resting left hand: on average upright, leaning a little over the head
        mean = sum((fr["hand_L"][0] @ FRONT for fr in src), Vector()).normalized()
        hold = mean.rotation_difference(Vector((-0.09, 0.03, 1)).normalized()).to_matrix()
    poses, shifts = [], []
    if ear:       # where the phone would be, in the head's axes, against where the ear is
        for fr in src:
            gx = fr["head"][0]
            at = gx.transposed() @ (fr["hand_R"][1] - fr["head"][1]) * 1.02 + gx.transposed() @ fr["hand_R"][0] @ (PHONE - HEAD["hand_R"])
            shifts.append(EAR - HEAD["head"] - at)
        ear = sum(shifts, Vector()) / len(shifts)
        print(f"  phone moved by {tuple(round(x, 3) for x in ear)}")
    for i, fr in enumerate(src):
        reset()
        turn = {m: r for m, (r, _) in fr.items()}
        for b in ("hand_L", "fingers_L"):
            turn[b] = hold @ turn[b]
        gh = turn["hips"]
        mid = hipmid[i]
        joint = (HEAD["thigh_L"] + HEAD["thigh_R"]) / 2 - HEAD["hips"]
        pb["hips"].location = mid - gh @ joint - HEAD["hips"]
        set_g("hips", gh, clips.I3)
        for b, par in (("spine", "hips"), ("chest", "spine"), ("neck", "chest"), ("head", "neck")):
            set_g(b, turn[b], turn[par])
        thighs = []
        if seat:
            for s in "LR":
                hip = mid + gh @ (HEAD[f"thigh_{s}"] - (HEAD["thigh_L"] + HEAD["thigh_R"]) / 2)
                ankle = planted[s][0][i][2]
                d = ankle - hip
                l1, l2 = (HEAD[f"thigh_{s}"] - HEAD[f"shin_{s}"]).length, (HEAD[f"shin_{s}"] - HEAD[f"foot_{s}"]).length
                x = (l1 * l1 - l2 * l2 + d.length_squared) / (2 * d.length)
                e = d.normalized()
                pole = turn[f"thigh_{s}"] @ FRONT
                pole = (pole - e * pole.dot(e)).normalized()
                thighs.append((hip, hip + e * x + pole * math.sqrt(max(0.0, l1 * l1 - x * x))))
        for s in "LR":
            ua, fa, ha, fi = (f"{b}_{s}" for b in ("upper_arm", "forearm", "hand", "fingers"))
            set_g(ua, turn[ua], turn["chest"])
            _, wrist = fk(fa)
            wrist = wrist + turn[fa] @ (HEAD[ha] - HEAD[fa])
            g1, g2 = turn[ua], turn[fa]
            # near the head: the wrist where it is on the source's head
            rel = fr["head"][0].transposed() @ (fr[ha][1] - fr["head"][1])
            near = 1 - smooth(0.30, 0.46, (rel - Vector((0, -0.05, 0.03))).length)
            if near > 0:
                gx, px = fk("head")
                goal = wrist.lerp(px + gx @ (rel * 1.02 + (ear if ear and s == "R" else Vector())), near)
                elbow = fr[fa][1] - (fr[ua][1] + fr[ha][1]) / 2
                if ear and s == "R":   # the elbow to the side and forward, not across the chest
                    elbow = turn["chest"] @ Vector((-0.80, -0.55, -0.35))
                g1, g2 = limb((ua, fa, ha), goal, elbow, "chest")
            elif thighs:
                goal = clear_thighs(wrist, turn[ha], s, thighs)
                if (goal - wrist).length > 1e-4:
                    elbow = fr[fa][1] - (fr[ua][1] + fr[ha][1]) / 2
                    g1, g2 = limb((ua, fa, ha), goal, elbow, "chest")
            # part of the hand's roll goes to the forearm
            ax = (HEAD[ha] - HEAD[fa]).normalized()
            q = (g2.transposed() @ turn[ha]).to_quaternion()
            t = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w)
            t = math.atan2(math.sin(t), math.cos(t))
            g2 = g2 @ Quaternion(ax, 0.5 * t).to_matrix()
            set_g(ua, g1, turn["chest"])
            set_g(fa, g2, g1)
            set_g(ha, turn[ha], g2)
            set_g(fi, turn[fi], turn[ha])
            th, sh, ft = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
            gf, gt, ankle = planted[s][0][i]
            knee = fr[sh][1] - (fr[th][1] + fr[ft][1]) / 2
            if knee.length < 0.02:
                knee = turn[th] @ FRONT
            else:
                knee = knee.normalized().lerp(turn[th] @ FRONT, 0.5)
            _, g2 = limb((th, sh, ft), ankle, knee, "hips")
            set_g(ft, gf, g2)
            set_g(f"toe_{s}", gt, gf)
        poses.append(({m: pb[m].rotation_quaternion.copy() for m in NAMES}, pb["hips"].location.copy()))
    return poses, {s: planted[s][1] for s in "LR"}, max(drop)


def spans(on):
    """[from, to) phases of the contacts of a loop"""
    n = len(on)
    out = []
    for i in range(n):
        if on[i] and not on[i - 1]:
            e = i
            while on[(e + 1) % n] and e - i < n:
                e += 1
            out.append((round(i / n, 3), round(((e + 1) % n) / n, 3)))
    return out


def table():
    """Fills clips.CLIPS, clips.SPEEDS, clips.CONTACTS from CLIPS."""
    rests = {}
    for name, (file, kind, o) in CLIPS.items():
        sex = name[0]
        if sex not in rests:
            rests[sex] = rest_axes(sex)
        axes, size = rests[sex]
        src = read(RAW / "animations" / f"{file}.fbx", axes)
        k = ((HEAD["thigh_L"] - HEAD["shin_L"]).length + (HEAD["shin_L"] - HEAD["foot_L"]).length) / size["leg"]
        speed, note, loop, seat = 0.0, "", True, None
        if kind == "gait":
            way = src[-1]["hips"][1] - src[0]["hips"][1]
            gap = difference(src[0], src[-1])
            n = len(src) - 1
            speed = -way.y * k / (n / FPS)
            # treadmill: the mean way taken out; what differs at the seam is spread over the cycle
            seam = [mix(src[i], src[0], 0) for i in range(n)]
            src = [moved(fr, -way * (i / n)) for i, fr in enumerate(seam)]
            note = f"loop gap {math.degrees(gap) / 22:.1f} deg a joint"
        elif "hold" in o:
            src, (i, j, d) = loop_points(src, o["hold"])
            note = f"loop {i}..{j}, {math.degrees(d) / 44:.1f} deg a joint at the seam"
        elif "cut" in o:
            a, b = o["cut"]
            src, loop = src[a - 1:b], False
        else:
            src = src[:-1]
        if kind == "sit":
            y0, y1 = src[0]["hips"][1].y, src[-1]["hips"][1].y
            z0, z1 = src[0]["hips"][1].z * k, src[-1]["hips"][1].z * k
            if loop:
                low = z0
                seat = (lambda y, y0=y0: SEATED_Y + (y - y0), lambda z, low=low: HIP_SIT + (z - low), lambda y, k, y0=y0: SEATED_Y + (y - y0) * k)
            else:
                down = y1 > y0
                ys, yt = (y0, y1) if down else (y1, y0)      # standing, seated
                zs, zt = (z0, z1) if down else (z1, z0)
                high = 0.924
                seat = (lambda y, ys=ys, yt=yt: -SIT_FRONT + (y - ys) / (yt - ys) * (SEATED_Y + SIT_FRONT),
                        lambda z, zs=zs, zt=zt: HIP_SIT + (z - zt) / (zs - zt) * (min(high, zs) - HIP_SIT),
                        lambda y, k, ys=ys: -SIT_FRONT + (y - ys) * k)
        poses, on, low = solve(src, size, loop, speed, seat, o.get("ear", False), o.get("upright", False))
        n = len(poses)
        note += f" hips lowered up to {low * 100:.1f} cm" if low > 0.002 else ""
        contacts = []
        if kind == "gait":   # begin at the left foot's landing
            land = next((i for i in range(n) if on["L"][i] and not on["L"][i - 1]), 0)
            poses = poses[land:] + poses[:land]
            on = {s: v[land:] + v[:land] for s, v in on.items()}
            contacts = [x for j, s in enumerate("LR") for a, b in spans(on[s]) for x in (j, a, b)]
            clips.SPEEDS[name], clips.CONTACTS[name] = speed, contacts
        seconds = n / FPS if loop else (n - 1) / FPS
        frames = n if kind == "gait" else max(2, round(seconds * o["keep"]))
        if "seconds" in o:
            frames = max(2, round(o["seconds"] * o["keep"])) + 1
        note += f" x{seconds / o['seconds']:.2f} speed" if "seconds" in o else ""

        def pose(p, poses=poses, n=n, loop=loop):
            x = p * n if loop else p * (n - 1)
            i = min(int(x), n - 1)
            j = (i + 1) % n if loop else min(i + 1, n - 1)
            reset()
            (qa, ha), (qb, hb) = poses[i], poses[j]
            for m in NAMES:
                pb[m].rotation_quaternion = qa[m].slerp(qb[m], x - i)
            pb["hips"].location = ha.lerp(hb, x - i)

        clips.CLIPS.append((name, frames, o.get("seconds", seconds), loop, kind, 0, pose))
        print(f"CLIP {name:12} {frames:4} frames {o.get('seconds', seconds):5.2f} s  {f'{speed:.2f} m/s' if speed else '':8} {contacts or ''} {note}")
